"""Unit tests for night tooling hardening items #15, #16, and #17."""
import pathlib
import shutil
import subprocess
import sys

from hypothesis import given, settings, strategies as st
import numpy as np
import pytest

NIGHT_DIR = pathlib.Path(__file__).resolve().parent
if str(NIGHT_DIR) not in sys.path:
    sys.path.insert(0, str(NIGHT_DIR))

from night_checks import (  # noqa: E402
    finalize_exit_status,
    guarded_eval_no_mutation,
    record_resolved_connectome,
    resolve_connectome_file,
    verify_evaluator_idempotence,
)
import night_report as NR  # noqa: E402

START_NIGHT_PS1 = NIGHT_DIR / "start_night.ps1"


def test_item15_finalize_exit_status_clean():
    rec = {
        "rung_metrics": [
            {"iteration": 1000, "checks": {"lr_unchanged": True, "dataset_augment_restored": True}},
        ],
        "errors": [],
    }
    assert finalize_exit_status(rec) == "ok"
    assert finalize_exit_status({"rung_metrics": [], "errors": []}) == "ok"


def test_item15_finalize_exit_status_vetoes_failed_rung_check():
    rec = {
        "rung_metrics": [
            {"iteration": 1000, "checks": {"lr_unchanged": True, "dataset_augment_restored": False}},
        ],
        "errors": ["rung 1000: state check failed {'lr_unchanged': True, 'dataset_augment_restored': False}"],
    }
    assert finalize_exit_status(rec) == "state_check_failed"


def test_item15_finalize_exit_status_vetoes_error_string_alone():
    rec = {
        "rung_metrics": [],
        "errors": ["rung 5000: state check failed {'dt_unchanged': False}"],
    }
    assert finalize_exit_status(rec) == "state_check_failed"


def test_item15_night_report_prints_error_strings():
    lines = []
    run = {
        "id": "9991/000",
        "seed": 0,
        "exit": "state_check_failed",
        "final_iteration": 1000,
        "started_utc": "2026-12-04T00:00:00Z",
        "finished_utc": "2026-12-04T00:01:00Z",
        "total_train_wall_s": 10.0,
        "checkpoint_metrics": [],
        "errors": ["rung 1000: state check failed {'dataset_augment_restored': False}"],
    }
    NR.print_header("A", "run.json", run, None, lines)
    text = "\n".join(lines)
    assert "- errors: 1" in text
    assert "state check failed" in text


def _run_preflight(*extra_args):
    ps = shutil.which("powershell") or shutil.which("pwsh")
    if ps is None:
        pytest.skip("PowerShell not installed")
    cmd = [
        ps,
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(START_NIGHT_PS1),
        "-PreflightOnly",
        *extra_args,
    ]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def test_item17_preflight_passes_when_clear():
    r = _run_preflight(
        "-PreflightRebootKeys",
        r"HKCU:\Software\NonExistentConnectomeSeedTestKey_XYZ",
        "-MockFreeVramMiB",
        "8192",
        "-MinFreeVramMiB",
        "4096",
    )
    assert r.returncode == 0, r.stderr + r.stdout
    assert "preflight passed" in r.stdout


def test_item17_preflight_refuses_pending_reboot(tmp_path):
    existing_sentinel = tmp_path / "RebootRequired"
    existing_sentinel.mkdir()
    r = _run_preflight(
        "-PreflightRebootKeys",
        str(existing_sentinel),
        "-MockFreeVramMiB",
        "8192",
        "-MinFreeVramMiB",
        "4096",
    )
    combined = r.stdout + "\n" + r.stderr
    assert r.returncode != 0
    assert "PREFLIGHT REFUSED" in combined
    assert "reboot" in combined.lower()


def test_item17_preflight_refuses_low_vram():
    r = _run_preflight(
        "-PreflightRebootKeys",
        r"HKCU:\Software\NonExistentConnectomeSeedTestKey_XYZ",
        "-MockFreeVramMiB",
        "0",
        "-MinFreeVramMiB",
        "4096",
    )
    combined = r.stdout + "\n" + r.stderr
    assert r.returncode != 0
    assert "PREFLIGHT REFUSED" in combined
    assert "VRAM" in combined


def test_item16_detects_inplace_clamp_mutation_on_negative_synapse():
    arr = np.array([0.5, -0.25, 1.0], dtype=np.float32)
    orig_bytes = arr.tobytes()
    state = {"syn_strength": arr}

    def mutating_eval():
        np.maximum(state["syn_strength"], 0.0, out=state["syn_strength"])
        return float(np.sum(state["syn_strength"] ** 2))

    res = verify_evaluator_idempotence(mutating_eval, state)
    assert res["idempotent"] is False
    assert "syn_strength" in res["mutated_after_first"]

    state["syn_strength"][...] = np.frombuffer(orig_bytes, dtype=np.float32)
    guard_res = guarded_eval_no_mutation(mutating_eval, state, restore=True, raise_on_mutation=False)
    assert guard_res["mutated_in_place"] is True
    assert guard_res["restored"] is True
    assert state["syn_strength"].tobytes() == orig_bytes
    assert state["syn_strength"][1] == np.float32(-0.25)

    with pytest.raises(RuntimeError, match="Evaluator mutated parameters in place"):
        guarded_eval_no_mutation(mutating_eval, state, restore=True, raise_on_mutation=True)
    assert state["syn_strength"].tobytes() == orig_bytes


def test_item16_clean_evaluator_is_idempotent():
    state = {"syn_strength": np.array([0.5, -0.25, 1.0], dtype=np.float32)}

    def pure_eval():
        clamped = np.maximum(state["syn_strength"], 0.0)
        return float(np.sum(clamped ** 2))

    res = verify_evaluator_idempotence(pure_eval, state)
    assert res["idempotent"] is True
    assert res["mutated_after_first"] == []
    assert res["mutated_after_second"] == []
    assert res["outputs_bitwise_equal"] is True


@given(
    vals=st.lists(
        st.floats(min_value=-5.0, max_value=5.0, allow_nan=False, allow_infinity=False, width=32),
        min_size=1,
        max_size=16,
    ),
    do_clamp=st.booleans(),
)
@settings(max_examples=60, derandomize=True)
def test_item16_hypothesis_idempotence_property(vals, do_clamp):
    arr = np.array(vals, dtype=np.float32)
    has_neg_bit = bool(np.any(np.signbit(arr)))
    state = {"syn": arr}

    def eval_fn():
        if do_clamp:
            np.maximum(state["syn"], 0.0, out=state["syn"])
        return float(np.sum(np.maximum(state["syn"], 0.0)))

    res = verify_evaluator_idempotence(eval_fn, state)
    assert res["idempotent"] is (not (do_clamp and has_neg_bit))


def test_resolve_connectome_file_precedence_and_override(tmp_path):
    import hashlib
    from types import SimpleNamespace

    pkg_dir = tmp_path / "pkg_conn"
    root_dir = tmp_path / "fv_root"
    (pkg_dir).mkdir()
    (root_dir / "connectome").mkdir(parents=True)

    pkg_wt = pkg_dir / "fib25-fib19_v2.2.json"
    pkg_wt.write_bytes(b"package-wt")
    root_alt = root_dir / "connectome" / "root_only.json"
    root_alt.write_bytes(b"root-connectome")
    mutant = tmp_path / "mut_C2_pos_d3.json"
    mutant.write_bytes(b"mutant-payload-v1")

    def sha(p):
        return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

    # Case 0: explicit mutant path wins over package WT
    args = SimpleNamespace(
        network=SimpleNamespace(connectome=SimpleNamespace(file=str(mutant), extent=5)),
        task=SimpleNamespace(dataset=SimpleNamespace(boxfilter=SimpleNamespace(extent=5))),
    )
    rec = {}
    resolved, got_sha = record_resolved_connectome(rec, args, pkg_dir, root_dir, sha)
    assert resolved == mutant.resolve()
    assert got_sha == sha(mutant) != sha(pkg_wt)
    assert rec["connectome_file_resolved_sha256"] == sha(mutant)
    assert rec["connectome_extent_resolved"] == 5
    assert rec["boxfilter_extent_resolved"] == 5

    # Case 1: package resource name
    assert resolve_connectome_file("fib25-fib19_v2.2.json", pkg_dir, root_dir) == pkg_wt.resolve()
    # Case 2: root_dir/connectome/<file>
    assert resolve_connectome_file("root_only.json", pkg_dir, root_dir) == root_alt.resolve()
    # Missing raises
    with pytest.raises(FileNotFoundError):
        resolve_connectome_file("does_not_exist.json", pkg_dir, root_dir)


def test_run_individual_wires_resolved_connectome_and_item16_guard():
    src = (NIGHT_DIR / "run_individual.py").read_text(encoding="utf-8")
    assert "record_resolved_connectome(" in src
    assert "guarded_eval_no_mutation(" in src
