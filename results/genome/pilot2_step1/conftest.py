import os
import sys
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_name] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

import grid as G  # noqa: E402
import load  # noqa: E402
import synth  # noqa: E402


@pytest.fixture(scope="session")
def tiny():
    """14 lineages x 10 types + 8 unscored types, denser and with flatter degrees than real,
    so that every fold has positives and rewiring can move 90 % of so small a table."""
    saved, spread = dict(synth.DENSITY), synth.SD_DEGREE
    synth.SD_DEGREE = 0.3
    synth.DENSITY.update(flywire=(0.025, 0.07), male=(0.03, 0.08))
    pair = synth.make_pair([10] * 14, 8, True, np.random.default_rng(3))
    synth.DENSITY.update(saved)
    synth.SD_DEGREE = spread
    grid = G.build_grid(pair["flywire"][0], pair["male"][0])
    flywire, male = (load.aggregate(grid, *pair[a]) for a in ("flywire", "male"))
    return grid, flywire, male, pair
