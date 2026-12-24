import os
import sys
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_name] = "1"
HERE = Path(__file__).resolve().parent
for _folder in (HERE.parent / "pilot2_step1", HERE):
    sys.path.insert(0, str(_folder))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

import grid as G  # noqa: E402
import gpu  # noqa: E402
import seed as net  # noqa: E402
import soma  # noqa: E402
import synth  # noqa: E402
import worlds  # noqa: E402

TINY_DENSITY = {"flywire": (0.03, 0.08), "male": (0.035, 0.09)}
QUICK = net.Recipe(edges_per_step=64, absent_per_step=192, cells_per_step=2000, max_epochs=3)


@pytest.fixture(params=["cpu", "cuda"])
def device(request, monkeypatch):
    if request.param == "cuda" and not gpu.torch.cuda.is_available():
        pytest.skip("no CUDA device")
    monkeypatch.setattr(gpu, "DEVICE", request.param)
    return request.param


@pytest.fixture(scope="session")
def tiny_labels():
    """14 lineages x 10 types and 8 unscored ones: (grid, {animal: folded centroids}, neurons)."""
    pair = synth.make_pair([10] * 14, 8, True, np.random.default_rng(3))
    neurons = {a: dict(pair[a][0], soma=pair[a][0]["soma"].copy()) for a in pair}
    for t in neurons.values():                 # the right hemisphere mirrors the left one
        right = t["side"] == "R"
        t["soma"][right, 0] = 1e6 - t["soma"][right, 0]
    grid = G.build_grid(neurons["flywire"], neurons["male"])
    return grid, {a: soma.folded(grid, t) for a, t in neurons.items()}, neurons


@pytest.fixture
def tiny_world(tiny_labels, device, monkeypatch):
    """A planted world on all tiny types, denser than real so that every fold has edges, and with
    noise enough for the rewiring to find room (at 0.1 whole blocks fill up)."""
    monkeypatch.setattr(synth, "DENSITY", TINY_DENSITY)
    grid, centroids, _ = tiny_labels
    return worlds.make_world("clear", grid, centroids, 1, divisor=1, noise=0.8)
