"""Invariant reader verifying line-number and full-range citations across tracked files."""
from pathlib import Path
import re
import subprocess


def _collect_line_and_range_refs(repo_root, filename_pattern):
    tracked = subprocess.check_output(["git", "ls-files"], cwd=repo_root, text=True).splitlines()
    pat = re.compile(rf"{filename_pattern}:(\d+)(?:[–-](\d+))?")
    refs = {}
    for rel in tracked:
        if rel.startswith("results/night5/rowB/"):
            continue
        txt = (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for lineno, line in enumerate(txt.splitlines(), 1):
            for match in pat.finditer(line):
                start = int(match.group(1))
                end = int(match.group(2)) if match.group(2) is not None else start
                for target_ln in range(start, end + 1):
                    refs.setdefault(target_ln, []).append(f"{rel}:{lineno}")
    return refs


def test_run_individual_line_citations_in_docs_match_e6abc59():
    repo_root = Path(__file__).resolve().parents[2]
    refs = _collect_line_and_range_refs(repo_root, r"run_individual\.py")

    baseline_lines = subprocess.check_output(
        ["git", "show", "e6abc59:tools/night/run_individual.py"],
        cwd=repo_root,
        text=True,
    ).splitlines()
    head_lines = (repo_root / "tools" / "night" / "run_individual.py").read_text(encoding="utf-8").splitlines()

    # Exact 1-for-1 wrapper call sites intentionally delegating original inline behavior below L765
    intentional_wrappers = {
        409: ("_verify_post_init(", "bias_seed_in_network_config"),
        568: ("_guarded_test_call(", "orig_test("),
        577: ("**_eval_guard_fields(", "resume_count"),
    }

    mismatches = []
    for ln, locs in sorted(refs.items()):
        base = baseline_lines[ln - 1].strip() if ln <= len(baseline_lines) else "<EOF>"
        cur = head_lines[ln - 1].strip() if ln <= len(head_lines) else "<EOF>"
        if base != cur:
            if ln in intentional_wrappers:
                new_tok, old_tok = intentional_wrappers[ln]
                if new_tok in cur and old_tok in base:
                    continue
            mismatches.append((ln, locs[0], base, cur))

    assert len(refs) >= 34
    assert not mismatches, f"Shifted or mismatched run_individual.py citations: {mismatches}"


def test_instrument_py_line_citations_match_19840f4():
    repo_root = Path(__file__).resolve().parents[2]
    refs = _collect_line_and_range_refs(repo_root, r"instrument\.py")

    baseline_lines = subprocess.check_output(
        ["git", "show", "19840f4:results/genome/c6/gpu_instrument/instrument.py"],
        cwd=repo_root,
        text=True,
    ).splitlines()
    head_lines = (repo_root / "results" / "genome" / "c6" / "gpu_instrument" / "instrument.py").read_text(
        encoding="utf-8"
    ).splitlines()

    mismatches = []
    for ln, locs in sorted(refs.items()):
        base = baseline_lines[ln - 1].strip() if ln <= len(baseline_lines) else "<EOF>"
        cur = head_lines[ln - 1].strip() if ln <= len(head_lines) else "<EOF>"
        if base != cur:
            mismatches.append((ln, locs[0], base, cur))

    assert len(refs) >= 8
    assert not mismatches, f"Shifted or mismatched instrument.py citations: {mismatches}"
