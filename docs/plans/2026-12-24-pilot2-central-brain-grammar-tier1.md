**Gap closed:** `idea.md` point 1. Before a compact heritable seed can be judged, we must know how
well one real animal's wiring predicts another's, and how much of that plain connection counts
already explain.

# Pilot 2, Step 1: transfer ceiling and null floor on the central brain (Tier 1)

**Status:** revision 3, frozen. One review round and one cross-check (Ark, Anti, Johnny, Zcode;
changes in §12). No code written, no connection weight read for it, nothing run.
**Depends on:** `ADR-005`, `ADR-006`, `ADR-008` with its amendment of 2026-12-24.
**Scope:** Step 1 only. It tests no seed. Step 2 (the seed) gets its own pre-registration after
Step 1 is read; §9 lists what is already owed to it.

## 1. Admission sentence (ADR-005)

Step 1 closes one number on the forward path: the room `R` between the null floor and the
between-individual ceiling. A seed's Step 2 score is read as a fraction of `R`; if `R` is close to
zero, no seed can be judged on this substrate.

## 2. Numbers seen before this plan (declared calibration)

- From `ADR-008`: grid size, annotation coverage, and whole-grid edge counts of both animals at
  `w >= 1` and `w >= 5` (densities `0.0113` and `0.0163` at `w >= 5`). These four counts covered the
  whole grid, so they include the cells sealed in §5. They are descriptive: no threshold is computed
  from them.
- From the preprint of Berg et al. (bioRxiv 10.1101/2025.10.09.680999), all about edges between
  matched **neurons**, not types: about 60 % of single-synapse connections in one hemisphere are
  absent from another hemisphere "from either the same or another brain"; a male edge needs more than
  10 synapses to be present in the female with probability 0.90, and a female edge more than 7 the
  other way.
- From the annotation tables only: every count in §4 and §5.

No transfer score, baseline score or per-block edge count has been computed.

## 3. A bias to state first: the type labels are partly made from wiring

Berg et al. state that the matching pipeline "was run iteratively" and that terminal cell typing "was
primarily connectivity-based", with morphology (NBLAST) as a frequent cross-check. So part of the
neurons share a type name **because** their wiring agrees, and the ceiling then scores that same
wiring. This pushes the score **up**. Sex and pipeline differences push it **down**. The net direction
is unknown, so the result is a **label-conditional ceiling**: neither a lower nor an upper bound.

The tables carry no flag for how a type was matched, so the bias cannot be removed here. Three
reported checks (§6) each show one side of it; none removes it, and together they do not either.

## 4. Data and grid

- **Files:** the four local files named in `ADR-008`; their sha256 go into the run record.
- **Types:** whole-string equality of `flywireType` (male, `superclass = cb_intrinsic`) and
  `cell_type` (FlyWire, `super_class = central`): `5,593` types, the grid of `ADR-008`. A label with
  commas (`103` of them, the same string on both sides) is one type.
- **Cell weight:** the summed synapse count over all neuron pairs of the ordered type pair.
- **Hemilineage of a type:** the label held by at least 80 % of its FlyWire neurons.
- **Not scored, kept in training:** types labelled `putative_primary` (`1,373` types), `primary`,
  `no_lineage` or unlabelled, which are baskets and not clones; and types whose top label holds under
  80 %. Fold and bootstrap would otherwise hang on one basket that touches 43 % of all cells.
- **Scored set:** `4,112` types in `168` hemilineages, `54 %` of the grid's cells, holding `52 %` of
  FlyWire and `53 %` of male central-brain neurons. **What this leaves out:** Kenyon cells, many
  central-complex and dopaminergic types (their neurons come from several neuroblasts) and
  most primary neurons. The verdict does not speak about them.
- **Edge:** FlyWire weight `>= 5`, the same cut `ADR-008` used. The male threshold is the integer
  whose edge density is closest to FlyWire's (ties: the larger), **both** densities taken on the
  unsealed scored cells. It is chosen from two densities, never from a score, and fixed before any
  score.
- **Compound lineage names** such as `VLPl1_or_VLPl5` stay as they are: `24` of the `168`, `787` types
  together, the largest `99` types. They may join two clones, but each is one bounded cluster.

## 5. Held-out blocks and masks

- **Unit:** an unordered pair of hemilineages, both directions together.
- **Folds:** `sha256("pilot2-step1|" + a + "|" + b) mod 10`, `a <= b` in code-point order. No edge
  count is consulted. `14,196` units; the ten folds hold `1.60` to `1.73` million cells each.
- **Folds `8` and `9`: Tier-2 sealed. Folds `0..7`: Tier-1 dev,** each hidden in turn.

| cells | in the target animal | in the source animal |
|---|---|---|
| the dev fold being scored | **hidden** | **visible**: this is what "transfer" means |
| other dev folds, unscored types | visible, used for training | visible |
| sealed folds `8`, `9` | never read | never read |

**What is sealed is connection data:** every weight, count or density of any neuron pair whose two
lineages form a sealed unit, in every arm of §6. Annotations (type, lineage, side, `dimorphism`,
position, neurotransmitter) are read for all neurons; without them no fold can be assigned.

Training cells for every fit are the unsealed scored cells outside the hidden fold; `N1` also trains on
the unscored types. The null `S` sees exactly what `C` sees; only the source wiring is rewired, on the
unsealed scored cells and within them, so degrees are kept on the same cells that are scored. The share of hidden cells
with a non-zero source weight is printed per fold before any score. If it is zero in a fold, the run
stops: the mask is wrong.

## 6. What is measured

Both directions: FlyWire to male, male to FlyWire.

| name | what it is | role |
|---|---|---|
| `F` (floor) | `N1`: logistic model with one term per source type and one per target type, ridge `lambda` in `{0.1, 1, 10}` chosen on one inner training fold; the chosen value and `F` at all three are printed | verdict |
| `C` (ceiling) | logistic fusion of the `N1` logit and `T`, fitted on training cells. Raw `T` is zero in most cells and cannot rank them; the fusion can | verdict |
| `S` (null) | the same fusion with the source edges rewired, every type keeping its in- and out-degree; `99` rewirings | verdict |
| `T` | the source animal's `log1p(weight)` in the same cell, alone | reported |
| `S_block` | rewiring that also keeps the edge count of each hemilineage pair: what lineage-level structure alone transfers | reported |
| `RICH` | the Richter-type baseline `ADR-008` requires: `N1` + soma distance + source-by-target neurotransmitter pair + reciprocal edge. For the reciprocal edge only the direction `a -> b` (`a < b`) of a pair is hidden; it is compared only with `N1` under that same mask, never with `F` | reported |
| lineage companion | edge density between whole hemilineages over all their neurons, unsealed units only, matched by lineage name and not by type; `F` and `C` scored by Spearman correlation | reported, check on §3 |
| label strata | `F`, `C` and `R` separately for cells whose two types are both `CB####` names (created during connectome typing) and both not | reported, check on §3 |
| left/right | `C` with the source being the other hemisphere of the **same** animal (weights split by the side of the source neuron's soma): no sex or pipeline difference | reported, check on §3 |

The lineage companion says nothing about partner choice inside a lineage pair. The strata also differ
in size and density, and left/right matching used wiring as well. They describe; they do not decide.
If the time cap is reached, left/right is dropped first and the note says so.

**Primary metric:** average precision (`AP`), computed over all hidden cells of a fold and averaged
over the eight dev folds. Definition: the sum over distinct score values, from high to low, of the
gain in recall times the precision at that value; tied cells enter together. No interpolation. A fold
with no positive cell stops the run. `AUC` and `R` in `AUC` are printed beside it, for comparison
with Pilot 1. The share of hidden cells tied at the top score is printed.

**Primary quantity:** `R = AP(C) - AP(F)`, one per direction.

**Uncertainty:** a 95 % percentile interval of `R` from `1,000` bootstrap draws of the `168`
hemilineages; `C` and `F` are scored on the same draw. The spread of `R` over the eight folds is
printed beside it.

**Sex:** the verdict is read without types whose `dimorphism` is, in either table, `sexually
dimorphic` or `potentially sexually dimorphic`: `64` types on the grid, the same in both tables, `48`
of them scored. The table with them included is printed next to it. Sex-specific types are already
absent from the shared grid.

## 7. Controls that must pass before real data is scored (ADR-006)

Synthetic animals pass through the same loader and the filter of §4. They have all `168` hemilineages
and the edge densities of §2, with a quarter of the types per lineage (at least one), which costs about
a sixteenth of a full grid. One further pair at full size measures time and memory.

1. **Planted signal:** `20` pairs, each two noisy draws from one type-specific wiring table. `R*` is
   the mean of `AP(C) - AP(F)` over `200` further pairs from the same generator, computed by separate
   reference code, so it is the room for transfer from a *noisy* animal and not from the true table.
   The noise is set so that `R* >= 0.15`. Required, per direction: the interval contains `R*` in at
   least `17` pairs. Required, both directions: ROOM in at least `19`.
2. **Planted absence:** `20` pairs that share only degrees. Required: NO ROOM in at least `19`, with
   the upper end of the interval below `0.05`; per direction, `p_S <= 0.05` in at most `3`.
3. **Leakage test:** at a fixed male threshold and a fixed thread count, emptying, filling or
   inverting the hidden fold of the target animal leaves `lambda` and every parameter of `F`, `C` and
   `RICH` bitwise unchanged.
4. **Seal test:** the loader raises an error if connection data of a sealed unit is requested, in
   either animal and for every arm.
5. **Rewiring test:** in- and out-degrees are preserved exactly on the unsealed scored cells, and at
   least `90 %` of edges have moved. Below that the run stops; it applies to real data too.

A failed control stops the work: the code is fixed and the controls rerun before real data is touched.

## 8. Reading rule

`p_S = (1 + #{R(S) >= R}) / 100` per direction, from the `99` rewirings. It asks whether transfer beats
degrees. The bootstrap interval asks how large the room is. They are separate instruments; the
interval is expected to be the stricter one. Both, and the 95th percentile of `R(S)`, are always printed.

Both ends always come from the one interval of that direction; nothing is pooled over directions. The
rows are read from the top and exclude each other.

| outcome | condition | what follows |
|---|---|---|
| **ROOM** | in both directions `p_S <= 0.05` **and** the lower end of that direction's interval is `>= 0.05` | Step 2 is pre-registered on this grid |
| **NO ROOM** | in either direction `p_S > 0.05` **or** the upper end of that direction's interval is `< 0.05` | the fallback floor of `ADR-008` item 1(b) is reached; Mike decides on reopening the optic lobe |
| **UNCLEAR** | anything else: `p_S` passes in both, and at least one interval straddles `0.05` | no claim |

UNCLEAR is deliberately wide: both other outcomes change the course of the project. All four
conditions must hold for ROOM, so no multiplicity correction is needed for it. Naming the condition
that failed is a description, not a finding.

**Why `0.05`:** it is a judgement. A seed that recovers a fifth of a room of `0.05` gains `0.01` in
`AP`, about the chance level, which equals the edge density (`0.0113` in FlyWire; the male density is
matched to it by §4). Smaller gains are not worth building for. The density on the scored cells is not
yet known; it will be printed, and `0.05` does not move with it. It is fixed here, before the ceiling is known.

**VNC (secondary):** one animal, so no ceiling. `F` is reported on `trumanHl` blocks against its
degree-preserving rewirings, no verdict.

## 9. Owed to the Step 2 plan

- The pass threshold is a quantile of the measured null band, not a constant. In Pilot 1 the constant
  `+0.08` lay below the null's 95th percentile on `Block_A`.
- The seed must be compared with `S_block` and `RICH` as well as `N1`. Beating `N1` with
  lineage-level structure alone is not type-level grammar.
- If an auxiliary training target is used, add a shuffled-target arm: real wiring, same budget, broken
  pairing of visible context and hidden target. The stratum for shuffling is fixed before data.
- `AP` and description length are read together; the spread over seeds is printed.
- `Dpr/DIP` expression, `birthtime` and per-type `shTF` order stay out. Each is a new feature class
  and needs its own plan.

## 10. Budget and run

ADR-006 Tier 1: `0.5-2` days of engineering. Runs on the GPU. The run estimate is measured on the synthetic
animals (at most 28 workers, pinned to 14 of the 16 cores; 2 cores stay free) and given to Mike with the
request to run; nothing runs on real data before his word. Output: a machine record with input hashes, and a `RESULT.md` read by §8 only.

## 11. What this step cannot say

It cannot separate label circularity from true similarity (§3). It covers only types with a clonal
lineage label (§4) and, for the verdict, without the `48` dimorphic ones (§6). It says nothing
about whether any seed works.

## 12. Changes after review

| raised by | change |
|---|---|
| Zcode | whole-string types restored (`5,593`; revision 1's comma rule gave `5,490`); label-share rule; exact `dimorphism` strings; scope of the Berg numbers |
| Anti | non-clonal baskets removed from scoring; label strata; dimorphic types agree in both tables |
| Ark | mask table; `AP` definition, ties, empty folds; `RICH` with neurotransmitter; left/right as a reported row; controls restated by size; `S_block` owed to Step 2 |
| Johnny | mechanism of the bias in §3; bootstrap raised from `200` to `1,000`; `p_S` and interval described separately; lineage companion not sold as full protection |

Cross-check, revision 3:

| raised by | change |
|---|---|
| Anti | §7 could be passed by an inflated interval, a broken `p_S` or a rewiring that moves nothing: verdicts, `p_S` counts and a moved-edge minimum are now required; `R*` defined; leakage test at a fixed threshold; controls on a quarter-size grid |
| Ark | region named for both densities; whole-grid counts marked descriptive; seal defined as connection data; lineage companion restricted to unsealed units; `RICH` not comparable with `F`; compound lineages declared |
| Johnny | interval ends named per direction; `lambda` printed; rewiring grid named; both narrowings of the verdict stated in §11 |
| Zcode | all annotation counts recomputed independently, no difference |

After the freeze (2026-12-24, before any code ran): §10 CPU budget set by Mike to 14 cores and 28 threads,
was 30 workers. Nothing in §4 to §8 changes.

From writing the code (2026-12-24, no weight read, no §7 pair run): §4 counted `23` compound names
with `760` types and had missed `SLPal3_and_SLPal4_dorsal`; it is `24` and `787`, same rule. Two
readings are fixed: tied scores in `AP` are compared at 6 decimals, because types with equal degree
get equal `N1` terms only up to solver error; and `S` swaps edges only within the same class (above
or below the threshold), each weight moving with its source, so degrees hold in both classes.

From the code review (2026-12-24, no weight read, no §7 pair run): the seal goes by every lineage a
neuron may belong to, because the male table spells 11 of the 168 names differently. A cell with an
unscored type that lost a neuron pair to the seal is not used to train `N1` (about `0.12` of `14.4`
million such cells per animal); a dev cell that lost one stays, with the rest of its weight (`902` of
`13.5` million cells in FlyWire, `54,363` in the male). `RICH` is not fitted on cells whose reciprocal
edge is hidden. Weak edges have no moved-share gate: unmoved ones raise `R(S)` and so only make ROOM
harder; their share is printed.

GPU (2026-12-24, before any §7 control): §10 said "CPU only"; Mike's standing rule is to compute on the
GPU. The pipeline now runs there in float64. The CPU code stays as its check: on small tables both give
the same rewired tables and the same `R`, intervals and `R(S)` to `1e-7`. The reference for `R*` stays
on the CPU, on purpose, as a separate implementation. No rule or threshold changes.

Controls (2026-12-24, code `a6e1f61`, seed 0, no weight read): all controls of §7 passed; records in
[results/genome/pilot2_step1/controls/](../../results/genome/pilot2_step1/controls/README.md).

Result (2026-12-24): **ROOM**, read by §8; [RESULT.md](../../results/genome/pilot2_step1/real/RESULT.md).
