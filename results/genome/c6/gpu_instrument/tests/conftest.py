"""Shared fixtures of the GPU instrument's tests (T-G1..T-G10 of the registration, section 10).

Run from the repository root with tools/.venv:
    tools/.venv/Scripts/python.exe -m pytest results/genome/c6/gpu_instrument/tests -q
The GPU tests (T-G1, T-G5, T-G6's subprocess part, T-G7) launch the torch venv
(instrument.TORCH_PY) as subprocesses; they are skipped if that interpreter or CUDA is absent.
Nothing here reads a real block or a sealed file: the fixtures are A's pinned synthetic store
(read-only, after check_prerun_files) and synthetic GPU runs.

One BLAS thread per process, set here before any test module imports numpy, as the instrument's
processes set it (prep, gpu_env, A's and the male script): a CPU fit made in the test process
(N1's degree terms, for one) differs in its last bits under another BLAS thread count.
"""
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from _gpu_helpers import GI, needs_gpu, run_torch, torch_available  # noqa: E402, F401
import instrument as I  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def _restore_harness_globals():
    import harness as H

    saved_all_cells = H.ALL_CELLS.copy()
    saved_starts = H.STARTS
    saved_real = H.REAL
    saved_bf_tol = H.BF_TOL
    try:
        yield
    finally:
        H.ALL_CELLS = saved_all_cells
        H.STARTS = saved_starts
        H.REAL = saved_real
        H.BF_TOL = saved_bf_tol


@pytest.fixture(scope="session")
def K():
    import knockout_regrow
    return knockout_regrow


@pytest.fixture(scope="session")
def pinned(K):
    chk = K.check_prerun_files()
    assert chk["passed"], chk["reason"]
    return I.read_store(pathlib.Path(K.PRERUN_DIR) / "raw_fits.json.gz")


@pytest.fixture(scope="session")
def d1_keys(pinned):
    return [rk for rk in pinned if rk.split("||")[1] == "ko" and rk.split("||")[2].startswith("BF:")
            and "|pc:" not in rk]
