import numpy as np
import pytest

import metrics
import pipeline
import reference


def test_reference_and_pipeline_agree(tiny):
    """Two separate implementations of R on the same pair, in both directions."""
    grid, flywire, male, pair = tiny
    out = pipeline.analyse(grid, flywire, male, n_rewire=1, n_boot=2, verdict_only=True,
                           log=lambda _: None)
    ours = {d: v["tables"]["no_dimorphic"]["R"] for d, v in out["directions"].items()}
    theirs = reference.rooms(pair)
    assert ours == pytest.approx(theirs, abs=1e-7)
    assert min(theirs.values()) > 0.01
    assert "RICH" not in out and "S_block" not in out["directions"]["male_to_flywire"]["tables"]["all"]


def test_solver_noise_does_not_break_ties():
    score, y = np.array([2., 1., 1. + 1e-10, 0.]), np.array([1, 0, 1, 0])
    expected = (1 + 2 / 3) / 2
    assert metrics.average_precision(score, y) == pytest.approx(expected)
    assert reference.ap(score, y) == pytest.approx(expected)


def test_reference_ap_by_hand():
    # ranks: 1 hit | tie of one hit and one miss | miss -> (1*1 + 1*2/3) / 2
    assert reference.ap(np.array([4., 3., 3., 1.]), np.array([1, 1, 0, 0])) == pytest.approx(5 / 6)
