"""The heavy parts of the pipeline on one CUDA device, in float64 (PyTorch).

A second instrument beside model.py, rewire.py and metrics.py, which stay as they are and are its
check: same objective, same stopping tolerance, same random numbers (drawn on the host with numpy),
so `rewire` returns the identical table and every score agrees to solver tolerance.

Only operations that repeat bit for bit on one device are used where the leakage control looks:
sums over whole dimensions or slices, matrix products, and integer counts; no floating-point
scatter or cumulative sum.

Products with a few long columns are written as elementwise products and sums: the double-precision
BLAS kernels are several times slower on such shapes (86 % of the device time before this change).
"""
import numpy as np
import torch
from torch.nn.functional import softplus

import model
import rewire as host
from metrics import SCORE_DECIMALS

DEVICE = "cuda"
F64 = torch.float64
BATCH_CELLS = 10_000_000          # bootstrap: draws x cells held at once


def release():
    """Give cached blocks back, so that one stage's cache does not add to the next one's peak."""
    torch.cuda.empty_cache()


def _to(x, dtype=None):
    return torch.as_tensor(np.ascontiguousarray(x), device=DEVICE, dtype=dtype)


def _loss_terms(eta, y):
    return softplus(eta, threshold=40.0) - y * eta


def _backtrack(loss, x, direction, current):
    step = 1.0
    for _ in range(50):
        candidate = x + step * direction
        value = loss(candidate)
        if value <= current + 1e-12 * abs(current):
            return candidate, value
        step *= 0.5
    raise model.NotConverged("line search failed")


def fit_n1(y, mask, lam, tol=model.GRAD_TOL):
    """model.fit_n1 on the device: Newton with a conjugate-gradient inner solve."""
    mask = np.asarray(mask, dtype=bool)
    n_rows, n_cols = mask.shape
    m = _to(mask, F64)
    y = _to(np.asarray(y), F64) * m
    total = float(m.sum())
    mean = float(y.sum()) / total if total else 0.0
    if not 0.0 < mean < 1.0:
        raise ValueError("training cells need both classes")

    def split(x):
        return x[0], x[1:1 + n_rows], x[1 + n_rows:]

    def eta_of(x):
        c, a, b = split(x)
        return a[:, None] + b[None, :] + c

    def loss(x):
        _, a, b = split(x)
        return float((_loss_terms(eta_of(x), y) * m).sum()) + 0.5 * lam * float(a @ a + b @ b)

    x = torch.zeros(1 + n_rows + n_cols, device=DEVICE, dtype=F64)
    x[0] = float(np.log(mean / (1.0 - mean)))
    value = loss(x)
    for _ in range(model.MAX_NEWTON):
        _, a, b = split(x)
        p = torch.sigmoid(eta_of(x))
        residual = p * m - y
        grad = torch.cat([residual.sum()[None], residual.sum(1) + lam * a,
                          residual.sum(0) + lam * b])
        worst = float(grad.abs().max())
        if worst <= tol:
            out = x.cpu().numpy()
            return float(out[0]), out[1:1 + n_rows].copy(), out[1 + n_rows:].copy()
        h = p * (1.0 - p) * m
        del p, residual
        rows, cols = h.sum(1), h.sum(0)
        all_h = rows.sum()

        def matvec(v):
            vc, va, vb = split(v)
            return torch.cat([(all_h * vc + rows @ va + cols @ vb)[None],
                              rows * (vc + va) + h @ vb + lam * va,
                              cols * (vc + vb) + h.T @ va + lam * vb])

        diag = torch.cat([all_h[None], rows + lam, cols + lam])
        direction = _cg(matvec, -grad, diag, min(0.1, float(grad.norm())))
        del h, matvec                       # free n x n before the line search needs it
        x, value = _backtrack(loss, x, direction, value)
    raise model.NotConverged(f"N1: max |gradient| {worst:.3g} > {tol}")


def _cg(matvec, rhs, diag, rtol, max_iter=1000):
    x = torch.zeros_like(rhs)
    r = rhs.clone()
    z = r / diag
    d = z.clone()
    rz = r @ z
    stop = rtol * float(rhs.norm())
    for _ in range(max_iter):
        q = matvec(d)
        step = rz / (d @ q)
        x += step * d
        r -= step * q
        if float(r.norm()) <= stop:
            break
        z = r / diag
        rz, previous = r @ z, rz
        d = z + (rz / previous) * d
    return x


def fit_logistic(x, y, cat=None, n_cat=0, ridge=0.0, tol=model.GRAD_TOL):
    """model.fit_logistic on the device; `x` is cells x columns, or a list of device columns."""
    y = y if torch.is_tensor(y) else _to(np.asarray(y), F64)
    if not isinstance(x, list):
        x = list(_to(np.asarray(x, dtype=float).T, F64))
    k = n_cat if cat is not None else 0
    m = len(x)
    if k:                                    # sorted by category: its sums are sums of slices
        order = torch.argsort(_to(cat, torch.int64), stable=True)
        x, y = [v[order] for v in x], y[order]
        sizes = np.bincount(cat, minlength=k).tolist()
        code = torch.repeat_interleave(torch.arange(k, device=DEVICE),
                                       torch.tensor(sizes, device=DEVICE))

    def by_cat(v):
        return torch.stack([part.sum() for part in torch.split(v, sizes)])

    def eta_of(w):
        eta = w[k] * x[0]
        for a in range(1, m):
            eta = torch.add(eta, x[a], alpha=w[k + a])
        return eta + _to(w[:k])[code] if k else eta

    def loss(w):
        return float(_loss_terms(eta_of(w), y).sum()) + 0.5 * ridge * float(w[:k] @ w[:k])

    w = np.zeros(k + m)                      # the few parameters live on the host
    value = loss(w)
    for _ in range(model.MAX_NEWTON):
        p = torch.sigmoid(eta_of(w))
        r = p - y
        h = p * (1.0 - p)
        xh = [v * h for v in x]
        upper = [(a, b) for a in range(m) for b in range(a, m)]
        numbers = torch.stack([(v * r).sum() for v in x]
                              + [(x[a] * xh[b]).sum() for a, b in upper]).cpu().numpy()
        grad = numbers[:m]
        hess = np.zeros((k + m, k + m))
        for (a, b), v in zip(upper, numbers[m:]):
            hess[k + a, k + b] = hess[k + b, k + a] = v
        if k:
            grad = np.concatenate([by_cat(r).cpu().numpy() + ridge * w[:k], grad])
            hess[:k, :k] = np.diag(by_cat(h).cpu().numpy() + ridge)
            for a in range(m):
                hess[:k, k + a] = hess[k + a, :k] = by_cat(xh[a]).cpu().numpy()
        worst = np.abs(grad).max()
        if worst <= tol:
            return w
        w, value = _backtrack(loss, w, -np.linalg.solve(hess, grad), value)
    raise model.NotConverged(f"logistic: max |gradient| {worst:.3g} > {tol}")


def _rewire(weights, allowed, threshold, rng, type_lin=None, rounds=None):
    """rewire.rewire on device tensors: `weights` n x n integers, `allowed` flat bool."""
    n = weights.shape[0]
    flat = torch.nonzero(weights.ravel()).ravel()
    if not bool(allowed[flat].all()):
        raise host.RewireError("weights outside the allowed (unsealed scored) cells")
    value = weights.ravel()[flat]
    src, dst = flat // n, flat % n
    above = value >= threshold
    if not bool(above.any()):
        raise host.RewireError("no edge above threshold to rewire")
    group = above.long()
    if type_lin is not None:
        group = group + 2 * (type_lin[src] * (int(type_lin.max()) + 1) + type_lin[dst])

    # Same proposals and same acceptances as rewire.rewire, but with fixed shapes: a rejected swap
    # adds 0. Integer index_add is exact, whatever the order.
    occupied = torch.zeros(n * n, dtype=torch.int8, device=DEVICE)
    occupied[flat] = 1
    wanted = torch.zeros(n * n, dtype=torch.int32, device=DEVICE)
    for _ in range(host.ROUNDS if rounds is None else rounds):
        order = torch.argsort(_to(rng.random(len(flat))), stable=True)
        order = order[torch.argsort(group[order], stable=True)]
        offset = int(rng.integers(2))
        half = (len(order) - offset) // 2
        i = order[offset:offset + 2 * half:2]
        j = order[offset + 1:offset + 2 * half:2]
        src_i, src_j, dst_i, dst_j = src[i] * n, src[j] * n, dst[i], dst[j]
        new_i, new_j = src_i + dst_j, src_j + dst_i
        ok = ((group[i] == group[j]) & (src_i != src_j) & (dst_i != dst_j)
              & allowed[new_i] & allowed[new_j] & (occupied[new_i] == 0) & (occupied[new_j] == 0))
        both, votes = torch.cat([new_i, new_j]), ok.int().repeat(2)
        wanted.index_add_(0, both, votes)
        ok = ok & (wanted[new_i] == 1) & (wanted[new_j] == 1)
        wanted[both] = 0
        change = ok.to(torch.int8)
        occupied.index_add_(0, torch.cat([src_i + dst_i, src_j + dst_j]), -change.repeat(2))
        occupied.index_add_(0, both, change.repeat(2))
        dst[i], dst[j] = torch.where(ok, dst_j, dst_i), torch.where(ok, dst_i, dst_j)

    out = torch.zeros(n * n, dtype=weights.dtype, device=DEVICE)
    out[src * n + dst] = value
    moved = {}
    for name, members in (("above", above), ("below", ~above)):
        original = torch.zeros(n * n, dtype=torch.bool, device=DEVICE)
        original[flat[members]] = True
        count = int(members.sum())
        kept = int(original[src[members] * n + dst[members]].sum())
        moved[f"moved_{name}"] = 1.0 - kept / count if count else None
    if type_lin is None and moved["moved_above"] < host.MIN_MOVED:
        raise host.RewireError(f"only {moved['moved_above']:.3f} of edges above threshold moved; "
                               f"{host.MIN_MOVED} required")
    return out, moved


def rewire(weights, allowed, threshold, rng, type_lin=None):
    """Drop-in for rewire.rewire: arrays in, arrays out."""
    lin = None if type_lin is None else _to(type_lin)
    out, moved = _rewire(_to(weights), _to(np.asarray(allowed, bool).ravel()), threshold, rng, lin)
    return out.cpu().numpy().reshape(weights.shape), moved


class Ranked:
    """metrics.Ranked on the device. Weights are integers, so every count is exact."""

    def __init__(self, score, y):
        ranked, self.order = torch.sort(-torch.round(score, decimals=SCORE_DECIMALS), stable=True)
        last = torch.ones(1, dtype=torch.bool, device=DEVICE)
        self.ends = torch.nonzero(torch.cat([ranked[1:] != ranked[:-1], last])).ravel()
        self.y = y[self.order]

    def ap(self, weight=None):
        """AP for each row of `weight` (draws x cells, integers), or one AP without weights."""
        w = torch.ones((1, len(self.y)), dtype=torch.int64, device=DEVICE) if weight is None \
            else weight[:, self.order]
        positive = torch.cumsum(w * self.y, 1)[:, self.ends].to(F64)
        total = torch.cumsum(w, 1)[:, self.ends].to(F64)
        gain = torch.diff(positive, dim=1, prepend=torch.zeros_like(positive[:, :1]))
        precision = torch.where(total > 0, positive / total.clamp(min=1), 0.0)
        return (gain * precision).sum(1) / positive[:, -1]       # NaN if no positive weight


def null_arm(folds, tables, source, cell_fold, sealed, threshold, seeds, type_lin=None):
    """The rewirings of one arm: for each seed, what pipeline._rewire_task returns.

    `folds`: per dev fold a dict with F (hidden), z_train, y_train, y and keep[table].
    """
    release()
    weights = _to(source)
    allowed = _to(((cell_fold >= 0) & ~sealed).ravel())
    lin = None if type_lin is None else _to(type_lin)
    ready = []
    for f, d in enumerate(folds):
        hidden = _to(np.flatnonzero(cell_fold == f))
        train = _to(np.flatnonzero((cell_fold >= 0) & ~sealed & (cell_fold != f)))
        z, y = _to(d["F"], F64), _to(d["y"])
        keep = {t: _to(d["keep"][t]) for t in tables}
        floor = {t: float(Ranked(z[k], y[k]).ap()) for t, k in keep.items()}
        ready.append((hidden, train, z, y, keep, floor, _to(d["z_train"], F64), _to(d["y_train"])))
    out = []
    for seed in seeds:
        rewired, moved = _rewire(weights, allowed, threshold, np.random.default_rng(seed), lin)
        carried = torch.log1p(rewired.to(F64))
        r = {t: [] for t in tables}
        for hidden, train, z, y, keep, floor, z_train, y_train in ready:
            beta = fit_logistic([torch.ones_like(z_train), z_train, carried[train]],
                                y_train.to(F64))
            score = beta[0] + beta[1] * z + beta[2] * carried[hidden]
            for t, k in keep.items():
                r[t].append(float(Ranked(score[k], y[k]).ap()) - floor[t])
        out.append({"R": {t: float(np.mean(v)) for t, v in r.items()}, **moved})
    return out


def bootstrap_r(folds, multiplicities):
    """metrics.bootstrap_r on the device, many draws at once."""
    release()
    mult = _to(multiplicities, torch.int64)
    total = torch.zeros(len(mult), device=DEVICE, dtype=F64)
    for y, f, c, a, b in folds:
        y, a, b = _to(np.asarray(y, bool)), _to(a), _to(b)
        ranked_f, ranked_c = Ranked(_to(f, F64), y), Ranked(_to(c, F64), y)
        size = max(1, BATCH_CELLS // len(y))
        for start in range(0, len(mult), size):
            part = mult[start:start + size]
            weight = part[:, a] * part[:, b]
            total[start:start + size] += ranked_c.ap(weight) - ranked_f.ap(weight)
    return (total / len(folds)).cpu().numpy()
