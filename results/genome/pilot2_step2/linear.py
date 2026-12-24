"""The arms without a network, and the fusions (Step 2 plan, section 5).

F is N1 exactly as in Step 1. `Split` holds the masks of one fold; `one_way` is the one-direction
mask of RICH. Everything here is fitted by the Step 1 solvers in gpu.py.
"""
from dataclasses import dataclass

import numpy as np
import torch

import gpu
import metrics
import model
import soma
from grid import DEV_FOLDS
from pipeline import hidden_mask


@dataclass
class Split:
    hidden: np.ndarray                 # scored on, never fitted on
    inner: np.ndarray                  # decides decay, epoch and lambda; the fusions are fitted here
    visible: np.ndarray                # unsealed and not hidden, unscored types included
    scored: np.ndarray                 # cells between two scored types

    @property
    def train(self):
        return self.visible & self.scored

    @property
    def fit_on(self):
        return self.train & ~self.inner


def split(table, cell_fold, fold, one_way=False):
    hidden = hidden_mask(cell_fold, fold, one_way)
    return Split(hidden, hidden_mask(cell_fold, (fold + 1) % len(DEV_FOLDS), one_way),
                 ~table.sealed & ~hidden, cell_fold >= 0)


def flat(mask):
    return np.flatnonzero(mask)


def edges(table, mask, threshold):
    return table.cells(mask) >= threshold


def as_bytes(*parts):
    return b"".join(np.asarray(p, dtype=float).tobytes() for p in parts)


@dataclass
class Additive:
    """An additive model: chosen lambda, refitted parameters, and those that never saw the inner fold."""
    lam: float
    params: tuple
    inner_params: tuple
    index: np.ndarray = None           # row and column of each type; None = its own

    def logit(self, cells, n, inner=False):
        rows, cols = np.divmod(cells, n)
        if self.index is not None:
            rows, cols = self.index[rows], self.index[cols]
        return model.n1_logit(self.inner_params if inner else self.params, rows, cols)

    def bytes(self):
        return as_bytes([self.lam], *self.params, *self.inner_params)


def _choose(fit, table, threshold, s, index=None):
    """lambda by AP on the inner fold, ties to the larger, then a refit on all visible cells."""
    n = len(s.hidden)
    y = edges(table, s.inner, threshold)
    best = None
    for lam in model.LAMBDAS:
        found = Additive(lam, None, fit(s.visible & ~s.inner, lam), index)
        ap = metrics.average_precision(found.logit(flat(s.inner), n, inner=True), y)
        if best is None or ap >= best[0]:
            best = ap, found
    best[1].params = fit(s.visible, best[1].lam)
    return best[1]


def fit_f(table, threshold, s):
    """N1 of Step 1, on every visible cell of the grid."""
    return _choose(lambda mask, lam: gpu.fit_n1(table.dense(mask) >= threshold, mask, lam),
                   table, threshold, s)


def _additive_counts(k, n, lam):
    """N1 on a table of counts: `k` edges among `n` cells in each block. Newton's method."""
    L = len(n)
    x = np.zeros(1 + 2 * L)
    x[0] = np.log(k.sum() / (n.sum() - k.sum()))
    ridge = np.full(len(x), lam)
    ridge[0] = 0.0

    def loss(x):
        eta = x[0] + np.add.outer(x[1:1 + L], x[1 + L:])
        return float((n * np.logaddexp(0, eta) - k * eta).sum() + 0.5 * (ridge * x * x).sum())

    value = loss(x)
    for _ in range(model.MAX_NEWTON):
        p = 1 / (1 + np.exp(-(x[0] + np.add.outer(x[1:1 + L], x[1 + L:]))))
        r, h = n * p - k, n * p * (1 - p)
        grad = np.concatenate([[r.sum()], r.sum(1), r.sum(0)]) + ridge * x
        if np.abs(grad).max() <= model.GRAD_TOL:
            return float(x[0]), x[1:1 + L].copy(), x[1 + L:].copy()
        row, col = h.sum(1), h.sum(0)
        hess = np.block([[h.sum().reshape(1, 1), row[None], col[None]],
                         [row[:, None], np.diag(row), h],
                         [col[:, None], h.T, np.diag(col)]]) + np.diag(ridge)
        x, value = model._backtrack(loss, x, -np.linalg.solve(hess, grad), value)
    raise model.NotConverged("N1 per hemilineage")


def fit_f_lineage(table, threshold, s, grid):
    """N1 with one source and one target term per hemilineage: it knows no type's degree."""
    L, lin = len(grid.lineages), grid.type_lin

    def fit(mask, lam):
        mask = mask & s.scored
        rows, cols = np.nonzero(mask)
        block = lin[rows] * L + lin[cols]
        y = edges(table, mask, threshold)
        return _additive_counts(np.bincount(block[y], minlength=L * L).reshape(L, L),
                                np.bincount(block, minlength=L * L).reshape(L, L), lam)

    return _choose(fit, table, threshold, s, index=lin)


@dataclass
class Logistic:
    """[1, base logit, distance (, reciprocal edge)] plus one ridged term per transmitter pair."""
    beta: np.ndarray
    design: object

    def logit(self, cells):
        x, cat = self.design(cells)
        return model.logistic_logit(self.beta, x, cat)

    def bytes(self):
        return as_bytes(self.beta)


def fit_on_top(base, inner, table, threshold, s, grid, nm, reciprocal=False):
    """GEO, GEO-LIN and RICH. With `inner`, a fit that has not seen the inner fold (for a fusion)."""
    n = grid.n
    keep = s.visible & ~s.inner if inner else s.visible
    back = None
    if reciprocal:                     # reads 0 on the diagonal, as in Step 1
        back = (table.dense(keep) >= threshold).T.copy()
        np.fill_diagonal(back, False)

    def design(cells):
        rows, cols = np.divmod(cells, n)
        columns = [np.ones(len(cells)), base.logit(cells, n, inner), soma.distance(nm, rows, cols)]
        if reciprocal:
            columns.append(back[rows, cols].astype(float))
        return np.column_stack(columns), grid.nt[rows] * grid.n_nt + grid.nt[cols]

    train = keep & s.scored
    if reciprocal:                     # a hidden reciprocal edge reads as 0 = "not seen"
        train &= ~s.hidden.T
        if inner:
            train &= ~s.inner.T
    x, cat = design(flat(train))
    beta = gpu.fit_logistic(x, edges(table, train, threshold), cat=cat, n_cat=grid.n_nt ** 2,
                            ridge=base.lam)
    return Logistic(beta, design)


def fuse(columns, y):
    """Logistic weights of [1, *columns], fitted on the inner fold."""
    return gpu.fit_logistic(np.column_stack([np.ones(len(y)), *columns]), y)


def fused(beta, columns):
    return model.logistic_logit(beta, np.column_stack([np.ones(len(columns[0])), *columns]))
