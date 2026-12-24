"""N1 (additive source + target logistic model) and the logistic fusion used by C, S and RICH.

N1: p_ij = sigmoid(c + a_i + b_j), ridge lambda/2 on a and b, none on c. Fitted on dense masked
matrices by Newton's method with a conjugate-gradient inner solve; no design matrix is built.
Both fitters stop when max |gradient| of the summed loss is <= GRAD_TOL, and raise otherwise.
"""
import numpy as np
from scipy.special import expit

GRAD_TOL = 1e-6
MAX_NEWTON = 100
LAMBDAS = (0.1, 1.0, 10.0)


class NotConverged(RuntimeError):
    pass


def _cg(matvec, rhs, diag, rtol, max_iter=1000):
    """Jacobi-preconditioned conjugate gradient."""
    x = np.zeros_like(rhs)
    r = rhs.copy()
    z = r / diag
    d = z.copy()
    rz = r @ z
    stop = rtol * np.linalg.norm(rhs)
    for _ in range(max_iter):
        q = matvec(d)
        step = rz / (d @ q)
        x += step * d
        r -= step * q
        if np.linalg.norm(r) <= stop:
            break
        z = r / diag
        rz, previous = r @ z, rz
        d = z + (rz / previous) * d
    return x


def _backtrack(loss, x, direction, current):
    step = 1.0
    for _ in range(50):
        candidate = x + step * direction
        value = loss(candidate)
        if value <= current + 1e-12 * abs(current):
            return candidate, value
        step *= 0.5
    raise NotConverged("line search failed")


def fit_n1(y, mask, lam, tol=GRAD_TOL):
    """Fit on the cells of `mask`. `y` holds targets in [0, 1]; values outside the mask are unused.

    Returns (c, a, b).
    """
    mask = np.asarray(mask, dtype=bool)
    y = np.where(mask, y, 0).astype(float)
    n_rows, n_cols = mask.shape
    total = float(np.count_nonzero(mask))
    mean = y.sum() / total if total else 0.0
    if not 0.0 < mean < 1.0:
        raise ValueError("training cells need both classes")

    def split(x):
        return x[0], x[1:1 + n_rows], x[1 + n_rows:]

    def eta_of(x):
        c, a, b = split(x)
        eta = np.add.outer(a, b)
        eta += c
        return eta

    def loss(x):
        eta = eta_of(x)
        term = np.logaddexp(0.0, eta)
        term -= y * eta
        term *= mask
        _, a, b = split(x)
        return float(term.sum()) + 0.5 * lam * float(a @ a + b @ b)

    x = np.zeros(1 + n_rows + n_cols)
    x[0] = np.log(mean / (1.0 - mean))
    value = loss(x)
    for _ in range(MAX_NEWTON):
        _, a, b = split(x)
        p = expit(eta_of(x))
        residual = p * mask
        residual -= y
        grad = np.concatenate([[residual.sum()], residual.sum(1) + lam * a,
                               residual.sum(0) + lam * b])
        worst = np.abs(grad).max()
        if worst <= tol:
            return float(x[0]), a.copy(), b.copy()
        h = p * (1.0 - p)
        h *= mask
        del p, residual
        rows, cols = h.sum(1), h.sum(0)
        all_h = rows.sum()

        def matvec(v):
            vc, va, vb = split(v)
            return np.concatenate([
                [all_h * vc + rows @ va + cols @ vb],
                rows * (vc + va) + h @ vb + lam * va,
                cols * (vc + vb) + h.T @ va + lam * vb])

        diag = np.concatenate([[all_h], rows + lam, cols + lam])
        direction = _cg(matvec, -grad, diag, rtol=min(0.1, float(np.linalg.norm(grad))))
        x, value = _backtrack(loss, x, direction, value)
    raise NotConverged(f"N1: max |gradient| {worst:.3g} > {tol} after {MAX_NEWTON} steps")


def n1_logit(params, rows, cols):
    c, a, b = params
    return c + a[rows] + b[cols]


def fit_logistic(x, y, cat=None, n_cat=0, ridge=0.0, tol=GRAD_TOL):
    """Logistic regression on dense columns `x` (n x m) plus, optionally, one categorical term.

    The categorical term (codes `cat` in 0..n_cat-1) has a ridge penalty; the dense columns have
    none. Returns the weight vector: n_cat category terms first, then the m dense ones.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    k = n_cat if cat is not None else 0
    m = x.shape[1]

    def eta_of(w):
        eta = x @ w[k:]
        if k:
            eta += w[:k][cat]
        return eta

    def loss(w):
        eta = eta_of(w)
        return float(np.logaddexp(0.0, eta).sum() - y @ eta) + 0.5 * ridge * float(w[:k] @ w[:k])

    w = np.zeros(k + m)
    value = loss(w)
    for _ in range(MAX_NEWTON):
        p = expit(eta_of(w))
        r = p - y
        grad = x.T @ r
        if k:
            grad = np.concatenate([np.bincount(cat, r, minlength=k) + ridge * w[:k], grad])
        worst = np.abs(grad).max()
        if worst <= tol:
            return w
        h = p * (1.0 - p)
        xh = x * h[:, None]
        hess = np.zeros((k + m, k + m))
        hess[k:, k:] = x.T @ xh
        if k:
            hess[:k, :k] = np.diag(np.bincount(cat, h, minlength=k) + ridge)
            for j in range(m):
                hess[:k, k + j] = hess[k + j, :k] = np.bincount(cat, xh[:, j], minlength=k)
        w, value = _backtrack(loss, w, -np.linalg.solve(hess, grad), value)
    raise NotConverged(f"logistic: max |gradient| {worst:.3g} > {tol} after {MAX_NEWTON} steps")


def logistic_logit(w, x, cat=None):
    k = len(w) - x.shape[1]
    eta = x @ w[k:]
    if cat is not None:
        eta += w[:k][cat]
    return eta


def fusion_columns(z, weight):
    """[1, N1 logit, log1p(source weight)]."""
    return np.column_stack([np.ones_like(z), z, np.log1p(weight)])
