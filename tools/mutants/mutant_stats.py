"""Exact tie-aware permutation inference for graduated structural mutant dose-response."""
import itertools
import math

import numpy as np
from scipy.stats import rankdata, spearmanr


def _twice_ranks(arr):
    """Return exact integer list of 2 * average_rank(arr) so tie arithmetic is exact."""
    r = rankdata(np.asarray(arr, dtype=float), method="average")
    return [int(round(2.0 * float(x))) for x in r]


def _multinomial_count(counts):
    total = sum(counts)
    denom = 1
    for c in counts:
        denom *= math.factorial(c)
    return math.factorial(total) // denom


def exact_tied_spearman_permutation_p(doses, values, *, max_exact=500_000, mc_samples=100_000, seed=20261204):
    """Compute exact tie-aware one-sided Spearman permutation p-value (greater).

    When `doses` has repeated levels (e.g. N=12 across 4 doses x 3 replicates -> 369,600
    distinct group partitions), untied critical values for rho_s are invalid. Because
    marginal rank sums and variances of both `doses` and `values` are invariant under
    permutations, rho_s(doses_perm, values) is strictly affine in dot(rank(doses_perm),
    rank(values)), which is evaluated in exact 4*rank integer arithmetic.
    """
    d_arr = np.asarray(doses, dtype=float)
    v_arr = np.asarray(values, dtype=float)
    if d_arr.ndim != 1 or v_arr.ndim != 1 or len(d_arr) != len(v_arr):
        raise ValueError("doses and values must be 1D arrays of equal length")
    n = len(d_arr)
    if n < 2:
        raise ValueError("need at least 2 observations")
    if np.all(v_arr == v_arr[0]) or np.all(d_arr == d_arr[0]):
        return {"rho": 0.0, "p_one_sided": 1.0, "exact": True, "n_permutations": 1, "n_ge": 1}

    rho_obs = float(spearmanr(d_arr, v_arr).statistic)
    rx_2x = _twice_ranks(d_arr)
    ry_2x = _twice_ranks(v_arr)
    obs_dot = sum(x * y for x, y in zip(rx_2x, ry_2x))

    # Build group counts cleanly per unique dose value
    unique_doses = sorted(set(float(d) for d in d_arr))
    counts = [int(np.sum(d_arr == d)) for d in unique_doses]
    level_weights = []
    for d in unique_doses:
        idx = int(np.where(d_arr == d)[0][0])
        level_weights.append(rx_2x[idx])

    n_total = _multinomial_count(counts)
    if n_total <= max_exact:
        n_ge = 0
        # Precompute subset sums if k == 4 for fast exact enumeration (~0.09 s for 369,600)
        if len(counts) == 4:
            c0, c1, c2, _c3 = counts
            w0, w1, w2, w3 = level_weights
            dw0, dw1, dw2 = w0 - w3, w1 - w3, w2 - w3
            total_ry = sum(ry_2x)
            base = w3 * total_ry
            sub0 = [
                (sum(1 << i for i in comb), dw0 * sum(ry_2x[i] for i in comb))
                for comb in itertools.combinations(range(n), c0)
            ]
            # Precompute pair weights by subset of size c1 and c2 using bitmasks
            sub1 = [
                (sum(1 << i for i in comb), dw1 * sum(ry_2x[i] for i in comb))
                for comb in itertools.combinations(range(n), c1)
            ]
            sub2 = [
                (sum(1 << i for i in comb), dw2 * sum(ry_2x[i] for i in comb))
                for comb in itertools.combinations(range(n), c2)
            ]
            target = obs_dot - base
            for m0, s0 in sub0:
                rem0 = target - s0
                for m1, s1 in sub1:
                    if m0 & m1:
                        continue
                    m01 = m0 | m1
                    need2 = rem0 - s1
                    for m2, s2 in sub2:
                        if not (m01 & m2) and s2 >= need2:
                            n_ge += 1
        else:
            rem_all = set(range(n))

            def count_ge(level, rem, acc):
                nonlocal n_ge
                if level == len(counts) - 1:
                    w = level_weights[level]
                    if acc + w * sum(ry_2x[i] for i in rem) >= obs_dot:
                        n_ge += 1
                    return
                w = level_weights[level]
                for comb in itertools.combinations(sorted(rem), counts[level]):
                    s = sum(ry_2x[i] for i in comb)
                    count_ge(level + 1, rem.difference(comb), acc + w * s)

            count_ge(0, rem_all, 0)

        return {
            "rho": rho_obs,
            "p_one_sided": float(n_ge) / float(n_total),
            "exact": True,
            "n_permutations": int(n_total),
            "n_ge": int(n_ge),
        }

    rng = np.random.default_rng(seed)
    rx_np = np.asarray(rx_2x, dtype=np.int64)
    ry_np = np.asarray(ry_2x, dtype=np.int64)
    n_ge = 0
    chunk = 10_000
    done = 0
    while done < mc_samples:
        m = min(chunk, mc_samples - done)
        perms = np.argsort(rng.random((m, n)), axis=1)
        dots = (rx_np[perms] * ry_np).sum(axis=1)
        n_ge += int(np.sum(dots >= obs_dot))
        done += m
    return {
        "rho": rho_obs,
        "p_one_sided": (float(n_ge) + 1.0) / (float(mc_samples) + 1.0),
        "exact": False,
        "n_permutations": int(mc_samples),
        "n_ge": int(n_ge),
    }


def mutant_wave_spearman_summary(family_doses, family_values, *, p_thresh=0.03):
    """Evaluate pooled and per-family tie-aware Spearman tests across the 6 families."""
    per_family = {}
    n_pass = 0
    pooled_norm_doses = []
    pooled_vals = []
    for fam, doses in family_doses.items():
        vals = family_values[fam]
        res = exact_tied_spearman_permutation_p(doses, vals)
        d_arr = np.asarray(doses, dtype=float)
        v_arr = np.asarray(vals, dtype=float)
        mean_wt = float(np.mean(v_arr[d_arr == np.min(d_arr)]))
        mean_d3 = float(np.mean(v_arr[d_arr == np.max(d_arr)]))
        passed = bool((mean_d3 > mean_wt) and (res["p_one_sided"] <= p_thresh))
        if passed:
            n_pass += 1
        per_family[fam] = {**res, "mean_wt": mean_wt, "mean_d3": mean_d3, "passed": passed}
        max_d = float(np.max(d_arr))
        pooled_norm_doses.extend([float(d) / max_d if max_d > 0 else 0.0 for d in d_arr])
        pooled_vals.extend([float(v) for v in v_arr])
    pooled = exact_tied_spearman_permutation_p(pooled_norm_doses, pooled_vals)
    return {"per_family": per_family, "n_families_passed": n_pass, "pooled": pooled}
