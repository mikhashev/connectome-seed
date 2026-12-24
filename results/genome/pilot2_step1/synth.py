"""Synthetic animal pairs of plan section 7, and the pass counts of its controls 1 and 2.

A pair is emitted as neuron tables and neuron-pair connection batches, so it passes through the same
grid construction, the same loader and the same filters as real data. The reference room R* is not
computed here: it belongs to separate reference code and is passed to `check_controls`.
The default signal and noise scales have not been checked against R* >= 0.15.
"""
import numpy as np

# (density at w >= 5, density at w >= 1), plan section 2
DENSITY = {"flywire": (0.011290, 0.03696), "male": (0.016344, 0.04569)}
SD_DEGREE, SD_TYPE, SD_NOISE = 1.0, 2.0, 1.0


def lineage_sizes(grid, divisor=4):
    """(scored types per lineage, unscored types), each divided by `divisor`, at least one."""
    scored = np.bincount(grid.type_lin[grid.type_lin >= 0], minlength=len(grid.lineages))
    unscored = int((grid.type_lin < 0).sum())
    return ([max(1, round(int(s) / divisor)) for s in scored],
            max(1, round(unscored / divisor)) if unscored else 0)


def _weights(score, density, rng):
    strong, any_ = density
    hi, lo = np.quantile(score, [1.0 - strong, 1.0 - any_])
    w = np.zeros(score.shape, dtype=np.int64)
    weak = (score >= lo) & (score < hi)
    w[weak] = rng.integers(1, 5, size=int(weak.sum()))
    top = score >= hi
    w[top] = 5 + (10.0 * (score[top] - hi) / score.std()).astype(np.int64) + rng.poisson(
        1.0, size=int(top.sum()))
    return w


def _batches(w, rng):
    """Split each type cell over its four neuron pairs (two neurons per type)."""
    a, b = np.nonzero(w)
    total = w[a, b]
    first = rng.binomial(total, 0.5)
    quarters = (rng.binomial(first, 0.5), rng.binomial(total - first, 0.5))
    parts = [quarters[0], first - quarters[0], quarters[1], total - first - quarters[1]]
    pre = np.concatenate([2 * a, 2 * a, 2 * a + 1, 2 * a + 1])
    post = np.concatenate([2 * b, 2 * b + 1, 2 * b, 2 * b + 1])
    weight = np.concatenate(parts)
    keep = weight > 0
    return [(pre[keep], post[keep], weight[keep])]


def make_pair(sizes, n_unscored, planted, rng):
    """Return {"flywire": (neurons, batches), "male": (neurons, batches)}.

    planted=True: two noisy draws of one type-specific table. planted=False: the two animals share
    only the source and target degree terms.
    """
    lin = np.concatenate([np.full(s, i) for i, s in enumerate(sizes)]
                         + [np.full(n_unscored, -1)]).astype(np.int64)
    n = len(lin)
    names = [f"CB{k:04d}" if k % 2 else f"SY{k:05d}" for k in range(n)]
    labels = [f"syn{i:03d}" if i >= 0 else "putative_primary" for i in lin]
    out_degree, in_degree = SD_DEGREE * rng.standard_normal((2, n))
    base = np.add.outer(out_degree, in_degree)
    shared = SD_TYPE * rng.standard_normal((n, n))
    centres = rng.uniform(0, 4e5, size=(len(sizes) + 1, 3))[lin]
    soma = centres + rng.normal(0, 2e4, size=(n, 3))
    nt = rng.choice(["acetylcholine", "gaba", "glutamate"], size=n)
    dimorphic = np.where(rng.random(n) < 0.012, "sexually dimorphic", "isomorphic")

    pair = {}
    for animal in ("flywire", "male"):
        own = shared if planted else SD_TYPE * rng.standard_normal((n, n))
        score = base + own + SD_NOISE * rng.standard_normal((n, n))
        w = _weights(score, DENSITY[animal], rng)

        def twice(values):
            return np.repeat(np.array(values, dtype=object), 2)

        neurons = {
            "id": np.arange(2 * n, dtype=np.int64),
            "type": twice(names), "lineage": twice(labels),
            "side": np.tile(np.array(["L", "R"], dtype=object), n),
            "dimorphism": twice(dimorphic),
            "nt": twice(nt if animal == "flywire" else [""] * n),
            "soma": np.repeat(soma, 2, axis=0) + rng.normal(0, 5e3, size=(2 * n, 3)),
        }
        pair[animal] = (neurons, _batches(w, rng))
    return pair


def check_controls(planted, absent, r_star):
    """Plan section 7, controls 1 and 2, on 20 + 20 analysis records.

    `r_star`: {direction: R*} from the separate reference code. Returns (passed, counts).
    """
    if len(planted) != 20 or len(absent) != 20:
        raise ValueError("the controls are defined on 20 planted and 20 absent pairs")
    directions = sorted(planted[0]["directions"])
    table = "no_dimorphic"

    def entry(record, name):
        return record["directions"][name]["tables"][table]

    counts = {
        "planted_contains_r_star": {d: sum(
            entry(r, d)["interval"][0] <= r_star[d] <= entry(r, d)["interval"][1]
            for r in planted) for d in directions},
        "planted_room": sum(r["reading"][table]["verdict"] == "ROOM" for r in planted),
        "absent_no_room": sum(
            r["reading"][table]["verdict"] == "NO ROOM"
            and all(entry(r, d)["interval"][1] < 0.05 for d in directions) for r in absent),
        "absent_p_passes": {d: sum(entry(r, d)["S"]["p"] <= 0.05 for r in absent)
                            for d in directions},
        # not a gate; a strongly negative value would pass NO ROOM and still mean a fault
        "absent_mean_r": {d: sum(entry(r, d)["R"] for r in absent) / 20 for d in directions},
    }
    passed = (all(r_star[d] >= 0.15 for d in directions)
              and all(v >= 17 for v in counts["planted_contains_r_star"].values())
              and counts["planted_room"] >= 19 and counts["absent_no_room"] >= 19
              and all(v <= 3 for v in counts["absent_p_passes"].values()))
    return passed, counts
