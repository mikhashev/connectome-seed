"""Unit tests for night tooling hardening items #15 and #17."""
import pathlib
import shutil
import subprocess
import sys

import pytest

NIGHT_DIR = pathlib.Path(__file__).resolve().parent
if str(NIGHT_DIR) not in sys.path:
    sys.path.insert(0, str(NIGHT_DIR))

from night_checks import finalize_exit_status  # noqa: E402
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
