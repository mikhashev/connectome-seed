"""Both animals through sections 5 to 7: the record that is read and printed."""
import time

import numpy as np

import arms
import gpu
import linear as lin
import metrics
import reading
import seed as net
from grid import DEV_FOLDS


def _sides(animal, fold, full):
    out = {}
    for name, one_way in (("both", False), ("one_way", True))[:2 if full else 1]:
        s = lin.split(animal.table, animal.cell_fold, fold, one_way)
        cells = lin.flat(s.hidden)
        out[name] = {"cells": cells, "y": lin.edges(animal.table, s.hidden, animal.threshold),
                     "keep": arms.keep_masks(animal.grid, cells)}
        for table, keep in out[name]["keep"].items():
            if not out[name]["y"][keep].any():
                raise RuntimeError(f"{animal.name}, fold {fold} ({table}): no positive cell")
    return out


def prepare(animal, seed, full, rewirings):
    """Everything that can refuse the data, before any fit: (hidden cells per fold, S, moved)."""
    return ([_sides(animal, f, full) for f in DEV_FOLDS],
            *(arms.rewired_tables(animal, seed, rewirings) if rewirings else ([], [])))


def one_animal(animal, ready, recipe, *, seed, mult, full=True, starts=arms.N_STARTS,
               rewirings=arms.N_REWIRINGS, log=print):
    started = time.time()
    sides, tables, moved = ready
    folds, null = [], []
    for f in DEV_FOLDS:
        fit = arms.fit_fold(animal, f, recipe, seed, full, starts)
        folds.append(dict(sides[f], scores=fit["scores"], choices=fit["choices"],
                          seconds=fit["seconds"]))
        if tables:
            fits = arms.fit_rewired_fold(animal, tables, f, recipe, seed)
            null.append({"q": arms.score_rewired_fold(animal, tables, f, fits),
                         "choices": [{"decay": n.decay, "epoch": n.epoch} for n in fits[1]]})
        gpu.release()
        log(f"{animal.name}, fold {f}: {time.time() - started:.0f} s")
    out = {"tables": reading.score_animal(animal.grid, folds, mult),
           "choices": [d["choices"] for d in folds], "seconds_by_arm": [d["seconds"] for d in folds]}
    chosen = [c["epoch"] for d in folds for a in net.ARMS if a in d["choices"]
              for c in d["choices"][a]]
    out["fits_stopped_at_the_last_epoch"] = [int(np.sum(np.equal(chosen, recipe.max_epochs))),
                                             len(chosen)]
    if tables:
        out["moved_above_min"] = min(m["moved_above"] for m in moved)
        out["S_choices"] = [d["choices"] for d in null]
        for t in arms.TABLES:
            q_null = np.mean([d["q"][t] for d in null], axis=0)
            out["tables"][t]["Q(S)"] = q_null.tolist()
            if rewirings == arms.N_REWIRINGS:
                out["tables"][t]["p"] = reading.p_value(out["tables"][t]["q"], q_null)
    out["seconds"] = time.time() - started
    return out


def study(animals, recipe, *, seed=0, n_boot=1000, full=True, starts=arms.N_STARTS,
          rewirings=arms.N_REWIRINGS, save=None, log=print):
    """`animals`: two arms.Animal on one grid. `save(record)` is called after each animal and at
    the end."""
    grid = animals[0].grid
    mult = metrics.bootstrap_draws(len(grid.lineages), n_boot, np.random.default_rng([seed, 4]))
    record = {"grid": grid.counts(), "recipe": vars(recipe), "seed": seed, "n_boot": n_boot,
              "thresholds": {a.name: a.threshold for a in animals}, "animals": {}}
    ready = [prepare(a, seed, full, rewirings) for a in animals]
    for a, r in zip(animals, ready):
        record["animals"][a.name] = one_animal(a, r, recipe, seed=seed, mult=mult, full=full,
                                               starts=starts, rewirings=rewirings, log=log)
        if save:
            save(record)
    if rewirings == arms.N_REWIRINGS:
        record["reading"] = {}
        for t in arms.TABLES:
            found = {name: r["tables"][t] for name, r in record["animals"].items()}
            outcome, reasons, label = reading.reading_rule({
                name: {"p": v["p"], **{k: v["differences"][k]["interval"]
                                       for k in ("Q", "G-GEO", "G-MEAN")}}
                for name, v in found.items()})
            record["reading"][t] = {"outcome": outcome, "reasons": reasons, "label": label}
        log(f"outcome (without dimorphic types): {record['reading']['no_dimorphic']}")
    if save:
        save(record)
    if full:
        record["carry"] = {}
        for source, target in (animals, animals[::-1]):
            choices = [c for d in record["animals"][source.name]["choices"] for c in d["G"]]
            record["carry"][f"{source.name}_to_{target.name}"] = arms.carry(
                source, target, choices, recipe, seed, starts)
        if save:
            save(record)
    return record
