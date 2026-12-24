"""Synthetic wiring on the real labels (Step 2 plan, section 8) and the pass rules of its controls.

A quarter of the types of every hemilineage, with their real transmitter and soma positions, and
both densities of Step 1. Both animals of a world share one rule; positions and noise are their
own. Unscored types are left out.
"""
from dataclasses import replace

import numpy as np
from scipy.linalg import eigh

import arms
import gpu
import linear as lin
import load
import metrics
import seed as net
import soma
import synth
from grid import DEV_FOLDS, SEALED_FOLDS
from rewire import RewireError

THRESHOLD = 5                          # synth._weights puts the strong edges at 5 and above
KINDS = ("clear", "middle", "near", "lineages", "degrees", "distance")
PLANTED = ("clear", "middle", "near")
TARGET = {"clear": 0.35, "middle": 0.20, "near": 0.10, "lineages": 0.35}     # Q* of either animal
TOLERANCE = 0.01                       # of Q*
NOISE = {"degrees": 1.0, "distance": 0.5}        # worlds without a target
MIN_PLACE = 0.05                       # clear world: true rule over itself at lineage means
SD_DEGREE, SD_PAIR, SLOPE = 1.0, 1.0, 2.0        # degrees and distance worlds, in log-odds
PLACE_WEIGHT = 6.0                     # weights that read position and distance, in planted rules
MIXED = 4                              # see _network_rule
MAX_DRAWS = 30


class NoWorld(RuntimeError):
    pass


def subset(grid, centroids, divisor, rng):
    """(grid, {animal: centroids}) with 1/divisor of the types of each hemilineage, at least one."""
    pick = np.sort(np.concatenate([
        rng.choice(members, max(1, round(len(members) / divisor)), replace=False)
        for members in (np.flatnonzero(grid.type_lin == k) for k in range(len(grid.lineages)))]))
    small = replace(grid, types=[grid.types[i] for i in pick], type_lin=grid.type_lin[pick],
                    dimorphic=grid.dimorphic[pick], is_cb=grid.is_cb[pick], nt=grid.nt[pick],
                    soma={})
    return small, {a: c[pick] for a, c in centroids.items()}


def _last_hidden(weights, inp):
    """types x types x HIDDEN: the last hidden layer for every pair, on the device."""
    w = {k: gpu._to(v[None]) for k, v in weights.items() if k not in ("w3", "b3")}
    cells = gpu._to(np.arange(inp.n ** 2), gpu.torch.int64)
    unit = np.eye(net.HIDDEN, dtype=np.float32)
    zero = gpu._to(np.zeros((1, 1, 1), np.float32))
    return gpu.torch.stack([
        net._score(dict(w, w3=gpu._to(unit[None, :, k:k + 1]), b3=zero), inp, cells)[0].double()
        for k in range(net.HIDDEN)], -1).view(inp.n, inp.n, net.HIDDEN)


def _network_rule(grid, arm, positions, rng):
    """A random network of the form of section 4, as a function of an animal's positions.

    With a purely random last layer most of the score is a source term plus a target term, which
    N1 reads off, and Q* stays below 0.25 at any noise. So the last layer is a random mix of the
    MIXED combinations of hidden units with the smallest additive share (on `positions`).
    """
    inp = net.inputs(grid, arm, positions)
    weights = net._start(inp, net.Recipe(code_sd=1.0), rng)
    for name in ("b1", "b2"):
        weights[name] = rng.standard_normal(weights[name].shape).astype(np.float32)
    if net.ARMS[arm][2]:               # inputs: codes, then [transmitter, position] twice, distance
        a, half = 2 * net.CODE_SIZE, grid.n_nt + 3
        place = [a + end - k for end in (half, 2 * half) for k in (3, 2, 1)] + [a + 2 * half]
        weights["w1"][place] *= PLACE_WEIGHT
    units = _last_hidden(weights, inp)
    units = units - units.mean((0, 1))
    mixed = units - units.mean(0, keepdim=True) - units.mean(1, keepdim=True)

    def spread(x):
        x = x.reshape(-1, net.HIDDEN)
        return (x.T @ x / len(x)).cpu().numpy()

    _, vectors = eigh(spread(mixed), spread(units) + 1e-6 * np.eye(net.HIDDEN))
    weights["w3"] = (vectors[:, -MIXED:] @ rng.standard_normal(MIXED))[:, None].astype(np.float32)

    def rule(positions):
        out = net.predict(net.inputs(grid, arm, positions), [net.Fit(weights, 0.0, 0, 0.0)],
                          np.arange(grid.n ** 2))
        return out[0].reshape(grid.n, grid.n).astype(float)

    return rule


def _simple_rule(grid, kind, rng):
    """N1, or GEO: degrees, transmitter pair and distance."""
    n = grid.n
    degree = np.add.outer(*(SD_DEGREE * rng.standard_normal((2, n))))
    pair = SD_PAIR * rng.standard_normal((grid.n_nt, grid.n_nt))[grid.nt[:, None], grid.nt]

    def rule(positions):
        if kind == "degrees":
            return degree
        rows, cols = np.divmod(np.arange(n * n), n)
        return degree + pair - SLOPE * soma.distance(positions["type"].nm, rows, cols).reshape(n, n)

    return rule


def true_gain(animal, truth, blurred=None):
    """Q*: AP of the true rule minus AP(F), mean over dev folds, no dimorphic types; with
    `blurred`, also what the true rule gains over itself at lineage-mean positions."""
    rows = []
    for fold in DEV_FOLDS:
        s = lin.split(animal.table, animal.cell_fold, fold)
        cells = lin.flat(s.hidden)
        keep = arms.keep_masks(animal.grid, cells)["no_dimorphic"]
        y = lin.edges(animal.table, s.hidden, animal.threshold)[keep]
        scores = [truth.ravel()[cells],
                  lin.fit_f(animal.table, animal.threshold, s).logit(cells, animal.grid.n)]
        if blurred is not None:
            scores.append(blurred.ravel()[cells])
        rows.append([metrics.average_precision(x[keep], y) for x in scores])
    ap = np.mean(rows, axis=0)
    out = {"AP_true": float(ap[0]), "Q*": float(ap[0] - ap[1])}
    if blurred is not None:
        out["position_gain"] = float(ap[0] - ap[2])
    return out


def _find_noise(wired, truth, target):
    """Bisection, on a log scale, for the noise at which Q* is within TOLERANCE of the target."""
    low, high = 0.02, 5.0
    if true_gain(wired(low), truth)["Q*"] < target:
        raise NoWorld("the rule cannot reach the target")
    for _ in range(12):
        noise = float(np.sqrt(low * high))
        q = true_gain(wired(noise), truth)["Q*"]
        if abs(q - target) <= TOLERANCE:
            return noise
        low, high = (noise, high) if q > target else (low, noise)
    raise NoWorld("no noise gives the target")


def _one_draw(kind, grid, places, seed, noise, rng):
    animals = [arms.Animal(a, grid, places[a], None, THRESHOLD) for a in ("flywire", "male")]
    rule = (_network_rule(grid, "G" if kind in PLANTED else "LIN", animals[0].positions, rng)
            if kind in TARGET else _simple_rule(grid, kind, rng))
    sealed = np.isin(grid.cell_fold, SEALED_FOLDS)
    out, truths, true = [], {}, {}
    for animal in animals:
        raw = rule(animal.positions)
        truth = (raw - raw.mean()) / raw.std()
        mean = animal.positions["lineage"]
        blurred = rule({"type": mean, "lineage": mean}) if kind in PLANTED else None
        shake, stream = rng.logistic(size=raw.shape), int(rng.integers(2 ** 62))

        def wired(noise):
            weights = synth._weights(truth + noise * shake, synth.DENSITY[animal.name],
                                     np.random.default_rng(stream))
            return animal.with_table(load.Sealed(weights, sealed))

        level = noise if noise is not None else NOISE.get(kind)
        if level is None:
            level = _find_noise(wired, truth, TARGET[kind])
        made = wired(level)
        true[animal.name] = dict(true_gain(made, truth, blurred), noise=level)
        if noise is None:              # a given noise is for tests: the world is taken as it comes
            if kind == "clear" and true[animal.name]["position_gain"] < MIN_PLACE:
                raise NoWorld("the rule hardly reads position inside a lineage")
            try:
                arms.rewired_tables(made, seed, arms.N_REWIRINGS)       # those of the study
            except RewireError as error:
                raise NoWorld(str(error)) from None
        out.append(made)
        truths[animal.name] = truth
    return out, truths, true


def make_world(kind, grid, centroids, seed, divisor=4, noise=None):
    """Returns ([Animal, Animal], {animal: true score}, {animal: what `true_gain` says}).

    The noise is found per animal so that Q* hits TARGET. A rule that cannot reach it, that hardly
    reads position (clear world), or whose edges cannot be rewired by 90 % is drawn anew. That
    choice looks at the true rule, F and the rewiring only, never at a trained network.
    """
    rng = np.random.default_rng([seed, KINDS.index(kind)])
    small, places = subset(grid, centroids, divisor, rng)
    refused = []
    for _ in range(MAX_DRAWS):
        try:
            animals, truths, true = _one_draw(kind, small, places, seed, noise, rng)
        except NoWorld as error:
            refused.append(str(error))
            continue
        return animals, truths, dict(true, refused=refused)
    raise NoWorld(f"{kind}, seed {seed}: {MAX_DRAWS} rules refused: {refused}")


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
            all(r["true"][a]["position_gain"] >= MIN_PLACE for a in r["animals"]) for r in records)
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
