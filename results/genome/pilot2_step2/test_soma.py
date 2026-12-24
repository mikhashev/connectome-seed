import numpy as np
import pytest

import grid as G
import soma


def two_types():
    """One type far from the midline and one near it, both with a cell body on either side."""
    x = np.array([300.0, 700.0, 490.0, 510.0])
    n = len(x)
    return {"id": np.arange(n), "type": np.array(["far", "far", "near", "near"], object),
            "lineage": np.array(["A"] * n, object), "side": np.array(["L", "R"] * 2, object),
            "dimorphism": np.array([""] * n, object), "nt": np.array(["gaba"] * n, object),
            "soma": np.column_stack([x, [5.0, 7.0, 1.0, 1.0], np.zeros(n)])}


def step1_centroids(grid, neurons):
    return grid.soma["flywire"]


@pytest.mark.parametrize("centroids", [
    pytest.param(step1_centroids, marks=pytest.mark.xfail(
        strict=True, reason="Step 1 averages over both hemispheres")),
    soma.folded])
def test_distance_from_the_midline_survives_the_average(centroids):
    t = two_types()
    far, near = centroids(G.build_grid(t, t), t)
    assert far[0] - near[0] == pytest.approx(190)
    assert far[1] == 6                               # the other axes are plain means


def test_quantised_positions(tiny_labels):
    grid, centroids, _ = tiny_labels
    c = centroids["flywire"]
    p = soma.quantise(grid, c)
    scored = grid.type_lin >= 0
    step = (c[scored].max(0) - c[scored].min(0)) / 256
    assert (np.abs(p.nm - c)[scored] <= step / 2 + 1e-6).all()
    assert np.abs(p.scaled[scored]).max() == 1 - 1 / 256 and np.isnan(p.scaled[~scored]).all()
    level = (p.scaled[scored] + 1) * 128 - 0.5
    np.testing.assert_allclose(level, level.round(), atol=1e-9)
    broken = c.copy()
    broken[np.flatnonzero(scored)[0]] = np.nan
    with pytest.raises(ValueError, match="no soma"):
        soma.quantise(grid, broken)


def test_lineage_means_lose_only_the_place_inside(tiny_labels):
    grid, centroids, _ = tiny_labels
    c = centroids["male"]
    m = soma.lineage_means(grid, c)
    for k in range(len(grid.lineages)):
        inside = grid.type_lin == k
        assert (m[inside] == m[inside][0]).all()
        np.testing.assert_allclose(m[inside][0], c[inside].mean(0))
