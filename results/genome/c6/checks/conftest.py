"""Shared test isolation for results/genome/c6/checks.

Hash-pinned scripts and check runners in c6 mutate module-level globals on
harness.py (ALL_CELLS, STARTS, REAL, BF_TOL) at runtime. Restoring those
four globals after each test module keeps sibling test modules isolated
without editing any hash-pinned script. (scope="module" preserves intra-module
module-scoped fixtures such as lobe_L in test_knockout_regrow_male_cns.py.)
"""
import pathlib
import sys

import pytest

_C6 = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module", autouse=True)
def _restore_harness_globals():
    if str(_C6) not in sys.path:
        sys.path.insert(0, str(_C6))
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
