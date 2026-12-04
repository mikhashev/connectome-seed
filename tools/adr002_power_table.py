"""Reproducible a priori Monte Carlo power table for ADR-002 Step A (strictly value-free).

Generates the exact F(5, 4) critical thresholds and random-effects power comparison
between the unbalanced one-way ANOVA F(5, 4) estimand over all 10 runs (group sizes
n = [3, 1, 1, 3, 1, 1]) and the canonical-6 ratio estimator (6 canonical runs in numerator,
2 replicated seeds in pooled within-seed denominator).
"""
import numpy as np
from scipy.stats import f as f_dist


def compute_tables(M=200_000, seed=20261204):
    rng = np.random.default_rng(seed)
    crit_levels = [
        ("single checkpoint, alpha = 0.05", 0.05),
        ("single checkpoint, alpha = 0.01", 0.01),
        ("Bonferroni over 10 effective tests (alpha = 0.005)", 0.005),
        ("Bonferroni over 20 effective tests (alpha = 0.0025)", 0.0025),
        ("Bonferroni over all 72 checkpoints (alpha = 0.05 / 72)", 0.05 / 72.0),
    ]
    crit_rows = []
    for label, alpha in crit_levels:
        fc = float(f_dist.ppf(1.0 - alpha, 5, 4))
        crit_rows.append((label, fc, float(np.sqrt(fc))))

    fcrit_05 = float(f_dist.ppf(0.95, 5, 4))
    fcrit_005 = float(f_dist.ppf(0.995, 5, 4))
    ns = np.array([3.0, 1.0, 1.0, 3.0, 1.0, 1.0])
    rhos = [0.0, 0.9, 1.5, 2.0, 2.4, 3.0, 4.6, 5.5, 6.0]
    c6_cal_05 = None
    power_rows = []

    for rho in rhos:
        u = rng.normal(0.0, rho, size=(M, 6))
        g0 = u[:, 0:1] + rng.normal(0.0, 1.0, size=(M, 3))
        g1 = u[:, 1:2] + rng.normal(0.0, 1.0, size=(M, 1))
        g2 = u[:, 2:3] + rng.normal(0.0, 1.0, size=(M, 1))
        g3 = u[:, 3:4] + rng.normal(0.0, 1.0, size=(M, 3))
        g4 = u[:, 4:5] + rng.normal(0.0, 1.0, size=(M, 1))
        g5 = u[:, 5:6] + rng.normal(0.0, 1.0, size=(M, 1))
        all_y = np.concatenate([g0, g1, g2, g3, g4, g5], axis=1)
        ybar = all_y.mean(axis=1, keepdims=True)
        means = np.stack([g0.mean(1), g1[:, 0], g2[:, 0], g3.mean(1), g4[:, 0], g5[:, 0]], axis=1)
        ms_b = ((ns * (means - ybar) ** 2).sum(axis=1)) / 5.0
        ss_w = ((g0 - g0.mean(1, keepdims=True)) ** 2).sum(1) + (
            (g3 - g3.mean(1, keepdims=True)) ** 2
        ).sum(1)
        ms_w = ss_w / 4.0
        f_anova = ms_b / ms_w

        canon6 = np.stack([g0[:, 0], g1[:, 0], g2[:, 0], g3[:, 0], g4[:, 0], g5[:, 0]], axis=1)
        ratio2_c6 = canon6.var(axis=1, ddof=1) / ms_w
        if rho == 0.0:
            c6_cal_05 = float(np.quantile(ratio2_c6, 0.95))

        power_rows.append(
            {
                "rho": rho,
                "anova_05": float(100.0 * (f_anova > fcrit_05).mean()),
                "c6_fcrit": float(100.0 * (ratio2_c6 > fcrit_05).mean()),
                "c6_cal05": float(100.0 * (ratio2_c6 > c6_cal_05).mean()),
                "anova_005": float(100.0 * (f_anova > fcrit_005).mean()),
            }
        )
    return crit_rows, c6_cal_05, power_rows


def main():
    crit_rows, c6_cal_05, power_rows = compute_tables()
    print("Critical values F(5, 4):")
    for label, fc, sfc in crit_rows:
        print(f"  {label}: F_crit={fc:.3f}, sqrt={sfc:.3f}")
    print(f"Empirical canonical-6 95% null cutoff: {c6_cal_05:.3f} (sqrt={np.sqrt(c6_cal_05):.3f})")
    print("Power table (M=200000, seed=20261204):")
    for r in power_rows:
        print(
            f"  rho={r['rho']:3.1f}: ANOVA@0.05={r['anova_05']:5.1f}% | "
            f"c6@Fcrit={r['c6_fcrit']:5.1f}% | c6@cal05={r['c6_cal05']:5.1f}% | "
            f"ANOVA@0.005={r['anova_005']:5.1f}%"
        )


if __name__ == "__main__":
    main()
