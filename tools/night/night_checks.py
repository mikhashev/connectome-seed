"""Lightweight runtime/outcome checks for night training runs (hardening items #15 and #16)."""
from pathlib import Path

import numpy as np


def finalize_exit_status(rec, normal_exit="ok"):
    """Veto a normal exit status if any rung invariant or recorded error indicates state-check failure."""
    for m in rec.get("rung_metrics") or ():
        checks = m.get("checks")
        if isinstance(checks, dict) and not all(checks.values()):
            return "state_check_failed"
    for err in rec.get("errors") or ():
        if isinstance(err, str) and "state check failed" in err:
            return "state_check_failed"
    return normal_exit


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


def guarded_eval_no_mutation(eval_fn, param_dict, *, restore=True, raise_on_mutation=False):
    """Run eval_fn while detecting (and optionally restoring or refusing) in-place mutations."""
    saved_arrays = {k: _to_numpy_copy(v) for k, v in param_dict.items()}
    before = {k: (str(a.dtype), tuple(a.shape), a.tobytes()) for k, a in saved_arrays.items()}
    val = eval_fn()
    after = snapshot_params(param_dict)
    mutated = params_bitwise_diff(before, after)
    if mutated and restore:
        _restore_in_place(param_dict, saved_arrays)
    if mutated and raise_on_mutation:
        raise RuntimeError(f"Evaluator mutated parameters in place: {mutated}")
    return {
        "value": val,
        "mutated_in_place": bool(mutated),
        "mutated_keys": mutated,
        "restored": bool(mutated and restore),
    }


def resolve_connectome_file(file_spec, package_connectome_dir, flyvis_root_dir):
    """Resolve connectome file using the exact precedence of flyvis connectome.py:167-176."""
    spec_path = Path(file_spec)
    if spec_path.exists():
        return spec_path.resolve()
    pkg_candidate = Path(package_connectome_dir) / str(file_spec)
    if pkg_candidate.is_file():
        return pkg_candidate.resolve()
    root_candidate = Path(flyvis_root_dir) / "connectome" / str(file_spec)
    if root_candidate.exists():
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
