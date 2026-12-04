"""Reproducible Tier-1 CPU evaluation & mechanism diagnostics for Pilot 1 (Dpr/DIP).

Evaluates strictly on Tier-1 dev blocks (Block_A, Block_B) with all 128 sealed
Tier-2 cells (T2-1, T2-2) excluded via build_tier1_masks(). Never fits or scores
any model on T2-1 or T2-2.
"""
import json
from pathlib import Path
import sys
import time

import numpy as np
from scipy.optimize import minimize

RULE_DIR = Path(__file__).resolve().parent
C6_DIR = RULE_DIR.parents[1]
for p in (str(RULE_DIR), str(C6_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import dpr_dip_solver as D
import harness as H


def mean_bce(y_true, probs):
    y = np.asarray(y_true, dtype=np.float64)
    p = np.clip(np.asarray(probs, dtype=np.float64), 1e-12, 1.0 - 1e-12)
    return float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))


def hanley_mcneil_h0_se(y_true):
    y = np.asarray(y_true, dtype=bool)
    m = int(y.sum())
    n = int((~y).sum())
    return float(np.sqrt((m + n + 1.0) / (12.0 * m * n))), m, n


def discrete_diagnostics(Y, mask_train, eval_cells, n1_params, fit):
    tr_s, tr_t = np.nonzero(mask_train)
    tr_y = Y[tr_s, tr_t]
    c, a, b = n1_params
    base_tr = c + a[tr_s] + b[tr_t]
    p_n1_tr = D._sigmoid(base_tr)
    disc_tr = np.sum(fit["R"][tr_s] * fit["L"][tr_t] * fit["w"][None, :], axis=1)
    p_dpr_tr = D._sigmoid(base_tr + disc_tr)
    delta_train_bce = mean_bce(tr_y, p_n1_tr) - mean_bce(tr_y, p_dpr_tr)

    es = np.asarray([s for s, _ in eval_cells], dtype=np.int64)
    et = np.asarray([t for _, t in eval_cells], dtype=np.int64)
    disc_ev = np.sum(fit["R"][es] * fit["L"][et] * fit["w"][None, :], axis=1)
    w = fit["w"]
    return {
        "w_l1": round(float(np.sum(np.abs(w))), 4),
        "w_max": round(float(np.max(w)), 4),
        "n_eval_nonzero_disc": int(np.sum(np.abs(disc_ev) > 1e-9)),
        "mean_abs_disc_logit_eval": round(float(np.mean(np.abs(disc_ev))), 4),
        "delta_train_bce_vs_n1": round(float(delta_train_bce), 6),
    }


def block_a_biclique_oracle(type_names):
    idx = {n: i for i, n in enumerate(type_names)}
    on_src = ["Mi1", "Tm3", "Mi4", "Mi9"]
    on_tar = ["T4a", "T4b", "T4c", "T4d"]
    off_src = ["Tm1", "Tm2", "Tm4", "Tm9"]
    off_tar = ["T5a", "T5b", "T5c", "T5d"]
    return (
        {idx[x] for x in on_src},
        {idx[x] for x in on_tar},
        {idx[x] for x in off_src},
        {idx[x] for x in off_tar},
    )


def _weighted_w_update(base_eta, tr_s, tr_t, tr_y, tr_wt, R, L, w0, l2_w):
    feat = R[tr_s] * L[tr_t]
    w_start = np.maximum(w0, 0.0)
    bounds = [(0.0, 10.0)] * len(w0)

    def obj_and_grad(w):
        eta = base_eta + feat @ w
        p = D._sigmoid(eta)
        log_p = -np.logaddexp(0.0, -eta)
        log_q = -np.logaddexp(0.0, eta)
        loss = float(-np.sum(tr_wt * (tr_y * log_p + (1.0 - tr_y) * log_q))) + 0.5 * l2_w * float(np.sum(w * w))
        grad = feat.T @ (tr_wt * (p - tr_y)) + l2_w * w
        return loss, grad

    res = minimize(obj_and_grad, w_start, jac=True, method="L-BFGS-B", bounds=bounds)
    return res.x.copy()


def _coord_descent(base_eta, tr_s, tr_t, tr_y, tr_wt, R, L, w, candidates, l2_w, pinned_s=(), pinned_t=()):
    n = R.shape[0]
    row_to_tr = [np.flatnonzero(tr_s == s) for s in range(n)]
    col_to_tr = [np.flatnonzero(tr_t == t) for t in range(n)]
    w = _weighted_w_update(base_eta, tr_s, tr_t, tr_y, tr_wt, R, L, w, l2_w)
    for _ in range(20):
        changed = False
        for s in range(n):
            if s in pinned_s:
                continue
            ii = row_to_tr[s]
            if len(ii) == 0:
                continue
            feats = L[tr_t[ii]] * w[None, :]
            logits = base_eta[ii, None] + feats @ candidates.T
            log_p = -np.logaddexp(0.0, -logits)
            log_q = -np.logaddexp(0.0, logits)
            losses = -np.sum(tr_wt[ii, None] * (tr_y[ii, None] * log_p + (1.0 - tr_y[ii, None]) * log_q), axis=0)
            pick = int(np.argmin(losses))
            if not np.array_equal(R[s], candidates[pick]):
                R[s] = candidates[pick]
                changed = True
        for t in range(n):
            if t in pinned_t:
                continue
            ii = col_to_tr[t]
            if len(ii) == 0:
                continue
            feats = R[tr_s[ii]] * w[None, :]
            logits = base_eta[ii, None] + feats @ candidates.T
            log_p = -np.logaddexp(0.0, -logits)
            log_q = -np.logaddexp(0.0, logits)
            losses = -np.sum(tr_wt[ii, None] * (tr_y[ii, None] * log_p + (1.0 - tr_y[ii, None]) * log_q), axis=0)
            pick = int(np.argmin(losses))
            if not np.array_equal(L[t], candidates[pick]):
                L[t] = candidates[pick]
                changed = True
        w = _weighted_w_update(base_eta, tr_s, tr_t, tr_y, tr_wt, R, L, w, l2_w)
        if not changed:
            break
    eta_full = base_eta + np.sum(R[tr_s] * L[tr_t] * w[None, :], axis=1)
    log_p = -np.logaddexp(0.0, -eta_full)
    log_q = -np.logaddexp(0.0, eta_full)
    obj = float(-np.sum(tr_wt * (tr_y * log_p + (1.0 - tr_y) * log_q))) + 0.5 * l2_w * float(np.sum(w * w))
    return R, L, w, obj


def run_mechanism_tests(type_names, Y):
    masks = D.build_tier1_masks(type_names, "Block_A")
    mask_train = masks["mask_train"]
    eval_cells = masks["eval_cells"]
    y_eval = np.array([Y[s, t] for s, t in eval_cells], dtype=np.float64)
    c, a, b = D.fit_n1(Y, mask_train, l2=1.0, type_names=type_names)
    tr_s, tr_t = np.nonzero(mask_train)
    tr_y = Y[tr_s, tr_t]
    base_eta = c + a[tr_s] + b[tr_t]
    tr_wt_unit = np.ones_like(tr_y)

    on_s, on_t, off_s, off_t = block_a_biclique_oracle(type_names)
    all_block_a = on_s | on_t | off_s | off_t
    K, max_tags, l2_w = 8, 2, 1.0
    candidates = D._candidate_tag_vectors(K, max_tags)

    best_con, best_free_ora = None, None
    for seed in range(5):
        rng = np.random.default_rng(1000 + seed)
        R0 = candidates[rng.integers(1, len(candidates), size=65)].copy()
        L0 = candidates[rng.integers(1, len(candidates), size=65)].copy()
        for s in on_s:
            R0[s] = 0.0
            R0[s, 0] = 1.0
        for t in on_t:
            L0[t] = 0.0
            L0[t, 0] = 1.0
        for s in off_s:
            R0[s] = 0.0
            R0[s, 1] = 1.0
        for t in off_t:
            L0[t] = 0.0
            L0[t, 1] = 1.0
        w0 = np.full(K, 2.0)

        Rc, Lc, wc, objc = _coord_descent(
            base_eta, tr_s, tr_t, tr_y, tr_wt_unit, R0.copy(), L0.copy(), w0.copy(),
            candidates, l2_w, pinned_s=on_s | off_s, pinned_t=on_t | off_t,
        )
        aucc = D.auc_mann_whitney(y_eval, D.predict_proba({"c": c, "a": a, "b": b, "R": Rc, "L": Lc, "w": wc}, eval_cells))
        if best_con is None or objc < best_con["train_obj"]:
            best_con = {"train_obj": objc, "auc_block_a": aucc, "w": [round(float(x), 4) for x in wc], "seed": seed}

        Rf, Lf, wf, objf = _coord_descent(
            base_eta, tr_s, tr_t, tr_y, tr_wt_unit, R0.copy(), L0.copy(), w0.copy(),
            candidates, l2_w, pinned_s=(), pinned_t=(),
        )
        aucf = D.auc_mann_whitney(y_eval, D.predict_proba({"c": c, "a": a, "b": b, "R": Rf, "L": Lf, "w": wf}, eval_cells))
        moved = sum(1 for s in (on_s | off_s) if not np.array_equal(Rf[s], R0[s])) + sum(
            1 for t in (on_t | off_t) if not np.array_equal(Lf[t], L0[t])
        )
        if best_free_ora is None or objf < best_free_ora["train_obj"]:
            best_free_ora = {
                "train_obj": objf,
                "auc_block_a": aucf,
                "n_oracle_types_moved_out_of_16": moved,
                "w": [round(float(x), 4) for x in wf],
                "seed": seed,
            }

    # Signal-share reweighting test (#69.2): Block_A still strictly excluded!
    inc_mask = np.array([(int(s) in all_block_a or int(t) in all_block_a) for s, t in zip(tr_s, tr_t)], dtype=bool)
    n_inc = int(inc_mask.sum())
    n_non = int((~inc_mask).sum())
    base_share = n_inc / len(tr_y)

    def fit_weighted(share_target):
        if share_target is None:
            tr_wt = np.ones_like(tr_y)
            mult = 1.0
        else:
            mult = (share_target / (1.0 - share_target)) * (n_non / n_inc)
            tr_wt = np.where(inc_mask, mult, 1.0)
            tr_wt = tr_wt * (len(tr_y) / np.sum(tr_wt))

        # Weighted N1
        x0 = np.zeros(1 + 2 * 65)
        x0[0] = float(np.log(np.clip(np.average(tr_y, weights=tr_wt), 1e-4, 1.0 - 1e-4) / (1.0 - np.clip(np.average(tr_y, weights=tr_wt), 1e-4, 1.0 - 1e-4))))

        def n1_obj(x):
            cc, aa, bb = x[0], x[1:66], x[66:]
            eta = cc + aa[tr_s] + bb[tr_t]
            p = D._sigmoid(eta)
            err = tr_wt * (p - tr_y)
            loss = float(-np.sum(tr_wt * (tr_y * (-np.logaddexp(0, -eta)) + (1 - tr_y) * (-np.logaddexp(0, eta))))) + 0.5 * float(np.sum(aa * aa) + np.sum(bb * bb))
            grad = np.empty_like(x)
            grad[0] = float(err.sum())
            grad[1:66] = np.bincount(tr_s, weights=err, minlength=65) + aa
            grad[66:] = np.bincount(tr_t, weights=err, minlength=65) + bb
            return loss, grad

        res_n1 = minimize(n1_obj, x0, jac=True, method="L-BFGS-B")
        cw, aw, bw = float(res_n1.x[0]), res_n1.x[1:66], res_n1.x[66:]
        base_w = cw + aw[tr_s] + bw[tr_t]
        auc_n1_w = D.auc_mann_whitney(y_eval, D.predict_n1_proba({"c": cw, "a": aw, "b": bw}, eval_cells))

        best_w = None
        for r_idx in range(5):
            rng = np.random.default_rng(r_idx)
            Rw = candidates[rng.integers(1, len(candidates), size=65)].copy()
            Lw = candidates[rng.integers(1, len(candidates), size=65)].copy()
            Rw, Lw, ww, objw = _coord_descent(base_w, tr_s, tr_t, tr_y, tr_wt, Rw, Lw, np.full(K, 2.0), candidates, l2_w)
            if best_w is None or objw < best_w[3]:
                best_w = (Rw, Lw, ww, objw)
        Rw, Lw, ww, objw = best_w
        auc_dpr_w = D.auc_mann_whitney(y_eval, D.predict_proba({"c": cw, "a": aw, "b": bw, "R": Rw, "L": Lw, "w": ww}, eval_cells))
        return {
            "target_incident_share": share_target if share_target is not None else round(base_share, 4),
            "incident_multiplier": round(mult, 4),
            "auc_n1": auc_n1_w,
            "auc_dpr_k8_mt2": auc_dpr_w,
            "delta_auc_vs_n1": auc_dpr_w - auc_n1_w,
        }

    return {
        "n_train_cells_total": len(tr_y),
        "n_incident_to_16_blockA_types_in_mask_train": n_inc,
        "incident_edges_to_16_blockA_types_in_mask_train": int(tr_y[inc_mask].sum()),
        "constrained_oracle_5starts": best_con,
        "free_from_oracle_5starts": best_free_ora,
        "reweighting_k8_mt2": [fit_weighted(None), fit_weighted(0.50), fit_weighted(0.80)],
    }


def main():
    t0 = time.perf_counter()
    type_names, Y = D.load_flyvis_bank_grid()
    perm = [H.IDX[n] for n in type_names]
    h_real = H.REAL.exists[np.ix_(perm, perm)].astype(np.float64)
    assert int(Y.sum()) == 604 and np.array_equal(Y.astype(bool), h_real.astype(bool))

    shuffles = []
    for s in range(99):
        b_sh, inv = H.shuffled_bank(H.REAL, s)
        assert inv["out_degrees_kept"] and inv["in_degrees_kept"]
        Y_sh = b_sh.exists[np.ix_(perm, perm)].astype(np.float64)
        shuffles.append((s, Y_sh))

    rng_perm = np.random.default_rng(20261204)
    results = {
        "bank_types": 65,
        "bank_edges_instantiated": int(Y.sum()),
        "structural_min_K_mt1": {"Block_A": 2, "Block_B": 5, "T2-1": 5, "T2-2": 6},
        "blocks": {},
        "graduation_by_K": {},
    }

    for block_name in ("Block_A", "Block_B"):
        masks = D.build_tier1_masks(type_names, block_name)
        assert masks["excluded_sealed_count"] == 128
        mask_train = masks["mask_train"]
        eval_cells = masks["eval_cells"]
        y_eval = np.array([Y[s, t] for s, t in eval_cells], dtype=np.float64)
        se_h0, n_pos, n_neg = hanley_mcneil_h0_se(y_eval)

        n1_params = D.fit_n1(Y, mask_train, l2=1.0, type_names=type_names)
        p_n1 = D.predict_n1_proba({"c": n1_params[0], "a": n1_params[1], "b": n1_params[2]}, eval_cells)
        auc_n1 = D.auc_mann_whitney(y_eval, p_n1)
        bce_n1 = mean_bce(y_eval, p_n1)

        bf_ladder = {}
        for rk in (2, 4, 8, 16):
            bf = D.fit_bf_baseline(Y, mask_train, rank=rk, l2_n1=1.0, l2_uv=2.0, n_restarts=5, seed=0, type_names=type_names)
            p_bf = D.predict_bf_proba(bf, eval_cells)
            auc_bf = D.auc_mann_whitney(y_eval, p_bf)
            bf_ladder[f"BF_{rk}"] = {
                "auc": auc_bf,
                "delta_auc_vs_n1": auc_bf - auc_n1,
                "mean_bce": mean_bce(y_eval, p_bf),
            }

        sh_n1_aucs, sh_y_evals = [], []
        for _, Y_sh in shuffles:
            y_sh = np.array([Y_sh[s, t] for s, t in eval_cells], dtype=np.float64)
            cs, as_, bs = D.fit_n1(Y_sh, mask_train, l2=1.0, type_names=type_names)
            sh_y_evals.append(y_sh)
            sh_n1_aucs.append(D.auc_mann_whitney(y_sh, D.predict_n1_proba({"c": cs, "a": as_, "b": bs}, eval_cells)))

        sweep = {}
        for K in (2, 4, 6, 8, 16, 32):
            for mt in (1, 2):
                if mt > K:
                    continue
                fit = D.fit_dpr_dip(
                    Y, mask_train, K=K, max_tags=mt, l2_n1=1.0, l2_w=1.0,
                    n_restarts=5, seed=0, type_names=type_names, nonnegative_w=True,
                )
                p = D.predict_proba(fit, eval_cells)
                auc = D.auc_mann_whitney(y_eval, p)
                entry = {
                    "auc": auc,
                    "delta_auc_vs_n1": auc - auc_n1,
                    "mean_bce": mean_bce(y_eval, p),
                    "train_obj": fit["train_obj"],
                    **discrete_diagnostics(Y, mask_train, eval_cells, n1_params, fit),
                }
                if mt == 2 and K in (4, 6, 8):
                    fit10 = D.fit_dpr_dip(
                        Y, mask_train, K=K, max_tags=mt, l2_n1=1.0, l2_w=1.0,
                        n_restarts=10, seed=100, type_names=type_names, nonnegative_w=True,
                    )
                    entry["auc_restarts10"] = D.auc_mann_whitney(y_eval, D.predict_proba(fit10, eval_cells))
                    entry["permuted_block_null_mean"] = float(
                        np.mean([D.auc_mann_whitney(rng_perm.permutation(y_eval), p) for _ in range(100)])
                    )
                    sh_margins = []
                    for idx_sh, (_, Y_sh) in enumerate(shuffles):
                        fsh = D.fit_dpr_dip(
                            Y_sh, mask_train, K=K, max_tags=mt, l2_n1=1.0, l2_w=1.0,
                            n_restarts=5, seed=0, type_names=type_names, nonnegative_w=True,
                        )
                        auc_sh = D.auc_mann_whitney(sh_y_evals[idx_sh], D.predict_proba(fsh, eval_cells))
                        sh_margins.append(auc_sh - sh_n1_aucs[idx_sh])
                    entry["shuffle_99"] = {
                        "p_S": (1 + sum(1 for m in sh_margins if m >= entry["delta_auc_vs_n1"] - 1e-9)) / 100.0,
                        "mean_margin": float(np.mean(sh_margins)),
                        "p95_margin": float(np.percentile(sh_margins, 95)),
                    }
                sweep[f"K{K}_mt{mt}"] = entry

        results["blocks"][block_name] = {
            "n_pos": n_pos,
            "n_neg": n_neg,
            "h0_se": se_h0,
            "excluded_sealed_count": masks["excluded_sealed_count"],
            "n1": {"auc": auc_n1, "mean_bce": bce_n1},
            "bf_ladder": bf_ladder,
            "sweep": sweep,
        }

    for K in (4, 6, 8):
        key = f"K{K}_mt2"
        a = results["blocks"]["Block_A"]["sweep"][key]
        b = results["blocks"]["Block_B"]["sweep"][key]
        results["graduation_by_K"][str(K)] = {
            "delta_auc_A": a["delta_auc_vs_n1"],
            "p_S_A": a["shuffle_99"]["p_S"],
            "delta_auc_B": b["delta_auc_vs_n1"],
            "TIER1_PASS": bool(a["delta_auc_vs_n1"] >= 0.08 and a["shuffle_99"]["p_S"] <= 0.05 and b["delta_auc_vs_n1"] >= 0.0),
        }

    results["mechanism_block_a_k8_mt2"] = run_mechanism_tests(type_names, Y)
    results["total_wall_s"] = round(time.perf_counter() - t0, 2)
    out = RULE_DIR / "tier1_results.json"
    out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out} in {results['total_wall_s']}s")


if __name__ == "__main__":
    main()
