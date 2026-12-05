"""Lightweight runtime/outcome checks & host resource observability for night training runs."""
import ctypes
from pathlib import Path
import shutil
import sys
import threading
import time

import numpy as np


def _has_unexpected_eval_mutation(entry):
    guard = entry.get("eval_idempotence_guard")
    if not isinstance(guard, dict):
        return False
    return bool(guard.get("unexpected_mutated_keys"))


def finalize_exit_status(rec, normal_exit="ok"):
    """Veto normal exit on state-check failure or unexpected eval-time parameter mutation."""
    for m in rec.get("rung_metrics") or ():
        checks = m.get("checks")
        if isinstance(checks, dict) and not all(checks.values()):
            return "state_check_failed"
    for err in rec.get("errors") or ():
        if isinstance(err, str) and "state check failed" in err:
            return "state_check_failed"
    for key in ("rung_metrics", "checkpoint_metrics"):
        for entry in rec.get(key) or ():
            if isinstance(entry, dict) and _has_unexpected_eval_mutation(entry):
                return "eval_mutated"
    return normal_exit


def expected_clamp_param_keys(net, decoder=None):
    """Return sorted parameter names governed by flyvis clamp_config, symmetry_config, or Conv2dHexSpace mask."""
    keys = set()
    for attr in ("clamp_config", "symmetry_config"):
        cfg = getattr(net, attr, None)
        if cfg is None:
            continue
        items = cfg.items() if hasattr(cfg, "items") else vars(cfg).items()
        for name, spec in items:
            if spec is not None and spec != [] and spec != ():
                keys.add(str(name))
    if decoder is not None and hasattr(decoder, "items"):
        for task_name, dec in decoder.items():
            for mod_name, mod in dec.named_modules():
                if getattr(mod, "_filter_to_hex", False) and getattr(mod, "weight", None) is not None:
                    prefix = f"{mod_name}." if mod_name else ""
                    keys.add(f"decoder.{task_name}.param.{prefix}weight")
    return sorted(keys)


def _to_numpy_copy(val):
    if hasattr(val, "detach"):
        return np.array(val.detach().cpu().numpy(), copy=True)
    return np.array(np.asarray(val), copy=True)


def snapshot_params(param_dict):
    """Capture bitwise snapshots (dtype, shape, bytes) of numpy arrays or torch tensors."""
    snap = {}
    for k, v in param_dict.items():
        arr = _to_numpy_copy(v)
        snap[k] = (str(arr.dtype), tuple(arr.shape), arr.tobytes())
    return snap


def params_bitwise_diff(before, after):
    """Return sorted parameter keys whose dtype, shape, or raw bytes changed."""
    keys = sorted(set(before.keys()) | set(after.keys()))
    return [k for k in keys if before.get(k) != after.get(k)]


def _restore_in_place(param_dict, saved_arrays):
    for k, saved in saved_arrays.items():
        target = param_dict[k]
        if hasattr(target, "detach"):
            import torch
            with torch.no_grad():
                target.copy_(torch.as_tensor(saved, dtype=target.dtype, device=target.device))
        else:
            target[...] = saved


def verify_evaluator_idempotence(eval_fn, param_dict):
    """Hardening #16: run eval_fn twice and check params + outputs remain bitwise identical."""
    before = snapshot_params(param_dict)
    val1 = eval_fn()
    after1 = snapshot_params(param_dict)
    diff1 = params_bitwise_diff(before, after1)

    val2 = eval_fn()
    after2 = snapshot_params(param_dict)
    diff2 = params_bitwise_diff(after1, after2)

    a1, a2 = _to_numpy_copy(val1), _to_numpy_copy(val2)
    outputs_eq = (str(a1.dtype), tuple(a1.shape), a1.tobytes()) == (
        str(a2.dtype), tuple(a2.shape), a2.tobytes()
    )
    return {
        "idempotent": bool((not diff1) and (not diff2) and outputs_eq),
        "mutated_after_first": diff1,
        "mutated_after_second": diff2,
        "outputs_bitwise_equal": outputs_eq,
        "val1": val1,
        "val2": val2,
    }


def guarded_eval_no_mutation(
    eval_fn,
    param_dict,
    *,
    restore=True,
    raise_on_mutation=False,
    expected_clamp_keys=None,
):
    """Run eval_fn while detecting (and optionally restoring or refusing) in-place mutations."""
    saved_arrays = {k: _to_numpy_copy(v) for k, v in param_dict.items()}
    before = {k: (str(a.dtype), tuple(a.shape), a.tobytes()) for k, a in saved_arrays.items()}
    val = eval_fn()
    after = snapshot_params(param_dict)
    mutated = params_bitwise_diff(before, after)
    expected_set = set(expected_clamp_keys or ())
    expected_mutated = [k for k in mutated if k in expected_set]
    unexpected_mutated = [k for k in mutated if k not in expected_set]
    if mutated and restore:
        _restore_in_place(param_dict, saved_arrays)
    if mutated and raise_on_mutation:
        raise RuntimeError(f"Evaluator mutated parameters in place: {mutated}")
    return {
        "value": val,
        "mutated_in_place": bool(mutated),
        "mutated_keys": mutated,
        "expected_clamp_mutated_keys": expected_mutated,
        "unexpected_mutated_keys": unexpected_mutated,
        "restored": bool(mutated and restore),
    }


def resolve_connectome_file(file_spec, package_connectome_dir, flyvis_root_dir):
    """Resolve connectome file using the exact precedence of flyvis connectome.py:167-176."""
    spec_path = Path(file_spec)
    if spec_path.is_file():
        return spec_path.resolve()
    pkg_candidate = Path(package_connectome_dir) / str(file_spec)
    if pkg_candidate.is_file():
        return pkg_candidate.resolve()
    root_candidate = Path(flyvis_root_dir) / "connectome" / str(file_spec)
    if root_candidate.is_file():
        return root_candidate.resolve()
    raise FileNotFoundError(f"Connectome file {file_spec} not found.")


def record_resolved_connectome(rec, args, package_connectome_dir, flyvis_root_dir, sha256_fn):
    """Record resolved Hydra connectome file, sha256, and extent provenance on rec."""
    file_spec = str(args.network.connectome.file)
    conn_extent = int(args.network.connectome.extent)
    resolved_path = resolve_connectome_file(file_spec, package_connectome_dir, flyvis_root_dir)
    resolved_sha = sha256_fn(resolved_path)
    rec["connectome_file_resolved"] = str(resolved_path)
    rec["connectome_file_resolved_sha256"] = resolved_sha
    rec["connectome_extent_resolved"] = conn_extent
    try:
        rec["boxfilter_extent_resolved"] = int(args.task.dataset.boxfilter.extent)
    except (AttributeError, KeyError, TypeError):
        pass
    rec["connectome_package_default_note"] = (
        "connectome_file/connectome_sha256 record flyvis package default; "
        "connectome_file_resolved* record the actual Hydra-resolved connectome"
    )
    return resolved_path, resolved_sha


_NVML_LOCK = threading.Lock()
_NVML_STATE = {"loaded": False, "lib": None, "handle": None}
_CPU_LOCK = threading.Lock()
_CPU_PREV = None


def _read_nvml_stats():
    out = {
        "vram_used_mib": None,
        "vram_free_mib": None,
        "vram_total_mib": None,
        "gpu_util_pct": None,
        "gpu_mem_util_pct": None,
        "gpu_temp_c": None,
        "gpu_power_w": None,
    }
    try:
        with _NVML_LOCK:
            if not _NVML_STATE["loaded"]:
                _NVML_STATE["loaded"] = True
                for name in ("nvml.dll", "libnvidia-ml.so.1"):
                    try:
                        lib = ctypes.CDLL(name)
                        init = getattr(lib, "nvmlInit_v2", None) or getattr(lib, "nvmlInit", None)
                        get_h = getattr(lib, "nvmlDeviceGetHandleByIndex_v2", None) or getattr(
                            lib, "nvmlDeviceGetHandleByIndex", None
                        )
                        if init is not None and get_h is not None and init() == 0:
                            h = ctypes.c_void_p()
                            if get_h(ctypes.c_uint(0), ctypes.byref(h)) == 0:
                                _NVML_STATE["lib"] = lib
                                _NVML_STATE["handle"] = h
                                break
                    except Exception:
                        continue
            lib = _NVML_STATE["lib"]
            h = _NVML_STATE["handle"]
        if lib is None or h is None:
            return out

        class _Mem(ctypes.Structure):
            _fields_ = [("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong), ("used", ctypes.c_ulonglong)]

        class _Util(ctypes.Structure):
            _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]

        mem = _Mem()
        if lib.nvmlDeviceGetMemoryInfo(h, ctypes.byref(mem)) == 0:
            out["vram_total_mib"] = int(mem.total >> 20)
            out["vram_free_mib"] = int(mem.free >> 20)
            out["vram_used_mib"] = int(mem.used >> 20)
        util = _Util()
        if hasattr(lib, "nvmlDeviceGetUtilizationRates") and lib.nvmlDeviceGetUtilizationRates(h, ctypes.byref(util)) == 0:
            out["gpu_util_pct"] = int(util.gpu)
            out["gpu_mem_util_pct"] = int(util.memory)
        temp = ctypes.c_uint()
        if hasattr(lib, "nvmlDeviceGetTemperature") and lib.nvmlDeviceGetTemperature(h, ctypes.c_uint(0), ctypes.byref(temp)) == 0:
            out["gpu_temp_c"] = int(temp.value)
        mw = ctypes.c_uint()
        if hasattr(lib, "nvmlDeviceGetPowerUsage") and lib.nvmlDeviceGetPowerUsage(h, ctypes.byref(mw)) == 0:
            out["gpu_power_w"] = round(float(mw.value) / 1000.0, 1)
    except Exception:
        pass
    return out


def _read_win_ram_cpu_rss():
    global _CPU_PREV
    out = {"ram_total_mib": None, "ram_avail_mib": None, "ram_used_mib": None, "ram_used_pct": None, "process_rss_mib": None, "cpu_util_pct": None}
    if sys.platform != "win32":
        return out
    try:
        from ctypes import wintypes

        class _MemStat(ctypes.Structure):
            _fields_ = [
                ("dwLength", wintypes.DWORD),
                ("dwMemoryLoad", wintypes.DWORD),
                ("ullTotalPhys", ctypes.c_uint64),
                ("ullAvailPhys", ctypes.c_uint64),
                ("ullTotalPageFile", ctypes.c_uint64),
                ("ullAvailPageFile", ctypes.c_uint64),
                ("ullTotalVirtual", ctypes.c_uint64),
                ("ullAvailVirtual", ctypes.c_uint64),
                ("ullAvailExtendedVirtual", ctypes.c_uint64),
            ]

        ms = _MemStat()
        ms.dwLength = ctypes.sizeof(_MemStat)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
            total = int(ms.ullTotalPhys >> 20)
            avail = int(ms.ullAvailPhys >> 20)
            out["ram_total_mib"] = total
            out["ram_avail_mib"] = avail
            out["ram_used_mib"] = total - avail
            out["ram_used_pct"] = round(100.0 * (total - avail) / total, 1) if total > 0 else None
    except Exception:
        pass
    try:
        from ctypes import wintypes

        class _Pmc(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        pmc = _Pmc()
        pmc.cb = ctypes.sizeof(_Pmc)
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        hproc = k32.GetCurrentProcess()
        fn = getattr(k32, "K32GetProcessMemoryInfo", None) or ctypes.WinDLL("psapi").GetProcessMemoryInfo
        fn.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Pmc), wintypes.DWORD]
        if fn(hproc, ctypes.byref(pmc), pmc.cb):
            out["process_rss_mib"] = round(float(pmc.WorkingSetSize) / (1024.0 * 1024.0), 1)
    except Exception:
        pass
    try:
        from ctypes import wintypes

        idle_ft, kern_ft, user_ft = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
        if ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle_ft), ctypes.byref(kern_ft), ctypes.byref(user_ft)):
            cur = tuple((f.dwHighDateTime << 32) | f.dwLowDateTime for f in (idle_ft, kern_ft, user_ft))
            with _CPU_LOCK:
                prev = _CPU_PREV
                _CPU_PREV = cur
            if prev is not None:
                di = cur[0] - prev[0]
                dt = (cur[1] - prev[1]) + (cur[2] - prev[2])
                if dt > 0:
                    out["cpu_util_pct"] = round(max(0.0, min(100.0, 100.0 * (dt - di) / dt)), 1)
    except Exception:
        pass
    return out


def read_host_resources(disk_path=None):
    """Read-only, zero-subprocess snapshot of RAM, CPU %, RSS, disk headroom, and NVML GPU telemetry."""
    snap = {"timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    snap.update(_read_win_ram_cpu_rss())
    try:
        du = shutil.disk_usage(Path(disk_path) if disk_path is not None else Path(__file__).resolve())
        snap["disk_free_gib"] = round(float(du.free) / (2**30), 2)
        snap["disk_total_gib"] = round(float(du.total) / (2**30), 2)
    except Exception:
        snap["disk_free_gib"] = None
        snap["disk_total_gib"] = None
    snap.update(_read_nvml_stats())
    return snap


def check_resource_headroom(snapshot, *, min_free_vram_mib=4096, min_free_ram_mib=4096, min_free_disk_gib=5.0):
    """Verify minimum free VRAM, RAM, and disk headroom from a resource snapshot dict."""
    reasons = []
    vfree = snapshot.get("vram_free_mib")
    if min_free_vram_mib > 0 and vfree is not None and vfree < min_free_vram_mib:
        reasons.append(f"free VRAM {vfree} MiB < required {min_free_vram_mib} MiB")
    rfree = snapshot.get("ram_avail_mib")
    if min_free_ram_mib > 0 and rfree is not None and rfree < min_free_ram_mib:
        reasons.append(f"free RAM {rfree} MiB < required {min_free_ram_mib} MiB")
    dfree = snapshot.get("disk_free_gib")
    if min_free_disk_gib > 0 and dfree is not None and dfree < min_free_disk_gib:
        reasons.append(f"free disk {dfree} GiB < required {min_free_disk_gib} GiB")
    return {"ok": len(reasons) == 0, "reasons": reasons, "snapshot": snapshot}
