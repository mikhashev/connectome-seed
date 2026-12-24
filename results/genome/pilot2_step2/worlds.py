"""Synthetic wiring on the real labels (Step 2 plan, section 8) and the pass rules of its controls.

A quarter of the types of every hemilineage, with their real transmitter and soma positions, and
both densities of Step 1. Both animals of a world share one rule; positions and noise are their
own. Unscored types are left out.
"""
from dataclasses import replace

import numpy as np

import arms
import gpu
import linear as lin
import load
import metrics
import seed as net
import soma
import synth
from grid import DEV_FOLDS, SEALED_FOLDS

THRESHOLD = 5                          # synth._weights puts the strong edges at 5 and above
KINDS = ("clear", "middle", "near", "lineages", "degrees", "distance")
PLANTED = {"clear": 0.35, "middle": 0.20, "near": 0.10}                      # target Q*
SD_DEGREE, SD_PAIR, SLOPE = 1.0, 1.0, 2.0        # degrees and distance worlds, in log-odds


def subset(grid, centroids, divisor, rng):
    """(grid, {animal: centroids}) with 1/divisor of the types of each hemilineage, at least one."""
    pick = np.sort(np.concatenate([
        rng.choice(members, max(1, round(len(members) / divisor)), replace=False)
        for members in (np.flatnonzero(grid.type_lin == k) for k in range(len(grid.lineages)))]))
    small = replace(grid, types=[grid.types[i] for i in pick], type_lin=grid.type_lin[pick],
                    dimorphic=grid.dimorphic[pick], is_cb=grid.is_cb[pick], nt=grid.nt[pick],
                    soma={})
    return small, {a: c[pick] for a, c in centroids.items()}


def _standard(score):
    return (score - score.mean()) / score.std()


def _network_rule(grid, arm, position_gain, rng):
    """A random network of the form of section 4 as a function of an animal's positions."""
    recipe = net.Recipe(code_sd=1.0)
    weights = None

    def rule(positions):
        nonlocal weights
        inp = net.inputs(grid, arm, positions)
        if weights is None:
            weights = net._start(inp, recipe, rng)
            if net.ARMS[arm][2]:       # rows of w1 that read position and distance
                a = 2 * net.CODE_SIZE
                half = grid.n_nt + 3
                place = [a + half - 3 + k for k in range(3)] + [a + 2 * half - 3 + k for k in range(3)]
                weights["w1"][place + [a + 2 * half]] *= position_gain
        fit = net.Fit(weights, 0.0, 0, 0.0)
        return net.predict(inp, [fit], np.arange(grid.n ** 2))[0].reshape(grid.n, grid.n).astype(float)

    return rule


def make_world(kind, grid, centroids, noise, seed, divisor=4, position_gain=3.0):
    """Returns ([Animal, Animal], {animal: true score}, {animal: true score at lineage means}).

    The last is None unless the world is planted. `noise`: scale of the logistic noise added to
    the true score, which has unit spread.
    """
    rng = np.random.default_rng([seed, KINDS.index(kind)])
    small, places = subset(grid, centroids, divisor, rng)
    n = small.n
    if kind in PLANTED:
        rule = _network_rule(small, "G", position_gain, rng)
    elif kind == "lineages":
        rule = _network_rule(small, "LIN", 1.0, rng)
    else:
        degree = np.add.outer(*(SD_DEGREE * rng.standard_normal((2, n))))
        pair = SD_PAIR * rng.standard_normal((small.n_nt, small.n_nt))[small.nt[:, None], small.nt]

        def rule(positions):
            if kind == "degrees":
                return degree
            rows, cols = np.divmod(np.arange(n * n), n)
            apart = soma.distance(positions["type"].nm, rows, cols).reshape(n, n)
            return degree + pair - SLOPE * apart

    sealed = np.isin(small.cell_fold, SEALED_FOLDS)
    animals, truth, blurred = [], {}, {}
    for name in ("flywire", "male"):
        animal = arms.Animal(name, small, places[name], None, THRESHOLD)
        raw = rule(animal.positions)
        truth[name] = _standard(raw)
        if kind in PLANTED:
            mean = animal.positions["lineage"]
            blurred[name] = rule({"type": mean, "lineage": mean})
        noisy = truth[name] + noise * rng.logistic(size=(n, n))
        weights = synth._weights(noisy, synth.DENSITY[name], rng)
        animals.append(animal.with_table(load.Sealed(weights, sealed)))
    return animals, truth, blurred or None


def true_gain(animals, truth, blurred=None):
    """Q* per animal: AP of the true rule minus AP(F), mean over dev folds, no dimorphic types;
    with `blurred`, also what the true rule gains over itself at lineage-mean positions."""
    out = {}
    for a in animals:
        rows = []
        for fold in DEV_FOLDS:
            s = lin.split(a.table, a.cell_fold, fold)
            cells = lin.flat(s.hidden)
            keep = arms.keep_masks(a.grid, cells)["no_dimorphic"]
            y = lin.edges(a.table, s.hidden, a.threshold)[keep]
            scores = [truth[a.name].ravel()[cells], lin.fit_f(a.table, a.threshold, s).logit(cells, a.grid.n)]
            if blurred:
                scores.append(blurred[a.name].ravel()[cells])
            rows.append([metrics.average_precision(x[keep], y) for x in scores])
        ap = np.mean(rows, axis=0)
        out[a.name] = {"AP_true": float(ap[0]), "Q*": float(ap[0] - ap[1])}
        if blurred:
            out[a.name]["position_gain"] = float(ap[0] - ap[2])
    return out


def check_world(kind, records):
    """Pass rule of section 8 for the five worlds of one kind. Returns (passed, counts)."""
    if len(records) != 5:
        raise ValueError("each control is defined on five worlds")
    read = [r["reading"]["no_dimorphic"] for r in records]
    inside = sum(r["label"] == "with position inside lineages" for r in read)
    seeds = sum(r["outcome"] == "SEED" for r in read)
    counts = {"outcomes": [r["outcome"] for r in read], "SEED": seeds, "with position": inside}

    def tables(record):
        return [v["tables"]["no_dimorphic"] for v in record["animals"].values()]

    if kind in PLANTED:
        counts["Q/Q*"] = [{name: v["tables"]["no_dimorphic"]["differences"]["Q"]["value"]
                           / r["true"][name]["Q*"] for name, v in r["animals"].items()}
                          for r in records]
    if kind == "clear":
        counts["true rule reads position"] = sum(
            all(v["position_gain"] >= 0.05 for v in r["true"].values()) for r in records)
        passed = seeds == 5 and inside == 5 and counts["true rule reads position"] == 5
    elif kind == "middle":
        passed = seeds == 5
    elif kind == "near":
        passed = "NO SEED, no rule" not in counts["outcomes"]
    elif kind == "lineages":
        passed = inside == 0
    elif kind == "degrees":
        passed = all(o.startswith("NO SEED") for o in counts["outcomes"])
    else:
        counts["GEO above F"] = sum(all(t["AP"]["GEO"]["mean"] > t["AP"]["F"]["mean"]
                                        for t in tables(r)) for r in records)
        counts["G not above GEO"] = sum(all(t["differences"]["G-GEO"]["value"] <= 0
                                            for t in tables(r)) for r in records)
        counts["G surely above GEO"] = sum(any(t["differences"]["G-GEO"]["interval"][0] > 0
                                               for t in tables(r)) for r in records)
        passed = (seeds == 0 and counts["GEO above F"] == 5 and counts["G not above GEO"] >= 4
                  and counts["G surely above GEO"] == 0)
    return passed, counts
