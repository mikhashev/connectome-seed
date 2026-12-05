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
    check_resource_headroom,
    expected_clamp_param_keys,
    finalize_exit_status,
    guarded_eval_no_mutation,
    read_host_resources,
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
    # Directory paths must not match (directory trap guard #59.6)
    (root_dir / "connectome" / "subdir_trap").mkdir()
    with pytest.raises(FileNotFoundError):
        resolve_connectome_file(str(tmp_path), pkg_dir, root_dir)
    with pytest.raises(FileNotFoundError):
        resolve_connectome_file("subdir_trap", pkg_dir, root_dir)
    # Missing raises
    with pytest.raises(FileNotFoundError):
        resolve_connectome_file("does_not_exist.json", pkg_dir, root_dir)


def test_run_individual_wires_resolved_connectome_and_item16_guard():
    src = (NIGHT_DIR / "run_individual.py").read_text(encoding="utf-8")
    assert "record_resolved_connectome(" in src
    assert "guarded_eval_no_mutation(" in src
    assert "expected_clamp_param_keys(" in src
    assert "_collect_eval_params(" in src


def test_item16_partitions_expected_clamp_vs_unexpected_mutations_and_veto():
    from types import SimpleNamespace

    fake_net = SimpleNamespace(
        clamp_config={"edges_syn_strength": "non_negative", "nodes_bias": None},
        symmetry_config={"edges_sign": [[True, False]], "unused": []},
    )
    clamp_keys = expected_clamp_param_keys(fake_net)
    assert clamp_keys == ["edges_sign", "edges_syn_strength"]

    state_clamp_only = {"edges_syn_strength": np.array([-0.1, 0.5], dtype=np.float32)}

    def clamp_eval():
        np.maximum(state_clamp_only["edges_syn_strength"], 0.0, out=state_clamp_only["edges_syn_strength"])
        return 1.0

    g_ok = guarded_eval_no_mutation(
        clamp_eval,
        state_clamp_only,
        restore=True,
        raise_on_mutation=False,
        expected_clamp_keys=clamp_keys,
    )
    assert g_ok["expected_clamp_mutated_keys"] == ["edges_syn_strength"]
    assert g_ok["unexpected_mutated_keys"] == []
    assert finalize_exit_status(
        {
            "rung_metrics": [{"iteration": 1000, "checks": {"lr_unchanged": True}, "eval_idempotence_guard": g_ok}],
            "checkpoint_metrics": [],
            "errors": [],
        }
    ) == "ok"

    state_bad = {
        "edges_syn_strength": np.array([-0.1, 0.5], dtype=np.float32),
        "nodes_time_const": np.array([1.0], dtype=np.float32),
    }

    def bad_eval():
        np.maximum(state_bad["edges_syn_strength"], 0.0, out=state_bad["edges_syn_strength"])
        state_bad["nodes_time_const"][0] += 0.25
        return 2.0

    g_bad = guarded_eval_no_mutation(
        bad_eval,
        state_bad,
        restore=True,
        raise_on_mutation=False,
        expected_clamp_keys=clamp_keys,
    )
    assert g_bad["expected_clamp_mutated_keys"] == ["edges_syn_strength"]
    assert g_bad["unexpected_mutated_keys"] == ["nodes_time_const"]
    assert finalize_exit_status(
        {
            "rung_metrics": [{"iteration": 1000, "checks": {"lr_unchanged": True}, "eval_idempotence_guard": g_bad}],
            "checkpoint_metrics": [],
            "errors": [],
        }
    ) == "eval_mutated"
    assert finalize_exit_status(
        {
            "rung_metrics": [],
            "checkpoint_metrics": [{"iteration": 1000, "eval_idempotence_guard": g_bad}],
            "errors": [],
        }
    ) == "eval_mutated"


def test_start_night_connectome_file_override_in_dry_run(tmp_path):
    ps = shutil.which("powershell") or shutil.which("pwsh")
    if ps is None:
        pytest.skip("PowerShell not installed")
    mut_json = tmp_path / "dummy_mut.json"
    mut_json.write_text("{}", encoding="utf-8")
    base_cmd = [ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(START_NIGHT_PS1), "-DryRun", "-SkipPreflight"]

    with_mut = subprocess.run(
        base_cmd + ["-Extent", "5", "-ConnectomeFile", str(mut_json)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert with_mut.returncode == 0, with_mut.stderr + with_mut.stdout
    assert "network.connectome.extent=5" in with_mut.stdout
    assert "task.dataset.boxfilter.extent=5" in with_mut.stdout
    assert f"network.connectome.file={mut_json.resolve()}" in with_mut.stdout

    without_mut = subprocess.run(base_cmd, capture_output=True, text=True, check=False)
    assert without_mut.returncode == 0, without_mut.stderr + without_mut.stdout
    assert "connectome_file :" not in without_mut.stdout

    missing_mut = subprocess.run(
        base_cmd + ["-ConnectomeFile", str(tmp_path / "missing.json")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert missing_mut.returncode != 0

    with_ov = subprocess.run(
        base_cmd + ["-Override", "a=1,b=[2,3],c=4"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert with_ov.returncode == 0, with_ov.stderr + with_ov.stdout
    assert "--override a=1" in with_ov.stdout
    assert "--override b=[2,3]" in with_ov.stdout
    assert "--override c=4" in with_ov.stdout


def test_item16_collect_eval_params_covers_decoder_params_and_buffers():
    from types import SimpleNamespace
    import torch
    import run_individual as RI

    class TinyNet(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.edges_syn_strength = torch.nn.Parameter(torch.tensor([-0.1, 0.5]))
            self.clamp_config = {"edges_syn_strength": "non_negative"}
            self.symmetry_config = {}

    dec = torch.nn.Sequential(torch.nn.BatchNorm2d(2), torch.nn.Linear(2, 2))
    solver = SimpleNamespace(network=TinyNet(), decoder={"flow": dec})
    params = RI._collect_eval_params(solver)
    assert "edges_syn_strength" in params
    assert any(k.startswith("decoder.flow.param.") for k in params)
    assert any(k.startswith("decoder.flow.buffer.") and "running_mean" in k for k in params)

    dec[1]._filter_to_hex = True
    clamp_keys = expected_clamp_param_keys(solver.network, solver.decoder)
    assert "decoder.flow.param.1.weight" in clamp_keys

    def mutates_hex_conv_only():
        dec[1].weight.data.mul_(0.5)
        return 0.25

    g_hex = guarded_eval_no_mutation(
        mutates_hex_conv_only,
        params,
        restore=True,
        raise_on_mutation=False,
        expected_clamp_keys=clamp_keys,
    )
    assert g_hex["expected_clamp_mutated_keys"] == ["decoder.flow.param.1.weight"]
    assert g_hex["unexpected_mutated_keys"] == []
    assert finalize_exit_status({"rung_metrics": [{"iteration": 1000, "eval_idempotence_guard": g_hex}], "errors": []}) == "ok"

    def mutates_decoder_buf():
        dec[0].running_mean.add_(1.0)
        return 0.5

    g = guarded_eval_no_mutation(
        mutates_decoder_buf,
        params,
        restore=True,
        raise_on_mutation=False,
        expected_clamp_keys=clamp_keys,
    )
    assert g["mutated_in_place"] is True
    assert g["expected_clamp_mutated_keys"] == []
    assert any("running_mean" in k for k in g["unexpected_mutated_keys"])
    assert finalize_exit_status({"rung_metrics": [{"iteration": 1000, "eval_idempotence_guard": g}], "errors": []}) == "eval_mutated"


def test_host_resource_snapshot_and_headroom_checks():
    _ = read_host_resources()
    snap = read_host_resources()
    assert snap["timestamp_utc"].endswith("Z")
    assert snap["disk_free_gib"] is not None and snap["disk_free_gib"] > 0
    if sys.platform == "win32":
        assert snap["ram_total_mib"] > 0 and snap["ram_avail_mib"] > 0
        assert snap["process_rss_mib"] > 0
        assert snap["cpu_util_pct"] is None or (0.0 <= snap["cpu_util_pct"] <= 100.0)

    ok_res = check_resource_headroom(
        {"vram_free_mib": 16000, "ram_avail_mib": 16000, "disk_free_gib": 50.0},
        min_free_vram_mib=4096,
        min_free_ram_mib=4096,
        min_free_disk_gib=5.0,
    )
    assert ok_res["ok"] is True and ok_res["reasons"] == []

    bad_res = check_resource_headroom(
        {"vram_free_mib": 512, "ram_avail_mib": 1024, "disk_free_gib": 1.2},
        min_free_vram_mib=4096,
        min_free_ram_mib=4096,
        min_free_disk_gib=5.0,
    )
    assert bad_res["ok"] is False
    assert len(bad_res["reasons"]) == 3


def test_start_night_preflight_ram_and_disk_headroom():
    r_ok = _run_preflight(
        "-PreflightRebootKeys",
        r"HKCU:\Software\NonExistentConnectomeSeedTestKey_XYZ",
        "-MockFreeVramMiB",
        "8192",
        "-MockFreeRamMiB",
        "8192",
        "-MockFreeDiskGiB",
        "20",
    )
    assert r_ok.returncode == 0, r_ok.stderr + r_ok.stdout
    assert "resources OK:" in r_ok.stdout

    r_low_ram = _run_preflight(
        "-PreflightRebootKeys",
        r"HKCU:\Software\NonExistentConnectomeSeedTestKey_XYZ",
        "-MockFreeVramMiB",
        "8192",
        "-MockFreeRamMiB",
        "512",
        "-MinFreeRamMiB",
        "4096",
        "-MockFreeDiskGiB",
        "20",
    )
    assert r_low_ram.returncode != 0
    assert "free RAM 512 MiB" in (r_low_ram.stdout + "\n" + r_low_ram.stderr)

    r_low_disk = _run_preflight(
        "-PreflightRebootKeys",
        r"HKCU:\Software\NonExistentConnectomeSeedTestKey_XYZ",
        "-MockFreeVramMiB",
        "8192",
        "-MockFreeRamMiB",
        "8192",
        "-MockFreeDiskGiB",
        "1",
        "-MinFreeDiskGiB",
        "5",
    )
    assert r_low_disk.returncode != 0
    assert "free disk 1 GiB" in (r_low_disk.stdout + "\n" + r_low_disk.stderr)


def test_run_individual_wires_host_resources_helper():
    src = (NIGHT_DIR / "run_individual.py").read_text(encoding="utf-8")
    assert "_attach_host_resources(" in src
    assert "read_host_resources(" in src
