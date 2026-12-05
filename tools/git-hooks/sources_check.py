"""Article originals never enter this public repository; only our own notes do.

Mike's rule (Connectome seed group chat, 2026-12-05): every original - PDF, publisher or arXiv
HTML, extracted full text, XML - lives in `sources/local/<slug>/`, which is gitignored. Under
`sources/` git may hold exactly three kinds of path:

    sources/README.md
    sources/REGISTRY.md
    sources/notes/<slug>.md

Anything else staged under `sources/` is refused, and so is any staged `.pdf`, `.djvu` or `.epub`
anywhere in the tree, because an original saved next to the code it informed is the same leak
by a different path. `git add -f sources/local/...` gets past `.gitignore`; it does not get past
this check.

Run by `pre-commit` after `private_data_check.py`. Only added, copied, renamed or modified paths
are read, so the deletion that removed the earlier tracked originals passes.
Deliberate exception: `git commit --no-verify`, on Mike's word only.
"""
import re
import subprocess
import sys

ALLOWED = re.compile(r"^sources/(README\.md|REGISTRY\.md|notes/[a-z0-9][a-z0-9.\-]*\.md)$")
ORIGINAL_EXT = re.compile(r"\.(pdf|djvu|epub)$", re.IGNORECASE)


def staged_paths():
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"],
        capture_output=True, check=True,
    ).stdout.decode("utf-8", "replace")
    return [p for p in out.split("\0") if p]


def check(paths):
    refused = []
    for p in paths:
        if p.startswith("sources/") and not ALLOWED.match(p):
            refused.append((p, "only README.md, REGISTRY.md and notes/<slug>.md may be tracked under sources/"))
        elif ORIGINAL_EXT.search(p):
            refused.append((p, "an article original; it belongs in sources/local/<slug>/ (gitignored)"))
    return refused


def main():
    refused = check(staged_paths())
    if not refused:
        return 0
    print("sources-check: refused - originals stay out of this public repository:", file=sys.stderr)
    for p, why in refused:
        print(f"  {p}: {why}", file=sys.stderr)
    print("Unstage with `git restore --staged <path>`; keep the file in sources/local/<slug>/.",
          file=sys.stderr)
    print("Deliberate exception: git commit --no-verify (on Mike's word only).", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
