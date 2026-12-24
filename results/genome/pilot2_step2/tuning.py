"""Choice of the training recipe on synthetic worlds only (Step 2 plan, section 11).

The rule was fixed before the first comparison: the highest mean of Q / Q* over all worlds and both
animals. Worlds have seeds from 100 on; the controls never see them, and they never see these.
"""
import time

import numpy as np

import arms
import linear as lin
import metrics
import seed as net
import worlds
from grid import DEV_FOLDS

WORLDS = [(kind, seed) for kind in worlds.PLANTED for seed in (100, 101)]
# spelled out in full: seed.Recipe now holds the winner, not the starting recipe
FIRST = {"lr": 3e-3, "edges_per_step": 512, "absent_per_step": 1536, "absent_weight": 1.0,
         "cells_per_step": 100_000, "max_epochs": 40, "patience": 10**6, "code_sd": 0.3}
LONG = {**FIRST, "max_epochs": 150, "patience": 25}
VARIANTS = {
    "first": FIRST,
    "long": LONG,
    "slow": {**LONG, "lr": 1e-3},
    "fast": {**LONG, "lr": 1e-2},
    "big step": {**LONG, "edges_per_step": 2048, "absent_per_step": 6144},
    "more absent": {**LONG, "absent_per_step": 4096},
    "small codes": {**LONG, "code_sd": 0.1},
    "large codes": {**LONG, "code_sd": 1.0},
    # second round, named after the first was read: the settings that helped, together
    "both": {**LONG, "absent_per_step": 4096, "code_sd": 0.1},
    "both fast": {**LONG, "absent_per_step": 4096, "code_sd": 0.1, "lr": 1e-2},
    "both fast big": {**LONG, "edges_per_step": 2048, "absent_per_step": 16384, "code_sd": 0.1,
                      "lr": 1e-2},
}


def gain(animal, recipe, seed):
    """Q of G with five starts, without dimorphic types; epochs chosen; seconds."""
    began, q, epochs, inner = time.time(), [], [], []
    for fold in DEV_FOLDS:
        s = lin.split(animal.table, animal.cell_fold, fold)
        cells = lin.flat(s.hidden)
        keep = arms.keep_masks(animal.grid, cells)["no_dimorphic"]
        y = lin.edges(animal.table, s.hidden, animal.threshold)[keep]
        inp, fits = arms.fit_nets(animal, s, "G", [
            (seed, 0, animal.key, fold, 0, i) for i in range(arms.N_STARTS)], recipe)
        floor = lin.fit_f(animal.table, animal.threshold, s).logit(cells, animal.grid.n)
        base = metrics.average_precision(floor[keep], y)
        q.append([metrics.average_precision(g[keep], y) - base
                  for g in net.predict(inp, fits, cells)])
        epochs += [f.epoch for f in fits]
        inner += [f.inner_ap for f in fits]
    return {"Q": float(np.mean(q)), "epochs": [int(min(epochs)), float(np.median(epochs)), int(max(epochs))],
            "at_last_epoch": int(np.sum(np.equal(epochs, recipe.max_epochs))),
            "inner_ap": float(np.mean(inner)), "seconds": time.time() - began}


def compare(grid, centroids, names, chosen=None, divisor=4, log=print):
    recipes = {name: net.Recipe(**VARIANTS[name]) for name in names}
    out = {name: {"recipe": vars(r), "worlds": {}} for name, r in recipes.items()}
    for kind, seed in chosen or WORLDS:
        animals, _, true = worlds.make_world(kind, grid, centroids, seed, divisor)
        for name, recipe in recipes.items():
            found = {}
            for a in animals:
                r = gain(a, recipe, seed)
                found[a.name] = dict(r, share=r["Q"] / true[a.name]["Q*"], target=true[a.name]["Q*"])
            out[name]["worlds"][f"{kind}_{seed}"] = found
            log(kind, seed, name, {a: (round(v["share"], 3), v["epochs"], round(v["seconds"]))
                                   for a, v in found.items()}, flush=True)
    for v in out.values():
        shares = [a["share"] for w in v["worlds"].values() for a in w.values()]
        v["mean_share"], v["lowest_share"] = float(np.mean(shares)), float(min(shares))
    return {"variants": out}
