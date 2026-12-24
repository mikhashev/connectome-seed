# Pilot 2, Step 1: result

Read by section 8 of `docs/plans/2026-12-24-pilot2-central-brain-grammar-tier1.md`.

| types | direction | AP(F) | AP(C) | R | 95 % interval | p_S | 95th pct R(S) | draws dropped |
|---|---|---|---|---|---|---|---|---|
| without dimorphic (verdict) | flywire_to_male | 0.0290 | 0.7462 | 0.7172 | 0.6925 .. 0.7389 | 0.01 | 0.0001 | 0 |
| without dimorphic (verdict) | male_to_flywire | 0.0312 | 0.7542 | 0.7230 | 0.6999 .. 0.7448 | 0.01 | 0.0001 | 0 |
| all | flywire_to_male | 0.0291 | 0.7420 | 0.7129 | 0.6890 .. 0.7344 | 0.01 | 0.0001 | 0 |
| all | male_to_flywire | 0.0312 | 0.7498 | 0.7186 | 0.6949 .. 0.7411 | 0.01 | 0.0001 | 0 |

**Verdict: ROOM**


All other reported arms are in `record.json`.

The table and the verdict above are written by `run.py`. The rest was added by hand after the run.

## Checked before the verdict was read

- Grid counts equal the numbers named in advance: `5,593` types, `4,112` scored, `168` hemilineages,
  `14,196` units, `48` dimorphic scored types.
- `S` moved at least `0.971` of the strong edges (`0.90` required). No bootstrap draw was dropped.
- Every dev fold gives `R` between `0.704` and `0.739`. Folds 8 and 9 stay sealed.
- Male threshold `9`, chosen by density: `0.0098` in FlyWire, `0.0095` in the male.

Command: `run.py real --allow-real-data --device cuda --seed 0`, 820 s, on Mike's word (Connectome seed chat
#83). The Python code is that of `a6e1f61`, which passed the [controls](../controls/README.md).

## Reported arms (no verdict)

| arm | FlyWire to male | male to FlyWire |
|---|---|---|
| source weight alone, `AP(T)` | `0.724` | `0.735` |
| `R(S_block)`, mean: lineage-level structure alone | `0.235` | `0.254` |
| lineage companion, Spearman, `F` then `C` | `0.13`, `0.81` | `0.16`, `0.81` |
| `R`, both types named `CB####` | `0.691` | `0.701` |
| `R`, neither type named `CB####` | `0.748` | `0.747` |

| within one animal | FlyWire | male |
|---|---|---|
| `AP(RICH)`, against `N1` under the same mask | `0.135` against `0.031` | `0.129` against `0.029` |
| `AP(C)`, left to right, then right to left | `0.736`, `0.746` | `0.789`, `0.792` |

- `S_block` moved only `0.49` to `0.51` of the strong edges at the least, so about half of the real
  wiring may remain in it. Its value may be too high for "lineage structure alone".
- `RICH` uses the soma position of a type averaged over both hemispheres. `4,039` (FlyWire) and `3,985` (male) of
  the `4,112` scored types have somas on both sides, so most positions fall near the midline and the distance
  loses its left-right part. `RICH` may be too low. Found on 2026-12-24 after the run; the verdict does not read it.
- The lineage companion covers the `157` hemilineages named in both animals.
- The left/right arm splits the weights by side and has another edge density, so its `AP` is not directly
  comparable with the between-animal `AP(C)`.

## What this does not say

- The ceiling is **label-conditional** (plan section 3): part of the types were named because their wiring agrees,
  which pushes the score up by an unknown amount. The arms above show sides of this; none removes it.
- Two animals of different sex and pipeline are not a population.
- Kenyon cells, many central-complex and dopaminergic types and most primary neurons are not scored.
- It tests no seed. ROOM means only that a seed can be judged on this grid. It does not say that a
  compact rule exists that fills the room.
