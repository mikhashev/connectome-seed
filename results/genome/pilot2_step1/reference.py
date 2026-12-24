"""Reference room R* of plan section 7, written apart from the pipeline it checks.

It shares only the generator (synth.make_pair) with the pipeline. Aggregation, folds, masks,
threshold matching, the N1 solver (Newton on the Schur complement), the fusion and AP are
re-implemented here from the plan's text; nothing is imported from grid, load, model, metrics or
pipeline. R* is the mean over many pairs of AP(C) - AP(F) without dimorphic types.
"""
import hashlib
import math

import numpy as np

import synth

ANIMALS = ("flywire", "male")
LAMBDAS = (0.1, 1.0, 10.0)


def type_tables(pair):
    """Type-level lineage labels, dimorphic flags and summed weights straight from the pair."""
    neurons = pair["flywire"][0]
    names = sorted(set(neurons["type"]))
    at = {name: k for k, name in enumerate(names)}
    label, dimorphic = [""] * len(names), np.zeros(len(names), bool)
    for t, lin, d in zip(neurons["type"], neurons["lineage"], neurons["dimorphism"]):
        label[at[t]] = "" if lin == "putative_primary" else lin
        dimorphic[at[t]] |= d == "sexually dimorphic"
    weights = {}
    for animal in ANIMALS:
        table, batches = pair[animal]
        code = np.array([at[t] for t in table["type"]])
        w = np.zeros((len(names), len(names)))
        for pre, post, count in batches:
            np.add.at(w, (code[pre], code[post]), count)
        weights[animal] = w
    return label, dimorphic, weights


def folds(label):
    names = sorted(set(label) - {""})
    unit = {}
    for i, a in enumerate(names):
        for b in names[i:]:
            digest = hashlib.sha256(f"pilot2-step1|{a}|{b}".encode()).digest()
            unit[a, b] = unit[b, a] = int.from_bytes(digest, "big") % 10
    return np.array([[unit.get((a, b), -1) for b in label] for a in label])


def newton_n1(y, mask, lam):
    """Penalised additive logistic fit; target rows are eliminated exactly at each step."""
    m = mask.astype(float)
    t = y * m
    n, k = m.shape
    base = math.log(t.sum() / (m.sum() - t.sum()))
    a, b = np.zeros(n), np.zeros(k)

    def objective(c, a, b):
        eta = c + a[:, None] + b[None, :]
        return ((np.logaddexp(0, eta) - t * eta) * m).sum() + lam / 2 * (a @ a + b @ b)

    now = objective(base, a, b)
    for _ in range(60):
        p = 1 / (1 + np.exp(-(base + a[:, None] + b[None, :])))
        g = (p - t) * m
        ga, gb, gc = g.sum(1) + lam * a, g.sum(0) + lam * b, g.sum()
        if max(np.abs(ga).max(), np.abs(gb).max(), abs(gc)) < 1e-7:
            return base, a, b
        h = p * (1 - p) * m
        da = h.sum(1) + lam
        # unknowns after eliminating a: (b, c)
        right = np.column_stack([h, h.sum(1)])
        lower = np.empty((k + 1, k + 1))
        lower[:k, :k] = np.diag(h.sum(0) + lam)
        lower[:k, k] = lower[k, :k] = h.sum(0)
        lower[k, k] = h.sum()
        schur = lower - right.T @ (right / da[:, None])
        rhs = -np.append(gb, gc) + right.T @ (ga / da)
        step = np.linalg.solve(schur, rhs)
        move_a = -(ga + right @ step) / da
        size = 1.0
        while True:
            trial = (base + size * step[k], a + size * move_a, b + size * step[:k])
            value = objective(*trial)
            if value <= now + 1e-10 * abs(now):
                break
            size /= 2
            if size < 1e-9:
                raise RuntimeError("reference N1: no descent")
        (base, a, b), now = trial, value
    raise RuntimeError("reference N1 did not converge")


def newton_fusion(z, t, y):
    x = np.stack([np.ones_like(z), z, t])
    w = np.array([0.0, 1.0, 0.0])
    for _ in range(100):
        p = 1 / (1 + np.exp(-(w @ x)))
        g = x @ (p - y)
        if np.abs(g).max() < 1e-7:
            return w
        step = np.linalg.solve((x * (p * (1 - p))) @ x.T, g)
        w = w - step / max(1.0, np.abs(step).max())
    raise RuntimeError("reference fusion did not converge")


def ap(score, y):
    """Precision at each distinct score (to 6 decimals), weighted by the positives found there."""
    values, code = np.unique(np.round(score, 6), return_inverse=True)
    hits = np.bincount(code, weights=y)[::-1]
    cells = np.bincount(code)[::-1]
    if not hits.sum():
        raise ValueError("reference AP: no positive cell")
    return float((hits * np.cumsum(hits) / np.cumsum(cells)).sum() / hits.sum())


def rooms(pair):
    """{direction: R} of one pair."""
    label, dimorphic, weights = type_tables(pair)
    fold = folds(label)
    open_cells = (fold >= 0) & (fold < 8)
    readable = (fold < 8)
    goal = (weights["flywire"][open_cells] >= 5).sum()
    male = weights["male"][open_cells]
    cut = min(range(1, int(male.max()) + 2),
              key=lambda t: (abs((male >= t).sum() - goal), -t))
    limit = {"flywire": 5, "male": cut}
    plain = ~dimorphic[:, None] & ~dimorphic[None, :]
    out = {}
    for source, target in (ANIMALS, ANIMALS[::-1]):
        y = (weights[target] >= limit[target]) & readable
        carried = np.log(1 + weights[source])
        gains = []
        for f in range(8):
            train, inner = readable & (fold != f), fold == (f + 1) % 8
            scores = {}
            for lam in LAMBDAS:
                c, a, b = newton_n1(y, train & ~inner, lam)
                scores[lam] = ap((c + a[:, None] + b[None, :])[inner], y[inner])
            lam = max(LAMBDAS, key=lambda v: (scores[v], v))
            c, a, b = newton_n1(y, train, lam)
            z = c + a[:, None] + b[None, :]
            fit = train & open_cells
            w = newton_fusion(z[fit], carried[fit], y[fit].astype(float))
            test = (fold == f) & plain
            fused = w[0] + w[1] * z[test] + w[2] * carried[test]
            gains.append(ap(fused, y[test]) - ap(z[test], y[test]))
        out[f"{source}_to_{target}"] = float(np.mean(gains))
    return out


def one_pair(task):
    """Seeds are apart from those of the controls, which use [seed + k, planted]."""
    sizes, n_unscored, seed, k = task
    rng = np.random.default_rng([seed, 1, 7, k])
    return rooms(synth.make_pair(sizes, n_unscored, True, rng))
