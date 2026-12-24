import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import checks
import load
import pipeline as P
import run
import synth

HERE = Path(__file__).resolve().parent


@pytest.mark.parametrize("fold", [0, 7])
def test_leakage(tiny, fold):
    grid, flywire, male, _ = tiny
    checks.leakage(grid, male.types(), 5, flywire.types(), grid.soma["male"], fold)


def test_leakage_check_can_fail(tiny, monkeypatch):
    """With a broken mask that hides nothing from the fits, the control must fire."""
    grid, flywire, male, _ = tiny
    fit = P.fit_fold
    monkeypatch.setattr(P, "fit_fold", lambda t, h, s, cells, f: fit(t, h, s, cells, (f + 1) % 8))
    with pytest.raises(AssertionError, match="leaks"):
        checks.leakage(grid, male.types(), 5, flywire.types(), grid.soma["male"], 0)


def test_seal_and_rewiring_checks(tiny, monkeypatch):
    grid, flywire, male, _ = tiny
    assert len(checks.seal(grid, male)["tables"]) == 5
    assert checks.rewiring(grid, flywire.types(), 5, 0)["moved_above"] >= 0.9
    monkeypatch.setattr(load.Sealed, "_check", lambda *_: None)
    with pytest.raises(AssertionError, match="served"):
        checks.seal(grid, male)
    monkeypatch.setattr(P, "rewire", lambda w, *_: (w[::-1, ::-1], {}))
    with pytest.raises(AssertionError):
        checks.rewiring(grid, flywire.types(), 5, 0)


def test_failed_reported_arm_keeps_the_verdict(tiny, monkeypatch):
    grid, flywire, male, _ = tiny
    monkeypatch.setattr(P, "rich_arm", lambda *_: _raise())
    saved = []
    out = P.analyse(grid, flywire, male, n_rewire=2, n_boot=5, with_left_right=False,
                    save=lambda r: saved.append(sorted(r)), log=lambda _: None)
    assert "boom" in out["RICH"]["error"] and "directions" in saved[0] and "RICH" not in saved[0]


def _raise():
    raise RuntimeError("boom")


def test_rich_mask_hides_one_direction_only(tiny):
    grid = tiny[0]
    cell_fold = grid.cell_fold
    full, upper = P.hidden_mask(cell_fold, 0), P.hidden_mask(cell_fold, 0, upper=True)
    assert upper.any() and not (upper & upper.T).any()
    assert ((upper | upper.T | np.diag(np.diag(full))) == full).all()


def test_rich_does_not_train_on_a_hidden_reciprocal(tiny, monkeypatch):
    """Its zero would mean "not seen", not "no edge"."""
    grid, _, male, _ = tiny
    seen, columns = [], P._rich_columns
    monkeypatch.setattr(P, "_rich_columns",
                        lambda z, rows, cols, *rest: seen.append((rows, cols)) or columns(
                            z, rows, cols, *rest))
    P.fit_rich(male.types(), 5, grid.cell_fold, 0, grid.soma["male"], grid.nt, grid.n_nt)
    (rows, cols), = seen                                # the training design is the only one built
    hidden = P.hidden_mask(grid.cell_fold, 0, upper=True)
    assert len(rows) and not hidden[rows, cols].any() and not hidden[cols, rows].any()


@pytest.fixture(scope="module")
def record(tiny):
    grid, flywire, male, _ = tiny
    lines = []
    out = P.analyse(grid, flywire, male, n_boot=40, log=lines.append)
    return out, lines


def test_full_pipeline_on_a_tiny_pair(record):
    out, lines = record
    assert out["reading"]["no_dimorphic"]["verdict"] in ("ROOM", "NO ROOM", "UNCLEAR")
    for d in out["directions"].values():
        for t in d["tables"].values():
            assert t["R"] == pytest.approx(t["AP"]["C"] - t["AP"]["F"])
            assert len(t["S"]["R_null"]) == 99 and t["S"]["moved_above_min"] >= 0.9
            assert t["interval"][0] <= t["interval"][1]
        assert d["tables"]["all"]["R"] > d["tables"]["all"]["S"]["q95"]    # planted signal
    assert set(out["left_right"]["male"]) == {"L_to_R", "R_to_L"}
    assert len(out["lineage_companion"]) == 2
    assert all(np.isfinite(list(c.values())).all() for c in out["lineage_companion"].values())
    first_share = next(i for i, x in enumerate(lines) if "share with a source weight" in x)
    first_score = next(i for i, x in enumerate(lines) if "AP of F" in x)
    assert first_share < first_score


def test_empty_source_stops_before_any_score(tiny):
    grid, flywire, male, _ = tiny
    target = male.types()
    empty = load.Sealed(np.zeros_like(target.sealed, dtype=np.int32), target.sealed)
    with pytest.raises(RuntimeError, match="mask is wrong"):
        P.mask_check(target, 5, empty, grid.cell_fold, ~grid.dimorphic, print)
    with pytest.raises(RuntimeError, match="no positive"):
        P.mask_check(target, 10**9, flywire.types(), grid.cell_fold, ~grid.dimorphic, print)


def test_worker_processes_give_the_same_numbers(tiny):
    grid, flywire, male, _ = tiny
    one, two = (P.analyse(grid, flywire, male, n_rewire=2, n_boot=10, workers=w,
                          with_left_right=False, log=lambda _: None) for w in (1, 2))
    for name in one["directions"]:
        for t in P.TABLES:
            a, b = (x["directions"][name]["tables"][t] for x in (one, two))
            assert a["S"]["R_null"] == pytest.approx(b["S"]["R_null"], abs=1e-12)
            assert a["interval"] == pytest.approx(b["interval"], abs=1e-12)


def test_controls_tally():
    def rec(verdict, lo, hi, p):
        t = {"no_dimorphic": {"interval": [lo, hi], "R": (lo + hi) / 2, "S": {"p": p}}}
        return {"reading": {"no_dimorphic": {"verdict": verdict}},
                "directions": {"a": {"tables": t}, "b": {"tables": t}}}

    good = [rec("ROOM", 0.1, 0.3, 0.01)] * 20
    none = [rec("NO ROOM", -0.01, 0.01, 0.5)] * 20
    r_star = {"a": 0.2, "b": 0.2}
    assert synth.check_controls(good, none, r_star)[0]
    assert not synth.check_controls(good, none, {"a": 0.2, "b": 0.14})[0]        # R* too small
    assert not synth.check_controls(good, none, {"a": 0.4, "b": 0.2})[0]         # not contained
    assert not synth.check_controls(good, none[:18] + [rec("UNCLEAR", 0, 0.1, 0.01)] * 2,
                                    r_star)[0]
    assert not synth.check_controls(good, none[:16] + [rec("NO ROOM", 0, 0.01, 0.01)] * 4,
                                    r_star)[0]                                    # p_S passes
    with pytest.raises(ValueError):
        synth.check_controls(good[:5], none, r_star)


def test_real_data_needs_the_flag(monkeypatch, tmp_path):
    monkeypatch.setattr(run, "pin", lambda: 0)
    monkeypatch.setattr(run, "limit_threads", lambda: None)

    def touched(*_):
        raise AssertionError("data was touched")

    monkeypatch.setattr(run, "_annotation_tables", touched)
    with pytest.raises(SystemExit, match="REFUSED"):
        run.main(["real", "--data-root", str(tmp_path)])
    with pytest.raises(AssertionError, match="touched"):          # the flag is what opens it
        run.main(["real", "--allow-real-data", "--data-root", str(tmp_path)])
    with pytest.raises(NotImplementedError):
        run.main(["vnc"])


def test_worker_limit():
    assert run.parser().parse_args(["real", "--workers", "28"]).workers == 28
    for bad in ("29", "0"):
        with pytest.raises(SystemExit):
            run.parser().parse_args(["real", "--workers", bad])


CHILD = """
import os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import run
read = '''
import ctypes, os
if os.name == "nt":
    k = ctypes.WinDLL("kernel32")
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.GetProcessAffinityMask.argtypes = [ctypes.c_void_p] * 3
    p, s = ctypes.c_size_t(), ctypes.c_size_t()
    k.GetProcessAffinityMask(k.GetCurrentProcess(), ctypes.byref(p), ctypes.byref(s))
    k.GetPriorityClass.argtypes = [ctypes.c_void_p]
    print(p.value, k.GetPriorityClass(k.GetCurrentProcess()) == 0x4000)
else:
    print(sum(1 << c for c in os.sched_getaffinity(0)), os.nice(0) > 0)
'''
for n in (run.N_CPUS, 2):
    mask = run.pin(n)
    child = subprocess.run([sys.executable, "-c", read], capture_output=True, text=True, check=True)
    print(mask, child.stdout.strip())
"""


def test_affinity_is_applied_and_inherited():
    done = subprocess.run([sys.executable, "-c", CHILD, str(HERE)], capture_output=True,
                          text=True, check=True)
    rows = [line.split() for line in done.stdout.splitlines()]
    assert [r[2] for r in rows] == ["True", "True"]            # the child runs below normal
    (all_mask, all_child), (two_mask, two_child) = ([int(v) for v in r[:2]] for r in rows)
    assert all_mask == all_child == (1 << min(28, os.cpu_count())) - 1
    assert two_mask == two_child == 3


def test_synthetic_entry_point(monkeypatch):
    monkeypatch.setattr(synth, "SD_DEGREE", 0.3)
    monkeypatch.setitem(synth.DENSITY, "flywire", (0.025, 0.07))
    monkeypatch.setitem(synth.DENSITY, "male", (0.03, 0.08))
    out = run._synthetic(([10] * 14, 8), False, 1, workers=1, rewirings=2, draws=10,
                         with_left_right=False)
    assert out["grid"]["lineages"] == 14 and "reading" not in out       # 2 rewirings: no verdict
