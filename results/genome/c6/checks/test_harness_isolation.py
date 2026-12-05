"""Positive-control tests (AP-11) for _restore_harness_globals isolation."""
import pathlib
import subprocess
import sys

CHECKS_DIR = pathlib.Path(__file__).resolve().parent
C6_DIR = CHECKS_DIR.parent
CONFTEST_SRC = CHECKS_DIR / "conftest.py"


def _write_pair(folder):
    c6 = repr(str(C6_DIR))
    (folder / "test_01_mutator.py").write_text(
        "\n".join([
            "import sys",
            f"sys.path.insert(0, {c6})",
            "import numpy as np",
            "import harness as H",
            "def test_mutate_all_four_globals():",
            "    H.ALL_CELLS = np.array([(0, 0)], dtype=np.int64)",
            "    H.STARTS = 3",
            "    H.REAL = None",
            "    H.BF_TOL = -999.0",
            "",
        ]),
        encoding="utf-8",
    )
    (folder / "test_02_reader.py").write_text(
        "\n".join([
            "import sys",
            f"sys.path.insert(0, {c6})",
            "import harness as H",
            "def test_globals_at_canonical_defaults():",
            "    assert len(H.ALL_CELLS) == 65 * 65",
            "    assert H.STARTS == 10",
            "    assert H.REAL is not None",
            "    assert H.BF_TOL >= 0.0",
            "",
        ]),
        encoding="utf-8",
    )


def test_harness_leak_fails_without_conftest(tmp_path):
    sub = tmp_path / "unprotected"
    sub.mkdir()
    _write_pair(sub)
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "--noconftest", "-p", "no:cacheprovider", "-q"],
        cwd=sub,
        capture_output=True,
        text=True,
    )
    assert r.returncode != 0, r.stdout + r.stderr
    assert "test_globals_at_canonical_defaults" in (r.stdout + r.stderr)


def test_harness_isolation_restores_all_four_globals(tmp_path):
    sub = tmp_path / "protected"
    sub.mkdir()
    _write_pair(sub)
    text = CONFTEST_SRC.read_text(encoding="utf-8").replace(
        "_C6 = pathlib.Path(__file__).resolve().parents[1]",
        f"_C6 = pathlib.Path({str(C6_DIR)!r})",
    )
    (sub / "conftest.py").write_text(text, encoding="utf-8")
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q"],
        cwd=sub,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    assert "2 passed" in r.stdout


def test_male_cns_bank_builder_pyarrow_availability():
    """Surface an explicit skip when pyarrow is missing so collection ignore is never silent."""
    import importlib.util
    import pytest

    if importlib.util.find_spec("pyarrow") is None:
        pytest.skip("test_male_cns_bank_builder.py skipped: pyarrow is not installed")
