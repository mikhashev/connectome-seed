"""APs, intervals on common draws, p_S and the reading rule (Step 2 plan, sections 5 and 7)."""
import numpy as np

import gpu
import metrics
from arms import N_REWIRINGS, ONE_WAY, TABLES

BAR = 0.07
P_SEED, P_NO_SEED = 0.05, 0.10
# every difference printed with an interval; the first three are read by the rule
DIFFERENCES = {"Q": ("G", "F"), "G-GEO": ("G", "GEO"), "G-MEAN": ("G", "MEAN"),
               "R_regrow": ("CODE", "F"), "G-LIN+NT": ("G", "LIN+NT"), "G-LIN": ("G", "LIN"),
               "G-POS+NT": ("G", "POS+NT"), "G-GEO-LIN": ("G", "GEO-LIN"), "GEO-F": ("GEO", "F"),
               "N1+G-F": ("N1+G", "F"), "RICH-N1": ("RICH", "N1 one-way"),
               "RICH+G-RICH": ("RICH+G", "RICH")}


def p_value(q, q_null):
    """(1 + rewirings that reach q) / (rewirings + 1)."""
    if len(q_null) != N_REWIRINGS:
        raise ValueError(f"p_S is defined on {N_REWIRINGS} rewirings, got {len(q_null)}")
    return (1 + int(np.sum(np.asarray(q_null) >= q))) / (N_REWIRINGS + 1)


def _draws(ranked, a, b, mult):
    """AP of one score under every bootstrap draw (NaN where no positive weight is left)."""
    size = max(1, gpu.BATCH_CELLS // len(a))
    return np.concatenate([
        ranked.ap(part[:, a] * part[:, b]).cpu().numpy()
        for part in gpu.torch.split(mult, size)])


def score_animal(grid, folds, mult):
    """`folds`: per dev fold {"scores", and for either mask "cells", "y", "keep"}.

    Returns {table: {"AP": {arm: ...}, "differences": {name: ...}}}. A draw that leaves some fold
    without a positive cell is dropped for every arm.
    """
    mult = gpu._to(mult, gpu.torch.int64)
    out = {}
    for t in TABLES:
        point, draws = {}, {}
        for arm in folds[0]["scores"]:
            per_fold = []                                  # folds x starts, and with draws
            sampled = np.zeros((len(folds[0]["scores"][arm]), len(mult)))
            for d in folds:
                side = d["one_way" if arm in ONE_WAY else "both"]
                k = side["keep"][t]
                rows, cols = np.divmod(side["cells"][k], grid.n)
                a, b = gpu._to(grid.type_lin[rows]), gpu._to(grid.type_lin[cols])
                y = gpu._to(side["y"][k])
                aps = []
                for i, score in enumerate(d["scores"][arm]):
                    ranked = gpu.Ranked(gpu._to(score[k], gpu.F64), y)
                    aps.append(float(ranked.ap()))
                    sampled[i] += _draws(ranked, a, b, mult) / len(folds)
                per_fold.append(aps)
            point[arm] = np.array(per_fold)
            draws[arm] = sampled.mean(axis=0)              # mean of the starts' own APs, per draw
        whole = np.all([np.isfinite(v) for v in draws.values()], axis=0)

        def interval(v):
            return list(metrics.interval(np.where(whole, v, np.nan))[:2])

        ap = {arm: {"mean": float(v.mean()), "starts": v.mean(0).tolist(),
                    "folds": v.mean(1).tolist(), "interval": interval(draws[arm])}
              for arm, v in point.items()}
        out[t] = {"AP": ap, "draws_dropped": int((~whole).sum()), "differences": {
            name: {"value": ap[x]["mean"] - ap[y]["mean"], "interval": interval(draws[x] - draws[y])}
            for name, (x, y) in DIFFERENCES.items() if x in ap and y in ap}}
        out[t]["q"] = float(np.median(ap["G"]["starts"]) - ap["F"]["mean"])
    return out


def reading_rule(animals):
    """`animals`: {name: {"p", "Q", "G-GEO", "G-MEAN"}}, the last three as (low, high).

    Returns (outcome, reasons, label or None). Rows are read from the top.
    """
    if len(animals) != 2:
        raise ValueError("the rule needs exactly the two animals")
    no_rule, below, short = [], [], []
    for name, v in animals.items():
        ends = [v["p"], *v["Q"], *v["G-GEO"], *v["G-MEAN"]]
        if not (np.isfinite(ends).all() and all(v[k][0] <= v[k][1] for k in ("Q", "G-GEO", "G-MEAN"))):
            raise ValueError(f"{name}: bad p_S or interval")
        if v["p"] > P_NO_SEED:
            no_rule.append(f"{name}: p_S {v['p']:.2f} > {P_NO_SEED}")
        if v["Q"][1] < BAR:
            no_rule.append(f"{name}: upper end of Q {v['Q'][1]:.4f} < {BAR}")
        if v["G-GEO"][1] <= 0:
            below.append(f"{name}: upper end of AP(G) - AP(GEO) {v['G-GEO'][1]:.4f} <= 0")
        if v["p"] > P_SEED:
            short.append(f"{name}: p_S {v['p']:.2f} > {P_SEED}")
        if v["Q"][0] < BAR:
            short.append(f"{name}: lower end of Q {v['Q'][0]:.4f} < {BAR}")
        if v["G-GEO"][0] <= 0:
            short.append(f"{name}: lower end of AP(G) - AP(GEO) {v['G-GEO'][0]:.4f} <= 0")
    if not short:
        inside = all(v["G-MEAN"][0] > 0 for v in animals.values())
        return "SEED", [], "with position inside lineages" if inside else "between lineages only"
    if no_rule:
        return "NO SEED, no rule", no_rule, None
    if below:
        return "NO SEED, below degrees", below, None
    return "UNCLEAR", short, None
