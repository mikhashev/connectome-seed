"""One animal, fold by fold: every arm of section 5, the rewirings S, and section 6."""
import time
from collections import Counter

import numpy as np

import gpu
import linear as lin
import load
import metrics
import seed as net
import soma
from grid import DEV_FOLDS, SEALED_FOLDS

N_STARTS = 5
N_REWIRINGS = 19                       # section 7; 39 only by a dated note in the plan
VERDICT_NETS = ("G", "MEAN")
ONE_WAY = ("RICH", "N1 one-way", "RICH+G")          # arms under the one-direction mask
TABLES = ("no_dimorphic", "all")                    # the first is read for the verdict


class Animal:
    """What the arms may read of one animal. `centroids`: folded type means in nm."""

    def __init__(self, name, grid, centroids, table, threshold):
        self.name, self.grid, self.table, self.threshold = name, grid, table, threshold
        self.cell_fold = grid.cell_fold
        self.positions = {
            "type": soma.quantise(grid, centroids),
            "lineage": soma.quantise(grid, centroids, soma.lineage_means(grid, centroids))}
        self.key = {"flywire": 0, "male": 1}[name]                       # for the random seeds

    def with_table(self, table):
        out = object.__new__(Animal)
        out.__dict__.update(self.__dict__, table=table)
        return out


def _jobs(animal, s, seeds):
    y = animal.table.dense(s.fit_on) >= animal.threshold
    edges, absent = lin.flat(y), lin.flat(s.fit_on & ~y)
    inner = lin.edges(animal.table, s.inner, animal.threshold)
    return [net.Job(edges, absent, tuple(k), inner) for k in seeds]


def fit_nets(animal, s, arm, seeds, recipe):
    inp = net.inputs(animal.grid, arm, animal.positions)
    return inp, net.train(inp, _jobs(animal, s, seeds), recipe, inner=lin.flat(s.inner))


def fit_fold(animal, fold, recipe, seed, full=True, starts=N_STARTS):
    """All arms of one fold. Returns {"scores": {arm: starts x hidden cells}, "choices",
    "fitted": {arm: bytes of everything learned or chosen}, "seconds"}.

    Clarifications: a network is not refitted after its decay and epoch are chosen (the budget of
    section 9 counts three trainings per fit), so it never trains on the inner fold, while F and
    GEO are refitted on it. The fusions use the N1 (or RICH) that has not seen the inner fold
    either.
    """
    grid, table, threshold, n = animal.grid, animal.table, animal.threshold, animal.grid.n
    nm = animal.positions["type"].nm
    s = lin.split(table, animal.cell_fold, fold)
    hidden, inner = lin.flat(s.hidden), lin.flat(s.inner)
    out = {"scores": {}, "choices": {}, "fitted": {}, "seconds": {}}
    clock = time.time()

    def done(arm, scores, learned, choice=None):
        nonlocal clock
        out["scores"][arm] = np.atleast_2d(np.asarray(scores, np.float64)).astype(
            np.float32 if arm in net.ARMS else np.float64)
        out["fitted"][arm] = learned
        if choice is not None:
            out["choices"][arm] = choice
        out["seconds"][arm] = time.time() - clock
        clock = time.time()

    def network(arm, s, k):
        inp, fits = fit_nets(animal, s, arm, [
            (seed, 0, animal.key, fold, list(net.ARMS).index(arm), i) for i in range(k)], recipe)
        choice = [{"decay": f.decay, "epoch": f.epoch, "inner_ap": f.inner_ap} for f in fits]
        return inp, fits, choice, b"".join(f.bytes() for f in fits)

    f = lin.fit_f(table, threshold, s)
    done("F", f.logit(hidden, n), f.bytes(), f.lam)
    geo = lin.fit_on_top(f, False, table, threshold, s, grid, nm)
    done("GEO", geo.logit(hidden), geo.bytes())
    for arm in net.ARMS if full else VERDICT_NETS:
        inp, fits, choice, learned = network(arm, s, starts)
        done(arm, net.predict(inp, fits, hidden), learned, choice)
        if arm == "G" and full:
            y = lin.edges(table, s.inner, threshold)
            pairs = zip(net.predict(inp, fits, inner), out["scores"]["G"])
            betas, scores = [], []
            for g_inner, g_hidden in pairs:
                betas.append(lin.fuse([f.logit(inner, n, inner=True), g_inner], y))
                scores.append(lin.fused(betas[-1], [f.logit(hidden, n, inner=True), g_hidden]))
            done("N1+G", scores, lin.as_bytes(*betas), [b.tolist() for b in betas])
    if not full:
        return out

    by_lineage = lin.fit_f_lineage(table, threshold, s, grid)
    geo_lin = lin.fit_on_top(by_lineage, False, table, threshold, s, grid, nm)
    done("GEO-LIN", geo_lin.logit(hidden), by_lineage.bytes() + geo_lin.bytes(), by_lineage.lam)

    s = lin.split(table, animal.cell_fold, fold, one_way=True)
    hidden, inner = lin.flat(s.hidden), lin.flat(s.inner)
    f = lin.fit_f(table, threshold, s)
    done("N1 one-way", f.logit(hidden, n), f.bytes(), f.lam)
    rich = lin.fit_on_top(f, False, table, threshold, s, grid, nm, reciprocal=True)
    done("RICH", rich.logit(hidden), rich.bytes())
    part = lin.fit_on_top(f, True, table, threshold, s, grid, nm, reciprocal=True)
    inp, fits, choice, learned = network("G", s, 1)
    beta = lin.fuse([part.logit(inner), net.predict(inp, fits, inner)[0]],
                    lin.edges(table, s.inner, threshold))
    done("RICH+G", lin.fused(beta, [part.logit(hidden), net.predict(inp, fits, hidden)[0]]),
         part.bytes() + learned + lin.as_bytes(beta), choice)
    return out


def keep_masks(grid, cells):
    keep = ~grid.dimorphic
    rows, cols = np.divmod(cells, grid.n)
    return {"no_dimorphic": keep[rows] & keep[cols], "all": np.ones(len(cells), bool)}


def rewired_tables(animal, seed, count):
    """S: the unsealed scored cells rewired, degrees kept in both weight classes."""
    allowed = (animal.cell_fold >= 0) & ~animal.table.sealed
    whole = animal.table.dense(~animal.table.sealed)
    source = np.where(allowed, whole, 0)
    tables, moved = [], []
    for k in range(count):
        new, share = gpu.rewire(source, allowed, animal.threshold,
                                np.random.default_rng([seed, 1, animal.key, k]))
        tables.append(load.Sealed(np.where(allowed, new, whole), animal.table.sealed))
        moved.append(share)
    return tables, moved


def fit_rewired_fold(animal, tables, fold, recipe, seed):
    """F and one start of G on every rewired table, side by side. Nothing hidden is read here."""
    s = lin.split(tables[0], animal.cell_fold, fold)          # one seal, so the same masks for all
    worlds = [animal.with_table(t) for t in tables]
    jobs = [job for k, w in enumerate(worlds)
            for job in _jobs(w, s, [(seed, 2, animal.key, fold, k)])]
    inp = net.inputs(animal.grid, "G", animal.positions)
    nets = net.train(inp, jobs, recipe, inner=lin.flat(s.inner))
    return inp, nets, [lin.fit_f(w.table, w.threshold, s) for w in worlds]


def score_rewired_fold(animal, tables, fold, fits):
    """AP(G) - AP(F) of this fold on each rewired table, scored against its own edges."""
    inp, nets, floors = fits
    hidden = lin.split(tables[0], animal.cell_fold, fold).hidden
    cells = lin.flat(hidden)
    keep = keep_masks(animal.grid, cells)
    q = {t: [] for t in TABLES}
    for table, g, f in zip(tables, net.predict(inp, nets, cells), floors):
        z, y = f.logit(cells, animal.grid.n), lin.edges(table, hidden, animal.threshold)
        for t, k in keep.items():
            q[t].append(metrics.average_precision(g[k], y[k])
                        - metrics.average_precision(z[k], y[k]))
    return q


def _ideal_bits(n_cells, n_edges):
    """log2 of the number of ways to place the edges."""
    from scipy.special import gammaln
    return float((gammaln(n_cells + 1) - gammaln(n_edges + 1)
                  - gammaln(n_cells - n_edges + 1)) / np.log(2))


def carry(source, target, choices, recipe, seed, starts=N_STARTS):
    """Section 6: G trained on all dev cells of `source`, scored on the wiring of `target`.

    `choices`: the choices of G in section 5 on the source animal, over folds and starts. Positions
    and every other input are the source's.
    """
    grid, n, L = source.grid, source.grid.n, len(source.grid.lineages)
    votes = Counter(c["decay"] for c in choices)
    decay = max(votes, key=lambda d: (votes[d], d))
    epoch = int(round(float(np.median([c["epoch"] for c in choices]))))
    dev = (source.cell_fold >= 0) & ~np.isin(source.cell_fold, SEALED_FOLDS)
    y = source.table.dense(dev) >= source.threshold
    edges, absent = lin.flat(y), lin.flat(dev & ~y)
    inp = net.inputs(grid, "G", source.positions)
    fits = net.train(inp, [net.Job(edges, absent, (seed, 3, source.key, k)) for k in range(starts)],
                     recipe, decays=(decay,), epochs=epoch)
    block = grid.type_lin[:, None] * L + grid.type_lin[None, :]
    cells_in = np.bincount(block[dev], minlength=L * L)
    density = np.bincount(block[y], minlength=L * L) / np.maximum(cells_in, 1)
    ap = {t: {"G": [], "BLOCK": [], "T": []} for t in TABLES}
    for fold in DEV_FOLDS:
        mask = source.cell_fold == fold
        cells = lin.flat(mask)
        truth = lin.edges(target.table, mask, target.threshold)
        scores = {"G": net.predict(inp, fits, cells), "BLOCK": density[block[mask]][None],
                  "T": np.log1p(source.table.cells(mask))[None]}
        for t, k in keep_masks(grid, cells).items():
            for arm, rows in scores.items():
                ap[t][arm].append([metrics.average_precision(r[k], truth[k]) for r in rows])
    labels = (grid.type_lin >= 0).sum() * (np.log2(L) + np.log2(grid.n_nt) + 3 * 8)
    return {"decay": decay, "epoch": epoch,
            "AP": {t: {arm: {"mean": float(np.mean(v)), "starts": np.mean(v, 0).tolist()}
                       for arm, v in arms.items()} for t, arms in ap.items()},
            "bits": {"G": 32.0 * net.size(inp) + float(labels),
                     "BLOCK": 32.0 * int((cells_in > 0).sum()),
                     "T, edges only": _ideal_bits(int(dev.sum()), len(edges))}}
