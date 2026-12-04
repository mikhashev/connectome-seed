"""Invariant reader verifying line-number citations of run_individual.py across tracked files."""
from pathlib import Path
import re
import subprocess


def test_run_individual_line_citations_in_docs_match_e6abc59():
    repo_root = Path(__file__).resolve().parents[2]
    tracked = subprocess.check_output(["git", "ls-files"], cwd=repo_root, text=True).splitlines()
    pat = re.compile(r"run_individual\.py:(\d+)")
    refs = {}
    for rel in tracked:
        if rel.startswith("results/night5/rowB/"):
            continue
        txt = (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
        for lineno, line in enumerate(txt.splitlines(), 1):
            for match in pat.finditer(line):
                refs.setdefault(int(match.group(1)), []).append(f"{rel}:{lineno}")

    baseline_lines = subprocess.check_output(
        ["git", "show", "e6abc59:tools/night/run_individual.py"],
        cwd=repo_root,
        text=True,
    ).splitlines()
    head_lines = (repo_root / "tools" / "night" / "run_individual.py").read_text(encoding="utf-8").splitlines()

    mismatches = []
    for ln, locs in sorted(refs.items()):
        base = baseline_lines[ln - 1].strip() if ln <= len(baseline_lines) else "<EOF>"
        cur = head_lines[ln - 1].strip() if ln <= len(head_lines) else "<EOF>"
        if base != cur:
            mismatches.append((ln, locs[0], base, cur))

    assert len(refs) == 34
    assert not mismatches, f"Shifted run_individual.py citations: {mismatches}"
