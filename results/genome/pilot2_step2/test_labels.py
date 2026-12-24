"""The real annotation tables and the command line. No connection data is read."""
import json

import numpy as np
import pytest

import grid as G
import gpu
import seed as net
import seed_run
import soma
import worlds
from conftest import QUICK

ROOT = seed_run.step1.DEFAULT_DATA


@pytest.mark.skipif(not all((ROOT / p).is_file() for p in G.ANNOTATION_FILES.values()),
                    reason="annotation tables absent")
def test_numbers_of_the_plan_on_the_real_labels():
    pytest.importorskip("pyarrow")
    grid, centroids, _, _ = seed_run.labels(ROOT)
    scored = grid.type_lin >= 0
    assert grid.counts()["scored_types"] == 4112 and grid.n_nt == 6
    places = {a: soma.quantise(grid, c) for a, c in centroids.items()}
    assert {a: len(np.unique(p.nm[scored], axis=0)) for a, p in places.items()} == {
        "flywire": 4102, "male": 4093}
    assert len(np.unique(np.column_stack([grid.type_lin, grid.nt])[scored], axis=0)) == 270
    positions = {"type": places["male"], "lineage": places["male"]}
    assert {a: net.size(net.inputs(grid, a, positions)) for a in ("G", "MEAN", "CODE")} == {
        "G": 4929, "MEAN": 4929, "CODE": 67425}
    small, _ = worlds.subset(grid, centroids, 4, np.random.default_rng(0))
    assert len(np.unique(small.type_lin)) == 168 and 1000 < small.n < 1100


@pytest.mark.parametrize("extra", [["--only-true"], []])
def test_world_command(tiny_labels, monkeypatch, tmp_path, extra):
    grid, centroids, neurons = tiny_labels
    monkeypatch.setattr(seed_run, "labels", lambda _: (grid, centroids, neurons, {}))
    monkeypatch.setattr(seed_run.step1, "pin", lambda: 0)
    monkeypatch.setattr(seed_run.step1, "limit_threads", lambda: None)
    monkeypatch.setattr(worlds.synth, "DENSITY", {"flywire": (0.03, 0.08), "male": (0.035, 0.09)})
    monkeypatch.setattr(gpu, "DEVICE", gpu.DEVICE)               # put back after the test
    seed_run.main(["world", "--kind", "clear", "--noise", "1", "--seed", "101", "--divisor", "1",
                   "--device", "cpu", "--out", str(tmp_path), "--starts", "1", "--rewirings", "1",
                   "--draws", "5", "--recipe", json.dumps(dict(vars(QUICK), max_epochs=1)), *extra])
    out = json.loads((tmp_path / "world.json").read_text(encoding="utf-8"))
    assert set(out["true"]) == {"flywire", "male"} and "seconds" in out["machine"]
    assert ("animals" in out) == (not extra) and "reading" not in out
