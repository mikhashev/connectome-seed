"""Lightweight runtime/outcome checks for night training runs (hardening item #15)."""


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
