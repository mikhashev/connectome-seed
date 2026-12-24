# Pilot 2, Step 2: code of the developmental seed

Implements [the frozen plan](../../../docs/plans/2026-12-24-pilot2-step2-developmental-seed-tier1.md). Nothing has been
fitted to real wiring. `controls` and `real` refuse to start until the size of the control worlds is
settled in the plan; the training recipe is.

| file | what it holds |
|---|---|
| `soma.py` | soma positions folded over the midline, quantised, and averaged per hemilineage |
| `seed.py` | the network of section 4 and its variants; many fits trained side by side |
| `linear.py` | `F`, `GEO`, `GEO-LIN`, `RICH` and the fusions |
| `arms.py` | one fold of one animal; the rewirings `S`; section 6 |
| `reading.py` | intervals on common draws, `p_S`, the reading rule |
| `study.py` | both animals, start to outcome |
| `worlds.py`, `seed_checks.py` | the controls of section 8 |
| `tuning.py`, `tuning/` | choice of the training recipe on synthetic worlds, and its records |
| `seed_run.py` | command line: `tune`, `world`, `controls`, `real` |

Grid, loader, seal, solvers and rewiring are those of [Step 1](../pilot2_step1/), imported unchanged.

Tests, from this folder (about a minute if the files run side by side):

```
uv run --no-project --python ../../../tools/.venv/Scripts/python.exe --with pyarrow python -m pytest -q
```

One test is expected to fail (`xfail`, strict): it runs the soma check on the Step 1 averaging, which must not pass it.
