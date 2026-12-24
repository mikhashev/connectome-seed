"""The arms of plan section 6, fold by fold, and the record read by section 8.

Clarifications of the plan made here are marked "Clarification".
"""
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

import load
import metrics
import model
from grid import DEV_FOLDS, SEALED_FOLDS
import rewire as rewire_host

FLYWIRE_THRESHOLD = 5
TABLES = ("no_dimorphic", "all")       # the first is read for the verdict
DISTANCE_UNIT = 1e5                    # nm; only conditions the RICH slope
COMPANION_LAMBDA = 1.0                 # Clarification: no inner fold for the lineage companion


DEVICE = "cpu"


def use_device(name):
    """"cpu" or "cuda". The device holds for this process; on CUDA the pipeline runs inline."""
    global DEVICE
    if name not in ("cpu", "cuda"):
        raise ValueError(name)
    if name == "cuda":
        import torch
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA was asked for and is not available")
    DEVICE = name


def _heavy(name):
    """The CPU function of model.py, or its counterpart in gpu.py."""
    if DEVICE == "cuda":
        import gpu
        return getattr(gpu, name)
    return getattr(model, name)


def rewire(*args, **kwargs):
    if DEVICE == "cuda":
        import gpu
        return gpu.rewire(*args, **kwargs)
    return rewire_host.rewire(*args, **kwargs)


class Runner:
    """map() over independent tasks, inline for one worker, else in processes (order kept)."""

    def __init__(self, workers=1):
        self.workers = workers

    def map(self, func, tasks):
        if self.workers <= 1:
            return [func(t) for t in tasks]
        with ProcessPoolExecutor(max_workers=min(self.workers, len(tasks))) as pool:
            return list(pool.map(func, tasks))


def _upper(n):
    return np.triu(np.ones((n, n), dtype=bool), 1)


def _rows_cols(mask):
    return np.divmod(np.flatnonzero(mask), mask.shape[1])


def hidden_mask(cell_fold, fold, upper=False):
    """The held-out cells; `upper` hides only a -> b with a < b (the reciprocal-edge mask)."""
    out = cell_fold == fold
    return out & _upper(len(cell_fold)) if upper else out


def fit_floor(target, threshold, cell_fold, fold, upper=False):
    """N1 with lambda chosen on the next dev fold (by AP, ties to the larger), then refitted."""
    train = ~target.sealed & ~hidden_mask(cell_fold, fold, upper)
    inner = hidden_mask(cell_fold, (fold + 1) % len(DEV_FOLDS), upper)
    fit_on = train & ~inner
    y_fit = target.dense(fit_on) >= threshold
    y_inner = target.cells(inner) >= threshold
    rows, cols = _rows_cols(inner)
    best, inner_ap = None, {}
    for lam in model.LAMBDAS:
        params = _heavy("fit_n1")(y_fit, fit_on, lam)
        inner_ap[lam] = metrics.average_precision(model.n1_logit(params, rows, cols), y_inner)
        if best is None or inner_ap[lam] >= inner_ap[best]:
            best = lam
    y_train = target.dense(train) >= threshold
    params = {lam: _heavy("fit_n1")(y_train, train, lam) for lam in model.LAMBDAS}
    return {"lambda": best, "params": params[best], "params_all": params, "inner_ap": inner_ap}


def fit_fold(target, threshold, source, cell_fold, fold):
    """F and C of one fold: {"floor": ..., "beta": fusion weights}."""
    floor = fit_floor(target, threshold, cell_fold, fold)
    train = ~target.sealed & ~hidden_mask(cell_fold, fold) & (cell_fold >= 0)
    z = model.n1_logit(floor["params"], *_rows_cols(train))
    x = model.fusion_columns(z, source.cells(train))
    beta = _heavy("fit_logistic")(x, target.cells(train) >= threshold)
    return {"floor": floor, "beta": beta}


def _distance(rows, cols, centroids):
    delta = centroids[rows] - centroids[cols]
    return np.sqrt((delta ** 2).sum(axis=1)) / DISTANCE_UNIT


def _rich_columns(z, rows, cols, centroids, reciprocal, missing):
    distance = _distance(rows, cols, centroids)
    distance[~np.isfinite(distance)] = missing
    return np.column_stack([np.ones_like(z), z, distance, reciprocal[rows, cols].astype(float)])


def fit_rich(target, threshold, cell_fold, fold, centroids, nt, n_nt):
    """N1 under the reciprocal-edge mask, and RICH on top of its logit.

    Clarification: RICH = logistic on [1, N1 logit, soma distance (target animal), reciprocal edge]
    plus one term per source-by-target neurotransmitter pair, ridge = the chosen N1 lambda on
    those terms only. The reciprocal edge reads as 0 on the diagonal. Cells whose reciprocal is
    hidden are left out of this fit: their 0 would mean "not seen". A missing soma distance is the
    mean over the training cells.
    """
    floor = fit_floor(target, threshold, cell_fold, fold, upper=True)
    visible = ~target.sealed & ~hidden_mask(cell_fold, fold, upper=True)
    reciprocal = (target.dense(visible) >= threshold).T.copy()
    np.fill_diagonal(reciprocal, False)

    train = visible & (cell_fold >= 0) & ~hidden_mask(cell_fold, fold, upper=True).T
    known = _distance(*_rows_cols(train), centroids)
    known = known[np.isfinite(known)]
    missing = float(known.mean()) if len(known) else 0.0

    def design(mask):
        rows, cols = _rows_cols(mask)
        z = model.n1_logit(floor["params"], rows, cols)
        x = _rich_columns(z, rows, cols, centroids, reciprocal, missing)
        return z, x, nt[rows] * n_nt + nt[cols]

    _, x, cat = design(train)
    beta = _heavy("fit_logistic")(x, target.cells(train) >= threshold, cat=cat, n_cat=n_nt * n_nt,
                              ridge=floor["lambda"])
    return {"floor": floor, "beta": beta, "design": design}


def _main_task(task):
    target, threshold, source, cell_fold, fold = task
    fit = fit_fold(target, threshold, source, cell_fold, fold)
    floor = fit["floor"]
    train = ~target.sealed & ~hidden_mask(cell_fold, fold) & (cell_fold >= 0)
    hidden = hidden_mask(cell_fold, fold)
    rows, cols = _rows_cols(hidden)
    z = model.n1_logit(floor["params"], rows, cols)
    weight = source.cells(hidden)
    y = target.cells(hidden) >= threshold
    return {
        "lambda": floor["lambda"],
        "inner_ap": floor["inner_ap"],
        "beta": fit["beta"].tolist(),
        "ap_f_by_lambda": {lam: metrics.average_precision(model.n1_logit(p, rows, cols), y)
                           for lam, p in floor["params_all"].items()},
        "z_train": model.n1_logit(floor["params"], *_rows_cols(train)),
        "y_train": target.cells(train) >= threshold,
        "rows": rows, "cols": cols, "y": y, "F": z,
        "C": model.logistic_logit(fit["beta"], model.fusion_columns(z, weight)),
        "T": np.log1p(weight),
    }


def _rich_task(task):
    target, threshold, cell_fold, fold, centroids, nt, n_nt, keep_types = task
    fit = fit_rich(target, threshold, cell_fold, fold, centroids, nt, n_nt)
    hidden = hidden_mask(cell_fold, fold, upper=True)
    rows, cols = _rows_cols(hidden)
    z, x, cat = fit["design"](hidden)
    y = target.cells(hidden) >= threshold
    score = model.logistic_logit(fit["beta"], x, cat)
    out = {"lambda": fit["floor"]["lambda"]}
    for table, keep in _table_masks(keep_types, rows, cols).items():
        out[table] = {"RICH": metrics.average_precision(score[keep], y[keep]),
                      "N1_same_mask": metrics.average_precision(z[keep], y[keep])}
    return out


def _table_masks(keep_types, rows, cols):
    return {"no_dimorphic": keep_types[rows] & keep_types[cols],
            "all": np.ones(len(rows), dtype=bool)}


def _save(folder, **arrays):
    for name, value in arrays.items():
        np.save(Path(folder) / f"{name}.npy", value)


def _load(folder, name):
    return np.load(Path(folder) / f"{name}.npy")


def _rewire_task(task):
    """One rewiring: the same F, the fusion refitted on the rewired source."""
    folder, threshold, seed, block = task
    cell_fold = _load(folder, "cell_fold")
    sealed = _load(folder, "sealed")
    weights = _load(folder, "source")
    allowed = cell_fold >= 0
    allowed &= ~sealed
    type_lin = _load(folder, "type_lin") if block else None
    rewired, moved = rewire_host.rewire(weights, allowed, threshold, np.random.default_rng(seed),
                            type_lin=type_lin)
    source = load.Sealed(rewired, sealed)
    r = {table: [] for table in TABLES}
    for f in DEV_FOLDS:
        train = ~sealed & ~hidden_mask(cell_fold, f) & (cell_fold >= 0)
        hidden = hidden_mask(cell_fold, f)
        x = model.fusion_columns(_load(folder, f"z_train{f}"), source.cells(train))
        beta = _heavy("fit_logistic")(x, _load(folder, f"y_train{f}"))
        z = _load(folder, f"F{f}")
        score = model.logistic_logit(beta, model.fusion_columns(z, source.cells(hidden)))
        y = _load(folder, f"y{f}")
        for table in TABLES:
            keep = _load(folder, f"keep_{table}{f}")
            r[table].append(metrics.average_precision(score[keep], y[keep])
                            - metrics.average_precision(z[keep], y[keep]))
    return {"R": {t: float(np.mean(v)) for t, v in r.items()}, **moved}


def _bootstrap_task(task):
    folder, table, multiplicities = task
    folds = []
    for f in DEV_FOLDS:
        keep = _load(folder, f"keep_{table}{f}")
        folds.append(tuple(_load(folder, f"{name}{f}")[keep]
                           for name in ("y", "F", "C", "la", "lb")))
    return metrics.bootstrap_r(folds, multiplicities)


def mask_check(target, threshold, source, cell_fold, keep_types, log):
    """Before any score: share of hidden cells with a source weight, and positives per fold."""
    shares = []
    for f in DEV_FOLDS:
        hidden = hidden_mask(cell_fold, f)
        weight = source.cells(hidden)
        rows, cols = _rows_cols(hidden)
        y = target.cells(hidden) >= threshold
        shares.append(float(np.mean(weight != 0)) if len(weight) else 0.0)
        log(f"fold {f}: {len(y)} hidden cells, share with a source weight {shares[-1]:.5f}")
        if not shares[-1] > 0:
            raise RuntimeError(f"fold {f}: no hidden cell has a source weight; the mask is wrong")
        for table, keep in _table_masks(keep_types, rows, cols).items():
            if not y[keep].any():
                raise RuntimeError(f"fold {f} ({table}): no positive cell")
    return shares


def _summarise(folds, table):
    ap = {name: [] for name in ("F", "C", "T")}
    auc = {name: [] for name in ("F", "C")}
    top = {name: [] for name in ("F", "C", "T")}
    for d in folds:
        keep = d["keep"][table]
        for name in ap:
            ranked = metrics.Ranked(d[name][keep], d["y"][keep])
            ap[name].append(ranked.ap())
            top[name].append(ranked.top_tie_share)
            if name in auc:
                auc[name].append(ranked.auc())
    r_folds = np.subtract(ap["C"], ap["F"])
    return {
        "AP": {k: float(np.mean(v)) for k, v in ap.items()},
        "AUC": {k: float(np.mean(v)) for k, v in auc.items()},
        "R": float(r_folds.mean()),
        "R_AUC": float(np.mean(np.subtract(auc["C"], auc["F"]))),
        "R_by_fold": r_folds.tolist(),
        "R_fold_spread": [float(r_folds.min()), float(r_folds.max()), float(r_folds.std(ddof=1))],
        "top_tie_share": {k: float(np.mean(v)) for k, v in top.items()},
        "top_tie_share_max": {k: float(max(v)) for k, v in top.items()},
        # how far the tie rule (metrics.SCORE_DECIMALS) carries R
        "R_at_decimals": {k: float(np.mean([
            metrics.average_precision(d["C"][d["keep"][table]], d["y"][d["keep"][table]], None, k)
            - metrics.average_precision(d["F"][d["keep"][table]], d["y"][d["keep"][table]], None, k)
            for d in folds])) for k in (4, 8)},
        "positive_density": float(sum(d["y"][d["keep"][table]].sum() for d in folds)
                                  / sum(d["keep"][table].sum() for d in folds)),
    }


def _strata(folds, is_cb):
    out = {}
    for name, flag in (("both_CB", is_cb), ("both_not_CB", ~is_cb)):
        f_aps, c_aps = [], []
        for d in folds:
            keep = d["keep"]["no_dimorphic"] & flag[d["rows"]] & flag[d["cols"]]
            if d["y"][keep].any():
                f_aps.append(metrics.average_precision(d["F"][keep], d["y"][keep]))
                c_aps.append(metrics.average_precision(d["C"][keep], d["y"][keep]))
        if len(f_aps) == len(folds):
            f, c = float(np.mean(f_aps)), float(np.mean(c_aps))
            out[name] = {"F": f, "C": c, "R": c - f}
        else:
            out[name] = None
    return out


def run_direction(grid, target, threshold_t, source, threshold_s, shares, runner, *,
                  n_rewire, n_boot, seed, log, verdict_only=False):
    """F, C, T, S, S_block and the bootstrap interval of one direction."""
    cell_fold = grid.cell_fold
    keep_types = ~grid.dimorphic

    folds = runner.map(_main_task,
                       [(target, threshold_t, source, cell_fold, f) for f in DEV_FOLDS])
    for f, d in enumerate(folds):
        d["keep"] = _table_masks(keep_types, d["rows"], d["cols"])
        log(f"fold {f}: lambda {d['lambda']}, AP of F at each lambda {d['ap_f_by_lambda']}")
    result = {"nonzero_source_share": shares,
              "lambda": [d["lambda"] for d in folds],
              "fusion_weights": [d["beta"] for d in folds],
              "AP_F_by_lambda": {lam: float(np.mean([d["ap_f_by_lambda"][lam] for d in folds]))
                                 for lam in model.LAMBDAS},
              "tables": {t: _summarise(folds, t) for t in TABLES},
              "label_strata": _strata(folds, grid.is_cb)}

    with tempfile.TemporaryDirectory() as folder:
        # the CPU workers read the folder; the GPU path works from memory
        if DEVICE == "cpu":
            _save(folder, cell_fold=cell_fold, sealed=target.sealed, type_lin=grid.type_lin,
                  source=source.dense((cell_fold >= 0) & ~source.sealed))
        for f, d in enumerate(folds if DEVICE == "cpu" else []):
            la, lb = grid.type_lin[d["rows"]], grid.type_lin[d["cols"]]
            arrays = {name: d[name] for name in ("z_train", "y_train", "y", "F", "C")}
            arrays.update(la=la, lb=lb, keep_all=d["keep"]["all"],
                          keep_no_dimorphic=d["keep"]["no_dimorphic"])
            _save(folder, **{f"{k}{f}": v for k, v in arrays.items()})
            del d["z_train"], d["y_train"]

        for arm, block in (("S", False), ("S_block", True))[:1 if verdict_only else 2]:
            seeds = [[seed, int(block), k] for k in range(n_rewire)]
            if DEVICE == "cuda":
                import gpu
                runs = gpu.null_arm(folds, TABLES, source.dense((cell_fold >= 0) & ~source.sealed),
                                    cell_fold, target.sealed, threshold_s, seeds,
                                    grid.type_lin if block else None)
            else:
                runs = runner.map(_rewire_task,
                                  [(folder, threshold_s, s, block) for s in seeds])
            moved = [r["moved_above"] for r in runs]
            # below the threshold there is no gate: an unmoved weak edge keeps true signal in S,
            # which raises R(S) and p_S, so it can only make ROOM harder to reach
            below = [r["moved_below"] for r in runs if r["moved_below"] is not None]
            log(f"{arm}: share of edges moved, above threshold {min(moved):.4f} .. "
                f"{max(moved):.4f}, below at least {min(below, default=float('nan')):.4f}")
            for t in TABLES:
                null = np.array([r["R"][t] for r in runs])
                entry = {"R_null": null.tolist(), "q95": float(np.percentile(null, 95)),
                         "mean": float(null.mean()), "moved_above_min": float(min(moved)),
                         "moved_below_min": min(below, default=None)}
                if len(null) == metrics.N_REWIRINGS:
                    entry["p"] = metrics.p_value(result["tables"][t]["R"], null)
                result["tables"][t][arm] = entry

        mult = metrics.bootstrap_draws(len(grid.lineages), n_boot,
                                       np.random.default_rng([seed, 2]))
        chunks = [c for c in np.array_split(mult, max(1, runner.workers)) if len(c)]
        for t in TABLES:
            if DEVICE == "cuda":
                import gpu
                draws = gpu.bootstrap_r([
                    tuple(v[d["keep"][t]] for v in (d["y"], d["F"], d["C"],
                                                    grid.type_lin[d["rows"]], grid.type_lin[d["cols"]]))
                    for d in folds], mult)
            else:
                draws = np.concatenate(
                    runner.map(_bootstrap_task, [(folder, t, c) for c in chunks]))
            lo, hi, dropped = metrics.interval(draws)
            log(f"{t}: bootstrap interval of R [{lo:.4f}, {hi:.4f}], {dropped} draws dropped")
            result["tables"][t].update(interval=[lo, hi], draws_dropped=dropped)

    return result


def rich_arm(grid, target, threshold, centroids, runner):
    rich = runner.map(_rich_task, [
        (target, threshold, grid.cell_fold, f, centroids, grid.nt, grid.n_nt, ~grid.dimorphic)
        for f in DEV_FOLDS])
    out = {t: {name: float(np.mean([r[t][name] for r in rich]))
               for name in ("RICH", "N1_same_mask")} for t in TABLES}
    return dict(out, **{"lambda": [r["lambda"] for r in rich]})


def left_right(grid, connections, threshold, runner, log):
    """C with the other hemisphere of the same animal as source, both ways.

    Clarification: hemisphere = soma side of the presynaptic neuron (neurons with no left/right
    side are left out); both hemispheres use the animal's own threshold.
    """
    cell_fold = grid.cell_fold
    keep_types = ~grid.dimorphic
    tables = {side: connections.types(side) for side in ("L", "R")}
    out = {}
    for src, dst in (("L", "R"), ("R", "L")):
        target, source = tables[dst], tables[src]
        mask_check(target, threshold, source, cell_fold, keep_types, log)
        folds = runner.map(_main_task,
                           [(target, threshold, source, cell_fold, f) for f in DEV_FOLDS])
        f_aps, c_aps = [], []
        for d in folds:
            keep = _table_masks(keep_types, d["rows"], d["cols"])["no_dimorphic"]
            f_aps.append(metrics.average_precision(d["F"][keep], d["y"][keep]))
            c_aps.append(metrics.average_precision(d["C"][keep], d["y"][keep]))
        f, c = float(np.mean(f_aps)), float(np.mean(c_aps))
        out[f"{src}_to_{dst}"] = {"F": f, "C": c, "R": c - f, "positive_density": float(
            np.mean(np.concatenate([
                d["y"][_table_masks(keep_types, d["rows"], d["cols"])["no_dimorphic"]]
                for d in folds])))}
    return out


def companion(grid, target, threshold_t, source, threshold_s, log=print):
    """Edge density between whole hemilineages over all their neurons; F and C by Spearman.

    Clarification: a neuron pair is an edge at the animal's own threshold; density = edges /
    (neurons in a x neurons in b); F is N1 on those fractions with lambda 1, C the fusion with
    log1p of the source's summed synapses between the two hemilineages. Hemilineages whose name is
    missing from either animal are left out, and counted in the record.
    """
    edges, _, sizes = target.lineage(threshold_t)
    _, synapses, source_sizes = source.lineage(threshold_s)
    pairs = np.outer(sizes, sizes)
    named = (sizes > 0) & (source_sizes > 0)
    log(f"lineage companion: {int(named.sum())} of {len(named)} hemilineages named in both animals")
    usable = np.outer(named, named) & ~edges.sealed
    density = edges.dense(~edges.sealed) / np.maximum(pairs, 1)
    f_rho, c_rho = [], []
    for f in DEV_FOLDS:
        hidden = usable & (grid.unit_fold == f)
        train = usable & (grid.unit_fold != f)
        params = _heavy("fit_n1")(density, train, COMPANION_LAMBDA)
        z = model.n1_logit(params, *_rows_cols(train))
        beta = _heavy("fit_logistic")(model.fusion_columns(z, synapses.cells(train)), density[train])
        z_hidden = model.n1_logit(params, *_rows_cols(hidden))
        fused = model.logistic_logit(
            beta, model.fusion_columns(z_hidden, synapses.cells(hidden)))
        f_rho.append(spearmanr(z_hidden, density[hidden]).statistic)
        c_rho.append(spearmanr(fused, density[hidden]).statistic)
    return {"spearman_F": float(np.mean(f_rho)), "spearman_C": float(np.mean(c_rho)),
            "lineages": int(named.sum())}


def analyse(grid, flywire, male, *, n_rewire=metrics.N_REWIRINGS, n_boot=1000, seed=0, workers=1,
            with_left_right=True, verdict_only=False, save=None, log=print):
    """All arms in both directions. `flywire`, `male` are load.Connections.

    `verdict_only` leaves out the arms that section 8 does not read (S_block, RICH, companion,
    left/right); the controls of section 7 use it. `save(record)` is called once the verdict is
    read and again after each reported arm, so a failure or a stop there loses no verdict; an arm
    that fails is recorded as {"error": ...}.
    """
    runner = Runner(1 if DEVICE == "cuda" else workers)
    if DEVICE == "cuda":
        import torch
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    tables = {"flywire": flywire.types(), "male": male.types()}
    cell_fold = grid.cell_fold
    cells = (cell_fold >= 0) & ~np.isin(cell_fold, SEALED_FOLDS)
    threshold = {"flywire": FLYWIRE_THRESHOLD,
                 "male": load.male_threshold(tables["flywire"], tables["male"], cells,
                                             FLYWIRE_THRESHOLD)}
    density = {a: float(np.mean(tables[a].cells(cells) >= threshold[a])) for a in tables}
    log(f"thresholds {threshold}; densities on unsealed scored cells {density}")
    record = {"grid": grid.counts(), "thresholds": threshold, "densities": density,
              "n_rewire": n_rewire, "n_boot": n_boot, "seed": seed, "device": DEVICE, "directions": {}}

    def peak():
        if DEVICE == "cuda":
            import torch
            record["gpu"] = {"torch": torch.__version__, "name": torch.cuda.get_device_name(),
                             "peak_reserved_gb": torch.cuda.max_memory_reserved() / 2**30,
                             "free_gb_now": torch.cuda.mem_get_info()[0] / 2**30}

    pairs = (("flywire", "male"), ("male", "flywire"))
    shares = {}
    for source, target in pairs:             # both directions, before any score
        log(f"== mask check {source}_to_{target}")
        shares[source] = mask_check(tables[target], threshold[target], tables[source], cell_fold,
                                    ~grid.dimorphic, log)
    for k, (source, target) in enumerate(pairs):
        name = f"{source}_to_{target}"
        log(f"== {name}")
        record["directions"][name] = run_direction(
            grid, tables[target], threshold[target], tables[source], threshold[source],
            shares[source], runner, n_rewire=n_rewire, n_boot=n_boot,
            seed=2 * seed + k, log=log, verdict_only=verdict_only)

    if n_rewire == metrics.N_REWIRINGS:
        read = {}
        for t in TABLES:
            verdict, failed = metrics.reading_rule({
                name: (d["tables"][t]["S"]["p"], *d["tables"][t]["interval"])
                for name, d in record["directions"].items()})
            read[t] = {"verdict": verdict, "conditions": failed}
        record["reading"] = read
        log(f"verdict (without dimorphic types): {read['no_dimorphic']}")

    peak()
    if verdict_only:
        return record
    animals = {"flywire": flywire, "male": male}

    def report(name, arm):
        try:
            record[name] = arm()
        except (RuntimeError, ValueError) as error:
            record[name] = {"error": f"{type(error).__name__}: {error}"}
            log(f"reported arm {name} failed: {record[name]['error']}")
        peak()
        if save:
            save(record)

    if save:
        save(record)
    report("lineage_companion", lambda: {
        f"{s}_to_{t}": companion(grid, animals[t], threshold[t], animals[s], threshold[s], log)
        for s, t in pairs})
    report("RICH", lambda: {
        a: rich_arm(grid, tables[a], threshold[a], grid.soma[a], runner) for a in animals})
    if with_left_right:                      # last: the plan drops it first when time runs out
        report("left_right", lambda: {
            a: left_right(grid, animals[a], threshold[a], runner, log) for a in animals})
    return record
