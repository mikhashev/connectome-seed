"""Discrete Dpr/DIP lock-and-key adhesion solver, N1/BF_K baselines, and Tier-2 mask guard."""
import csv
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

REPO_ROOT = Path(__file__).resolve().parents[5]
TIER2_REGISTRY_PATH = REPO_ROOT / "results" / "genome" / "tier2_blocks_registry.json"
BANK_DIR = REPO_ROOT / "results" / "genome" / "bank"


def _sigmoid(x):
    x_clip = np.clip(x, -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-x_clip))


def _bce_loss(logits, y):
    log_p = -np.logaddexp(0.0, -logits)
    log_q = -np.logaddexp(0.0, logits)
    return float(-np.sum(y * log_p + (1.0 - y) * log_q))


def load_tier2_registry(registry_path=None):
    p = TIER2_REGISTRY_PATH if registry_path is None else Path(registry_path)
    return json.loads(p.read_text(encoding="utf-8"))


def sealed_tier2_cell_set(registry_path=None):
    reg = load_tier2_registry(registry_path)
    cells = set()
    for block in reg["tier2_sealed_blocks"].values():
        for s in block["sources"]:
            for t in block["targets"]:
                cells.add((s, t))
    return cells


def assert_not_sealed_tier2(block_cells, registry_path=None):
    """Refuse if any (src_name, tar_name) cell belongs to a sealed Tier-2 block."""
    sealed = sealed_tier2_cell_set(registry_path)
    hits = [tuple(c) for c in block_cells if tuple(c) in sealed]
    if hits:
        raise ValueError(
            f"REFUSED (ADR-006): sealed Tier-2 cells cannot enter Tier-1 training/evaluation: {hits[:5]}"
        )


def load_flyvis_bank_grid(bank_dir=None):
    """Load ordered 65 cell types and 65x65 binary connectivity matrix from tracked CSVs."""
    bdir = BANK_DIR if bank_dir is None else Path(bank_dir)
    with open(bdir / "types.csv", encoding="utf-8") as fh:
        rows = sorted(
            csv.DictReader(line for line in fh if not line.startswith("#")),
            key=lambda r: int(r["node_order_index"]),
        )
    type_names = [r["type_name"] for r in rows]
    idx = {name: i for i, name in enumerate(type_names)}
    Y = np.zeros((len(type_names), len(type_names)), dtype=np.float64)
    with open(bdir / "type_pairs.csv", encoding="utf-8") as fh:
        for r in csv.DictReader(line for line in fh if not line.startswith("#")):
            if r.get("instantiated", "True") != "True":
                continue
            Y[idx[r["src"]], idx[r["tar"]]] = 1.0
    return type_names, Y


def build_tier1_masks(type_names, dev_block_name, registry_path=None):
    """Return (mask_train = all - dev - T2-1 - T2-2, eval_cells) with strict Tier-2 exclusion."""
    reg = load_tier2_registry(registry_path)
    dev_blocks = reg["tier1_dev_blocks_reclassified"]
    if dev_block_name not in dev_blocks:
        raise ValueError(
            f"REFUSED (ADR-006): {dev_block_name!r} is not an allowed Tier-1 dev block ({sorted(dev_blocks)})"
        )
    block = dev_blocks[dev_block_name]
    idx = {name: i for i, name in enumerate(type_names)}
    n = len(type_names)

    eval_name_pairs = [(s, t) for s in block["sources"] for t in block["targets"]]
    eval_cells = [(idx[s], idx[t]) for s, t in eval_name_pairs]

    mask_train = np.ones((n, n), dtype=bool)
    for i, j in eval_cells:
        mask_train[i, j] = False

    sealed_pairs = sealed_tier2_cell_set(registry_path)
    for s, t in sealed_pairs:
        if s in idx and t in idx:
            mask_train[idx[s], idx[t]] = False

    train_s, train_t = np.nonzero(mask_train)
    train_name_pairs = [(type_names[i], type_names[j]) for i, j in zip(train_s, train_t)]
    assert_not_sealed_tier2(eval_name_pairs, registry_path)
    assert_not_sealed_tier2(train_name_pairs, registry_path)
    return {
        "mask_train": mask_train,
        "eval_cells": eval_cells,
        "eval_name_pairs": eval_name_pairs,
        "excluded_sealed_count": len(sealed_pairs),
    }


def _candidate_tag_vectors(K, max_tags):
    vecs = [np.zeros(K, dtype=np.float64)]
    for m in range(1, max_tags + 1):
        for comb in combinations(range(K), m):
            v = np.zeros(K, dtype=np.float64)
            v[list(comb)] = 1.0
            vecs.append(v)
    return np.stack(vecs, axis=0)


def _check_mask_sealed(mask, type_names, registry_path):
    if type_names is None:
        return
    tr_s, tr_t = np.nonzero(mask)
    assert_not_sealed_tier2([(type_names[i], type_names[j]) for i, j in zip(tr_s, tr_t)], registry_path)


def fit_n1(Y, mask_train, l2=1.0, type_names=None, registry_path=None):
    """Fit additive degree baseline logit P(s,t) = c + a[s] + b[t] on mask_train only."""
    n = Y.shape[0]
    mask = np.asarray(mask_train, dtype=bool)
    _check_mask_sealed(mask, type_names, registry_path)
    tr_s, tr_t = np.nonzero(mask)
    tr_y = np.asarray(Y[tr_s, tr_t], dtype=np.float64)
    p0 = float(np.clip(tr_y.mean() if len(tr_y) else 0.5, 1e-4, 1.0 - 1e-4))
    x0 = np.zeros(1 + 2 * n, dtype=np.float64)
    x0[0] = float(np.log(p0 / (1.0 - p0)))

    def obj_and_grad(x):
        c = x[0]
        a = x[1 : 1 + n]
        b = x[1 + n :]
        eta = c + a[tr_s] + b[tr_t]
        p = _sigmoid(eta)
        err = p - tr_y
        loss = _bce_loss(eta, tr_y) + 0.5 * l2 * float(np.sum(a * a) + np.sum(b * b))
        grad = np.empty_like(x)
        grad[0] = float(err.sum())
        grad[1 : 1 + n] = np.bincount(tr_s, weights=err, minlength=n) + l2 * a
        grad[1 + n :] = np.bincount(tr_t, weights=err, minlength=n) + l2 * b
        return loss, grad

    res = minimize(obj_and_grad, x0, jac=True, method="L-BFGS-B")
    c = float(res.x[0])
    a = res.x[1 : 1 + n].copy()
    b = res.x[1 + n :].copy()
    ma = float(a.mean())
    mb = float(b.mean())
    a -= ma
    b -= mb
    c += ma + mb
    return c, a, b


def _update_weights_w(base_eta, tr_s, tr_t, tr_y, R, L, w0, l2_w, nonnegative_w=True):
    feat = R[tr_s] * L[tr_t]
    w_start = np.maximum(w0, 0.0) if nonnegative_w else w0
    bounds = [(0.0, 10.0) if nonnegative_w else (-10.0, 10.0)] * len(w0)

    def obj_and_grad(w):
        eta = base_eta + feat @ w
        p = _sigmoid(eta)
        loss = _bce_loss(eta, tr_y) + 0.5 * l2_w * float(np.sum(w * w))
        grad = feat.T @ (p - tr_y) + l2_w * w
        return loss, grad

    res = minimize(obj_and_grad, w_start, jac=True, method="L-BFGS-B", bounds=bounds)
    return res.x.copy()


def _spectral_init(Y_masked, mask, c, a, b, K, max_tags=1):
    """Initialize K discrete receptor/ligand tag pairs from positive SVD factors of N1 residual."""
    n = Y_masked.shape[0]
    p_n1 = _sigmoid(c + a[:, None] + b[None, :])
    resid = np.where(mask, Y_masked - p_n1, 0.0)
    U, S, Vt = np.linalg.svd(resid, full_matrices=False)
    r_init = np.zeros((n, K), dtype=np.float64)
    l_init = np.zeros((n, K), dtype=np.float64)
    pairs = []
    for m in range(min(K, len(S))):
        u_m = U[:, m]
        v_m = Vt[m, :]
        if np.max(u_m) * np.max(v_m) >= np.max(-u_m) * np.max(-v_m):
            pairs.append((u_m * np.sqrt(S[m]), v_m * np.sqrt(S[m])))
        else:
            pairs.append((-u_m * np.sqrt(S[m]), -v_m * np.sqrt(S[m])))
    u_mat = np.stack([p[0] for p in pairs] + [np.zeros(n)] * max(0, K - len(pairs)), axis=1)
    v_mat = np.stack([p[1] for p in pairs] + [np.zeros(n)] * max(0, K - len(pairs)), axis=1)
    for i in range(n):
        u_ord = np.argsort(-u_mat[i])[:max_tags]
        top_u = float(u_mat[i, u_ord[0]])
        if top_u > 0:
            for k in u_ord:
                if u_mat[i, k] > 0.35 * top_u:
                    r_init[i, k] = 1.0
        v_ord = np.argsort(-v_mat[i])[:max_tags]
        top_v = float(v_mat[i, v_ord[0]])
        if top_v > 0:
            for k in v_ord:
                if v_mat[i, k] > 0.35 * top_v:
                    l_init[i, k] = 1.0
    w_init = np.full(K, 2.0, dtype=np.float64)
    return r_init, l_init, w_init


def fit_dpr_dip(
    Y,
    mask_train,
    K=6,
    max_tags=2,
    l2_n1=1.0,
    l2_w=1.0,
    n_restarts=5,
    seed=0,
    type_names=None,
    registry_path=None,
    nonnegative_w=True,
):
    """Fit discrete lock-and-key adhesion tags (R, L in {0,1}^{n x K}, w in R^K) on mask_train."""
    n = Y.shape[0]
    mask = np.asarray(mask_train, dtype=bool)
    _check_mask_sealed(mask, type_names, registry_path)
    Y_masked = np.where(mask, np.asarray(Y, dtype=np.float64), 0.0)

    c, a, b = fit_n1(Y_masked, mask, l2=l2_n1)
    tr_s, tr_t = np.nonzero(mask)
    tr_y = Y_masked[tr_s, tr_t]
    base_eta = c + a[tr_s] + b[tr_t]

    candidates = _candidate_tag_vectors(K, max_tags)
    row_to_tr = [np.flatnonzero(tr_s == s) for s in range(n)]
    col_to_tr = [np.flatnonzero(tr_t == t) for t in range(n)]

    best = None
    best_obj = float("inf")
    spec_r, spec_l, spec_w = _spectral_init(Y_masked, mask, c, a, b, K, max_tags=max_tags)

    for r_idx in range(n_restarts):
        if r_idx == 0:
            R, L, w = spec_r.copy(), spec_l.copy(), spec_w.copy()
        else:
            rng = np.random.default_rng(seed + r_idx)
            R = candidates[rng.integers(1, len(candidates), size=n)].copy()
            L = candidates[rng.integers(1, len(candidates), size=n)].copy()
            w = np.full(K, 2.0, dtype=np.float64)

        w = _update_weights_w(
            base_eta, tr_s, tr_t, tr_y, R, L, w, l2_w, nonnegative_w=nonnegative_w
        )

        for _ in range(20):
            changed = False
            for s in range(n):
                idx = row_to_tr[s]
                if len(idx) == 0:
                    continue
                b_loc = base_eta[idx]
                y_loc = tr_y[idx]
                feats = L[tr_t[idx]] * w[None, :]
                cand_logits = b_loc[:, None] + feats @ candidates.T
                log_p = -np.logaddexp(0.0, -cand_logits)
                log_q = -np.logaddexp(0.0, cand_logits)
                losses = -np.sum(y_loc[:, None] * log_p + (1.0 - y_loc)[:, None] * log_q, axis=0)
                pick = int(np.argmin(losses))
                if not np.array_equal(R[s], candidates[pick]):
                    R[s] = candidates[pick]
                    changed = True

            for t in range(n):
                idx = col_to_tr[t]
                if len(idx) == 0:
                    continue
                b_loc = base_eta[idx]
                y_loc = tr_y[idx]
                feats = R[tr_s[idx]] * w[None, :]
                cand_logits = b_loc[:, None] + feats @ candidates.T
                log_p = -np.logaddexp(0.0, -cand_logits)
                log_q = -np.logaddexp(0.0, cand_logits)
                losses = -np.sum(y_loc[:, None] * log_p + (1.0 - y_loc)[:, None] * log_q, axis=0)
                pick = int(np.argmin(losses))
                if not np.array_equal(L[t], candidates[pick]):
                    L[t] = candidates[pick]
                    changed = True

            w = _update_weights_w(
            base_eta, tr_s, tr_t, tr_y, R, L, w, l2_w, nonnegative_w=nonnegative_w
        )
            if not changed:
                break

        eta_full = base_eta + np.sum(R[tr_s] * L[tr_t] * w[None, :], axis=1)
        obj = _bce_loss(eta_full, tr_y) + 0.5 * l2_w * float(np.sum(w * w))
        if obj < best_obj:
            best_obj = obj
            best = {
                "c": float(c),
                "a": a.copy(),
                "b": b.copy(),
                "R": R.copy(),
                "L": L.copy(),
                "w": w.copy(),
                "K": int(K),
                "max_tags": int(max_tags),
                "train_obj": float(obj),
            }
    return best


def fit_bf_baseline(
    Y,
    mask_train,
    rank=8,
    l2_n1=1.0,
    l2_uv=2.0,
    n_restarts=3,
    seed=0,
    type_names=None,
    registry_path=None,
):
    """Fit continuous rank-K bilinear baseline N1 + U @ V^T on mask_train for fold parity vs Dpr/DIP."""
    n = Y.shape[0]
    mask = np.asarray(mask_train, dtype=bool)
    _check_mask_sealed(mask, type_names, registry_path)
    Y_masked = np.where(mask, np.asarray(Y, dtype=np.float64), 0.0)
    c, a, b = fit_n1(Y_masked, mask, l2=l2_n1)
    tr_s, tr_t = np.nonzero(mask)
    tr_y = Y_masked[tr_s, tr_t]
    base_eta = c + a[tr_s] + b[tr_t]
    split = n * rank

    def obj_and_grad(x):
        U = x[:split].reshape(n, rank)
        V = x[split:].reshape(n, rank)
        eta = base_eta + np.sum(U[tr_s] * V[tr_t], axis=1)
        p = _sigmoid(eta)
        err = p - tr_y
        loss = _bce_loss(eta, tr_y) + 0.5 * l2_uv * float(np.sum(U * U) + np.sum(V * V))
        gU = l2_uv * U
        gV = l2_uv * V
        for k in range(rank):
            np.add.at(gU[:, k], tr_s, err * V[tr_t, k])
            np.add.at(gV[:, k], tr_t, err * U[tr_s, k])
        return loss, np.concatenate([gU.ravel(), gV.ravel()])

    best = None
    best_obj = float("inf")
    rng = np.random.default_rng(seed)
    for _ in range(n_restarts):
        x0 = rng.normal(0.0, 0.1, size=2 * split)
        res = minimize(obj_and_grad, x0, jac=True, method="L-BFGS-B", options={"maxiter": 150})
        if res.fun < best_obj:
            best_obj = float(res.fun)
            best = {
                "c": float(c),
                "a": a.copy(),
                "b": b.copy(),
                "U": res.x[:split].reshape(n, rank).copy(),
                "V": res.x[split:].reshape(n, rank).copy(),
                "rank": int(rank),
                "train_obj": best_obj,
            }
    return best


def predict_proba(params, cells):
    """Return predicted probabilities for integer index pairs cells (m, 2)."""
    s = np.asarray([c[0] for c in cells], dtype=np.int64)
    t = np.asarray([c[1] for c in cells], dtype=np.int64)
    logits = (
        params["c"]
        + params["a"][s]
        + params["b"][t]
        + np.sum(params["R"][s] * params["L"][t] * params["w"][None, :], axis=1)
    )
    return _sigmoid(logits)


def predict_bf_proba(params, cells):
    """Return predicted probabilities for continuous BF_K baseline on cells."""
    s = np.asarray([c[0] for c in cells], dtype=np.int64)
    t = np.asarray([c[1] for c in cells], dtype=np.int64)
    logits = (
        params["c"]
        + params["a"][s]
        + params["b"][t]
        + np.sum(params["U"][s] * params["V"][t], axis=1)
    )
    return _sigmoid(logits)


def predict_n1_proba(params, cells):
    s = np.asarray([c[0] for c in cells], dtype=np.int64)
    t = np.asarray([c[1] for c in cells], dtype=np.int64)
    return _sigmoid(params["c"] + params["a"][s] + params["b"][t])


def auc_mann_whitney(y_true, scores):
    """Pairwise Mann-Whitney AUC with 0.5 tie credit."""
    y = np.asarray(y_true, dtype=bool)
    sc = np.asarray(scores, dtype=np.float64)
    pos = sc[y]
    neg = sc[~y]
    if len(pos) == 0 or len(neg) == 0:
        return 0.5
    diff = pos[:, None] - neg[None, :]
    return float(np.mean((diff > 0) + 0.5 * (diff == 0)))


def make_synthetic_dpr_dip_world(n_types=65, K=4, signal_w=4.5, seed=0, tags_per_type=1):
    """Build a synthetic Dpr/DIP lock-and-key world holding out an 8x8 block (types 0..7 x 8..15)."""
    rng = np.random.default_rng(seed)
    R_true = np.zeros((n_types, K), dtype=np.float64)
    L_true = np.zeros((n_types, K), dtype=np.float64)
    for i in range(n_types):
        for k in rng.choice(K, size=min(tags_per_type, K), replace=False):
            R_true[i, int(k)] = 1.0
        for k in rng.choice(K, size=min(tags_per_type, K), replace=False):
            L_true[i, int(k)] = 1.0
    for i in range(8):
        R_true[i] = 0.0
        R_true[i, 0 if i < 4 else 1] = 1.0
        if tags_per_type >= 2 and K >= 4:
            R_true[i, 2 if (i % 2 == 0) else 3] = 1.0
    for j in range(8, 16):
        L_true[j] = 0.0
        L_true[j, 0 if j < 12 else 1] = 1.0
        if tags_per_type >= 2 and K >= 4:
            L_true[j, 2 if (j % 2 == 0) else 3] = 1.0

    a_true = rng.normal(0.0, 0.4, size=n_types)
    b_true = rng.normal(0.0, 0.4, size=n_types)
    a_true[:8] = 0.0
    b_true[8:16] = 0.0

    logits = -2.2 + a_true[:, None] + b_true[None, :] + signal_w * (R_true @ L_true.T)
    probs = _sigmoid(logits)
    Y = (rng.uniform(size=(n_types, n_types)) < probs).astype(np.float64)
    block_match = (R_true[:8] @ L_true[8:16].T) > 0.5
    Y[:8, 8:16] = block_match.astype(np.float64)

    block_mask = np.zeros((n_types, n_types), dtype=bool)
    block_mask[:8, 8:16] = True
    train_mask = ~block_mask
    block_cells = [(s, t) for s in range(8) for t in range(8, 16)]
    return Y, train_mask, block_cells
