# How work moves in this repository

Fixed on 2026-12-05 on Mike's word (Connectome seed group chat, #150): this chain is followed
always, by every agent. It is the DPC chain (Vision → Roadmap → ADR → backlog → codebase →
runtime → logs) with the two links research needs: a pre-registration before data and a verdict
after it.

1. **Vision** — `idea.md`, `VISION.md`. What we are trying to find out. Every later step names
   the point of `idea.md` it serves.
2. **Roadmap** — `ROADMAP.md`. Which gap in the vision we close next, and why that one.
3. **Decision (ADR)** — `docs/decisions/NNN-*.md`. Reviewed in the group chat; `accepted` only on
   Mike's word given on the final text. A new decision that changes an accepted one says so and
   amends or supersedes it explicitly.
4. **Pre-registration** — `docs/plans/`. Written before any data it reads: first line = which
   `idea.md` gap it closes; then the nulls measured before the model (for wiring: between-individual
   ceiling, N1/additive baseline, degree-preserving rewiring), the features, the threshold, and what
   counts as failure. A number computed before the plan is allowed only as declared calibration.
5. **Backlog** — `backlog.md`, edited only through `dpc-messenger/tools/backlog/build.py`.
6. **Code** — `tools/`, `results/.../`. Code and the documents that cite it go in one commit;
   tests run and their exact count reported; the git hooks in `tools/git-hooks/` stay on.
   **A fix is accepted by its diff and a regression test** (Mike, 2026-12-24, Connectome seed chat #89).
   The new test must first fail on the old code, because of the error being fixed, and then pass on
   the corrected code. Whoever sends the fix reports the commit and both outcomes; the reviewer
   checks the diff and can repeat both runs.
7. **Run** — CPU or GPU, only on Mike's word, with a time estimate.
8. **Logs and verdict** — run records plus `RESULT.md`, read strictly by the registered rule.
   Explanations added after the data are labelled exploratory.
9. **Back up the chain** — the verdict updates `ROADMAP.md` and, where needed, an ADR; new
   questions become backlog entries.

**A decision made in chat is not a decision until it is written at its link** (ADR or plan). No
link is skipped; when a step is found to have been skipped, it is repaired before the next one.
