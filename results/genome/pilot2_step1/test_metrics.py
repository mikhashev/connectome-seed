import itertools

import numpy as np
import pytest

import metrics as M


def brute_ap(score, y):
    total, recall = 0.0, 0.0
    for value in sorted(set(score.tolist()), reverse=True):
        taken = score >= value
        now = y[taken].sum() / y.sum()
        total += (now - recall) * (y[taken].sum() / taken.sum())
        recall = now
    return total


def brute_auc(score, y):
    pairs = [1.0 if p > n else 0.5 if p == n else 0.0 for p in score[y] for n in score[~y]]
    return float(np.mean(pairs))


def test_ap_hand_example_with_ties():
    score, y = np.array([3.0, 2.0, 2.0, 1.0]), np.array([1, 0, 1, 0], bool)
    assert M.average_precision(score, y) == pytest.approx(0.5 * 1 + 0.5 * 2 / 3)
    # the tied pair enters together: its order in the input cannot matter
    assert M.average_precision(score[[0, 2, 1, 3]], y[[0, 2, 1, 3]]) == pytest.approx(5 / 6)
    assert M.Ranked(np.array([2.0, 2.0, 1.0]), [1, 0, 0]).top_tie_share == pytest.approx(2 / 3)
    with pytest.raises(ValueError):
        M.average_precision(score, np.zeros(4, bool))


def test_ap_and_auc_match_brute_force_and_weights_mean_repetition():
    rng = np.random.default_rng(0)
    for _ in range(200):
        n = int(rng.integers(3, 25))
        score = rng.integers(0, 5, n).astype(float)
        y = rng.random(n) < 0.4
        if not y.any() or y.all():
            continue
        assert M.average_precision(score, y) == pytest.approx(brute_ap(score, y))
        assert M.Ranked(score, y).auc() == pytest.approx(brute_auc(score, y))
        w = rng.integers(0, 4, n)
        if not w[y].any():
            continue
        assert M.average_precision(score, y, w) == pytest.approx(
            brute_ap(np.repeat(score, w), np.repeat(y, w)))


def test_bootstrap_weights_and_dropped_draws():
    y = np.array([1, 0, 0, 1], bool)
    f, c = np.array([1.0, 2.0, 3.0, 4.0]), np.array([4.0, 2.0, 1.0, 3.0])
    a, b = np.array([0, 0, 1, 1]), np.array([0, 1, 1, 2])
    mult = np.array([[1, 1, 1], [3, 0, 0], [0, 0, 3]])
    draws = M.bootstrap_r([(y, f, c, a, b)], mult)
    assert draws[0] == pytest.approx(brute_ap(c, y) - brute_ap(f, y))
    w = mult[1][a] * mult[1][b]                                   # only the first cell survives
    assert draws[1] == pytest.approx(M.average_precision(c, y, w) - M.average_precision(f, y, w))
    assert np.isnan(draws[2])                                     # no positive weight: dropped
    assert M.interval(draws)[2] == 1
    drawn = M.bootstrap_draws(5, 40, np.random.default_rng(1))
    assert drawn.shape == (40, 5) and (drawn.sum(1) == 5).all()


def test_p_value_needs_99_rewirings():
    assert M.p_value(1.0, np.zeros(99)) == pytest.approx(0.01)
    assert M.p_value(0.0, np.zeros(99)) == 1.0
    with pytest.raises(ValueError):
        M.p_value(1.0, np.zeros(20))


ROOM_ROW = (0.01, 0.06, 0.10)


@pytest.mark.parametrize("one, two, verdict, n_failed", [
    (ROOM_ROW, ROOM_ROW, "ROOM", 0),
    ((0.05, 0.05, 0.05), ROOM_ROW, "ROOM", 0),           # both bounds are inclusive
    ((0.06, 0.06, 0.10), ROOM_ROW, "NO ROOM", 1),        # p_S fails in one direction
    (ROOM_ROW, (0.01, 0.00, 0.049), "NO ROOM", 1),       # interval entirely below the bound
    ((0.20, 0.00, 0.04), ROOM_ROW, "NO ROOM", 2),
    (ROOM_ROW, (0.01, 0.04, 0.10), "UNCLEAR", 1),
    ((0.01, 0.04, 0.05), (0.01, 0.00, 0.20), "UNCLEAR", 2),
    ((0.01, 0.00, 0.20), (0.50, 0.06, 0.10), "NO ROOM", 1),   # NO ROOM is read before UNCLEAR
])
def test_reading_rule(one, two, verdict, n_failed):
    got, failed = M.reading_rule({"a": one, "b": two})
    assert (got, len(failed)) == (verdict, n_failed)


def test_no_input_fits_two_rows():
    values = (0.0, 0.049, 0.05, 0.051, 0.2)
    rows = [(p, lo, hi) for p in (0.01, 0.05, 0.06) for lo in values for hi in values if lo <= hi]
    for one, two in itertools.product(rows, repeat=2):
        both = (one, two)
        room = all(p <= 0.05 and lo >= 0.05 for p, lo, _ in both)
        none = any(p > 0.05 or hi < 0.05 for p, _, hi in both)
        unclear = all(p <= 0.05 for p, _, _ in both) and any(
            lo < 0.05 <= hi for _, lo, hi in both) and not any(hi < 0.05 for _, _, hi in both)
        assert room + none + unclear == 1
        want = "ROOM" if room else "NO ROOM" if none else "UNCLEAR"
        assert M.reading_rule({"a": one, "b": two})[0] == want


def test_reading_rule_rejects_bad_input():
    for bad in ({"a": ROOM_ROW}, {"a": ROOM_ROW, "b": (0.01, 0.2, 0.1)},
                {"a": ROOM_ROW, "b": (np.nan, 0.06, 0.1)}):
        with pytest.raises(ValueError):
            M.reading_rule(bad)
