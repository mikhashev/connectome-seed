"""Average precision, AUC, lineage bootstrap, p_S and the reading rule (plan sections 6, 8)."""
import numpy as np

ROOM_BOUND = 0.05
P_BOUND = 0.05
N_REWIRINGS = 99
# Clarification of the plan's "tied cells enter together": two types of one hemilineage with equal
# degree have equal N1 terms, but the solver returns them apart by rounding error. Scores are
# therefore compared at this many decimals; otherwise such ties are broken by noise.
SCORE_DECIMALS = 6


class Ranked:
    """Cells sorted once by score (high to low, ties grouped), then scored under any weights."""

    def __init__(self, score, y, decimals=SCORE_DECIMALS):
        score = np.round(np.asarray(score, dtype=float), decimals)
        self.order = np.argsort(-score, kind="stable")
        ranked = score[self.order]
        self.ends = np.append(np.flatnonzero(ranked[1:] != ranked[:-1]), len(ranked) - 1)
        self.y = np.asarray(y, dtype=bool)[self.order]
        self.top_tie_share = float((self.ends[0] + 1) / len(ranked))

    def _cumulative(self, weight):
        w = np.ones(len(self.y)) if weight is None else np.asarray(weight, float)[self.order]
        positive = np.cumsum(w * self.y)[self.ends]
        total = np.cumsum(w)[self.ends]
        return positive, total

    def ap(self, weight=None):
        """Sum over distinct scores of (gain in recall) x (precision there). No interpolation."""
        positive, total = self._cumulative(weight)
        if not positive[-1] > 0:
            raise ValueError("no positive cell")
        gain = np.diff(positive, prepend=0.0)
        precision = np.divide(positive, total, out=np.zeros_like(positive), where=total > 0)
        return float(gain @ precision / positive[-1])

    def auc(self, weight=None):
        positive, total = self._cumulative(weight)
        negative = total - positive
        if not (positive[-1] > 0 and negative[-1] > 0):
            raise ValueError("AUC needs both classes")
        gain_neg = np.diff(negative, prepend=0.0)
        before = positive - np.diff(positive, prepend=0.0)
        above = before + 0.5 * (positive - before)
        return float(gain_neg @ above / (positive[-1] * negative[-1]))


def average_precision(score, y, weight=None, decimals=SCORE_DECIMALS):
    return Ranked(score, y, decimals).ap(weight)


def bootstrap_draws(n_lineages, n_draws, rng):
    """Multiplicity of each lineage in each draw of `n_lineages` with replacement."""
    picks = rng.integers(0, n_lineages, size=(n_draws, n_lineages))
    return np.stack([np.bincount(row, minlength=n_lineages) for row in picks])


def bootstrap_r(folds, multiplicities):
    """R = mean over folds of AP(C) - AP(F), per draw; NaN for a dropped draw.

    `folds`: list of (y, score_f, score_c, lin_a, lin_b). A cell weighs mult[a] * mult[b]. A draw
    leaving some fold without positive weight is dropped. Sort orders are computed once per fold.
    """
    ready = [(Ranked(f, y), Ranked(c, y), np.asarray(y, bool), a, b) for y, f, c, a, b in folds]
    out = np.full(len(multiplicities), np.nan)
    for d, mult in enumerate(multiplicities):
        total = 0.0
        for ranked_f, ranked_c, y, a, b in ready:
            weight = (mult[a] * mult[b]).astype(float)
            if not weight[y].any():
                break
            total += ranked_c.ap(weight) - ranked_f.ap(weight)
        else:
            out[d] = total / len(ready)
    return out


def interval(draws):
    """95 % percentile interval over the kept draws, and the number dropped."""
    kept = draws[np.isfinite(draws)]
    if not len(kept):
        raise ValueError("every bootstrap draw was dropped")
    lo, hi = np.percentile(kept, [2.5, 97.5])
    return float(lo), float(hi), int(len(draws) - len(kept))


def p_value(r, r_null):
    if len(r_null) != N_REWIRINGS:
        raise ValueError(f"p_S is defined on {N_REWIRINGS} rewirings, got {len(r_null)}")
    return (1 + int(np.sum(np.asarray(r_null) >= r))) / (N_REWIRINGS + 1)


def reading_rule(directions):
    """`directions`: {name: (p_S, interval lower end, upper end)} for both directions.

    Returns (verdict, failed conditions). Rows are read from the top; the failed conditions are
    those that kept ROOM from holding (for NO ROOM, those that triggered it).
    """
    if len(directions) != 2:
        raise ValueError("the rule needs exactly the two directions")
    triggers, straddles = [], []
    for name, (p, lo, hi) in directions.items():
        if not (np.isfinite([p, lo, hi]).all() and lo <= hi):
            raise ValueError(f"{name}: bad p_S or interval")
        if p > P_BOUND:
            triggers.append(f"{name}: p_S {p:.2f} > {P_BOUND}")
        if hi < ROOM_BOUND:
            triggers.append(f"{name}: upper end {hi:.4f} < {ROOM_BOUND}")
        elif lo < ROOM_BOUND:
            straddles.append(f"{name}: lower end {lo:.4f} < {ROOM_BOUND}")
    if not triggers and not straddles:
        return "ROOM", []
    if triggers:
        return "NO ROOM", triggers
    return "UNCLEAR", straddles
