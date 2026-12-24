"""Degree-preserving double-edge swaps: S and S_block (plan sections 6, 7.5).

a->b, c->d  =>  a->d, c->b; each weight stays with its source. Swaps happen only between edges of
the same class (weight >= threshold, or below it), so in- and out-degree are exactly kept in both
classes. A swap never lands on a sealed, disallowed or occupied cell. Proposals are made in
batches: each round pairs every edge of a group at most once, and conflicting proposals are dropped.
"""
import numpy as np

MIN_MOVED = 0.90
ROUNDS = 50         # mixing effort only; the gate above is the plan's and does not move with it


class RewireError(RuntimeError):
    pass


def rewire(weights, allowed, threshold, rng, type_lin=None, rounds=ROUNDS):
    """Return (rewired weights, {"moved_above", "moved_below"}).

    `weights` must be zero outside `allowed`. With `type_lin` (S_block) swaps are further limited
    to edges of the same ordered hemilineage pair, and there is no moved-share gate.
    """
    n = weights.shape[0]
    allowed_flat = np.asarray(allowed, dtype=bool).ravel()
    flat = np.flatnonzero(weights)
    if not allowed_flat[flat].all():
        raise RewireError("weights outside the allowed (unsealed scored) cells")
    value = weights.ravel()[flat]
    src, dst = flat // n, flat % n
    above = value >= threshold
    if not above.any():
        raise RewireError("no edge above threshold to rewire")
    group = above.astype(np.int64)
    if type_lin is not None:
        L = int(type_lin.max()) + 1
        group = group + 2 * (type_lin[src] * L + type_lin[dst])

    occupied = np.zeros(n * n, dtype=bool)
    occupied[flat] = True
    for _ in range(rounds):
        order = np.lexsort((rng.random(len(flat)), group))
        offset = int(rng.integers(2))
        half = (len(order) - offset) // 2
        i = order[offset:offset + 2 * half:2]
        j = order[offset + 1:offset + 2 * half:2]
        new_i = src[i] * n + dst[j]
        new_j = src[j] * n + dst[i]
        ok = ((group[i] == group[j]) & (src[i] != src[j]) & (dst[i] != dst[j])
              & allowed_flat[new_i] & allowed_flat[new_j]
              & ~occupied[new_i] & ~occupied[new_j])
        i, j, new_i, new_j = i[ok], j[ok], new_i[ok], new_j[ok]
        keys = np.concatenate([new_i, new_j])
        _, inverse, counts = np.unique(keys, return_inverse=True, return_counts=True)
        unique = counts[inverse] == 1
        ok = unique[:len(i)] & unique[len(i):]
        i, j, new_i, new_j = i[ok], j[ok], new_i[ok], new_j[ok]
        occupied[src[i] * n + dst[i]] = False
        occupied[src[j] * n + dst[j]] = False
        occupied[new_i] = True
        occupied[new_j] = True
        dst_i = dst[i].copy()
        dst[i] = dst[j]
        dst[j] = dst_i

    out = np.zeros(n * n, dtype=weights.dtype)
    out[src * n + dst] = value
    moved = {}
    for name, members in (("above", above), ("below", ~above)):
        original = np.zeros(n * n, dtype=bool)
        original[flat[members]] = True
        count = int(members.sum())
        kept = int(np.count_nonzero(original[src[members] * n + dst[members]]))
        moved[f"moved_{name}"] = 1.0 - kept / count if count else None
    if type_lin is None and moved["moved_above"] < MIN_MOVED:
        raise RewireError(f"only {moved['moved_above']:.3f} of edges above threshold moved; "
                          f"{MIN_MOVED} required")
    return out.reshape(n, n), moved
