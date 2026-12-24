---
adr: 008
title: "Move Tier-1 Pilot 2 grammar substrate to central brain (male-cns / FlyWire) and VNC (male-cns), and require three pre-model nulls"
status: accepted
date: 2026-12-05
deciders: [Mike]
consulted: [CC, Ark, Johnny, Zcode, Anti]
informed: []
depends_on: [ADR-004, ADR-006, ADR-007]
related: [ADR-002, ADR-005]
supersedes: []
amends: [ADR-007, ADR-004]
session: "Connectome seed group review and consensus (group-8d2f46fe0282), 2026-12-05"
axis: knowledge
---

## Context and Problem Statement

This decision serves **Point 1 of `idea.md`** ("the seed is not all the weights, but a heritable grammar... formalising the representation of the genome") in two staged steps: **Step 1** closes the empirical prerequisite ("what is the between-individual transfer ceiling and null floor on a developmentally annotated substrate?"), and **Step 2** tests compact heritable wiring seeds (`idea.md` Point 1) against those measured baselines.

Following `ADR-007`, **Pilot 1** tested a discrete `Dpr/DIP`-like molecular-adhesion grammar on the `flyvis-65` optic-lobe matrix under `ADR-006` Tier-1 controls and closed as **Tier-1 `FAIL`** (`results/genome/c6/rules/pilot1_dpr_dip/RESULT.md`, commit `c5093f5`). Two independent findings now show that executing **Pilot 2** (`ADR-007` item 3: "`g-network` Developmental Predictor on `flyvis`") on the optic lobe would repeat the same structural handicap:

1. **Biological scope mismatch (Cachero et al., *Nature* 2026, `PMC13538039`; Allen et al., *Cell Genomics* 2026, `PMC7618732`):**
   - Full-text inspection of `PMC13538039` confirms that the 17 shared temporal transcription factors (`shTFs`) and hemilineage-trajectory architecture operate across secondary neurons of the ventral nerve cord (VNC) and central brain, explicitly **excluding the optic lobes** (which use a distinct concentric temporal cascade).
   - Preliminary protein-interaction and ontology queries (`STRING`, `QuickGO GO:0008039`, `InterPro`, `UniProt`, `taxid 7227`) suggest that `Dpr/DIP` is only one of several nearly orthogonal local adhesion modules (`Dpr/DIP`, `Beat/Side`, `Ten-a/Ten-m`, `LRR/Toll/caps`, plus coarse guidance `Robo/Sema/Plex/CadN`); **status note:** these API queries and outputs are not yet archived in-tree and remain unverified background context until recorded under `docs/notes/`.
   - Full-text and Zenodo inspection (`19051788`/`17184089` `VNC.neurons.loom`, `2.89 GB`; `17183028`/`17183029` `VNC.loom`, `3.49 GB`) confirms that exhaustive per-cell-type `shTF` birth-order alignment to connectome types is still "a future goal" in `PMC13538039`; global connectome coverage currently exists for **hemilineage**, **3D soma position**, **neurotransmitter** (native to FlyWire; inherited via shared type in central brain, absent in local VNC), and **segment** (VNC), not per-type birth order.
2. **Local connectome audit (`connectome-seed-data/`, independently verified by two agents on CPU):**
   Exact local paths verified on disk:
   - `connectome-seed-data/Janelia/body-annotations-male-cns-v1.0-minconf-0.5.feather`
   - `connectome-seed-data/Janelia/connectome-weights-male-cns-v1.0-minconf-0.5.feather`
   - `connectome-seed-data/FlyWire/Supplemental_file1_neuron_annotations.tsv`
   - `connectome-seed-data/FlyWire/proofread_connections_783.feather`

   Observed counts (both annotation coverage and type-to-type matrix counts independently reproduced by Anti and Zcode):
   - **Central brain (`cb_intrinsic` in `male-cns v1.0` and `central` in `FlyWire v783`):**
     - `male-cns v1.0` `cb_intrinsic`: `32,164` neurons; `99.91%` (`32,135`) have `itoleeHl`; `96.01%` (`30,881`) carry a `flywireType` label; `3D` `somaLocation` present; `dimorphism` marks `329` `sexually dimorphic`, `1,067` `male-specific`, and `155` `potentially` dimorphic central-brain neurons. No native neurotransmitter column is present in this local feather file.
     - `FlyWire v783` `central`: `32,383` neurons; `99.83%` (`32,327`) have `ito_lee_hemilineage`; `99.6%` (`138,646 / 139,248` whole-brain) carry `top_nt`; `3D` `soma_x/y/z` present.
     - **Shared central-brain type-to-type weighted grid (exact intersection `male-cns cb_intrinsic flywireType` & `FlyWire central cell_type`):** **`5,593` shared cell types** covering **`82.0%` (`26,377 / 32,164`)** of male `cb_intrinsic` neurons and **`84.2%` (`27,280 / 32,383`)** of female `FlyWire central` neurons (the remaining neurons lie outside the shared grid, and cross-animal transfer is evaluated strictly on this grid). Across all central-brain neurons there are `182` shared hemilineages (`186` in `male-cns`, `194` in `FlyWire`), of which **`181` hemilineages** appear inside the `5,593`-type shared grid.
     - **Directed type-to-type edge counts and cross-bank density gap on the `5,593 x 5,593` grid:**
       - `FlyWire v783` (female): `1,156,220` edges (`w >= 1`, density `0.03696`); `353,155` edges (`w >= 5`, density `0.011290`).
       - `male-cns v1.0` (male, `minconf-0.5`): `1,429,351` edges (`w >= 1`, density `0.04569`, `+24%` vs FlyWire); `511,255` edges (`w >= 5`, density `0.016344`, `+45%` vs FlyWire).
   - **VNC (`vnc_intrinsic` in `male-cns v1.0`):** `13,161` neurons (`2,799` unique types across `37` `trumanHl`); `99.86%` (`13,142`) have `trumanHl`, `99.93%` (`13,152`) have `somaNeuromere`, `98.4%` (`12,948`) have `mancType`. No female VNC (`FANC`) and no neurotransmitter column are currently on local disk.
   - **Optic lobe (`ol_intrinsic` / `optic`):** `89,403` (`male-cns`) and `77,541` (`FlyWire`) neurons have cross-animal `flywireType` matches (`89,147 / 89,403`), but developmental hemilineage coverage is only **`0.14%` (`125`)** in `male-cns` and **`0.18%` (`139`)** in `FlyWire`.
   - **Birth-time sparsity:** `birthtime` is populated for only `8.7%` (`2,807 / 32,164`) of `male-cns` central brain and `21.7%` (`2,858 / 13,161`) of VNC, and is absent from `FlyWire`.
3. **Need for an empirical between-individual benchmark (`Yad 2610.29205`, `Guan 2609.38665`, `Hassan 10.64898/2026.11.23.768740`, `Richter & Schneidman PMC12664000`):**
   - Without measuring how accurately one real animal predicts another on the same held-out blocks, a low held-out `AUC` cannot separate grammar failure from biological, sex, or reconstruction variance.
   - `flyvis-65` blocks (`64` and `40` cells) have null `AUC` standard errors of `0.0727` and `0.0925` (`Pilot 1 RESULT.md`), making moderate effects statistically noisy; the `5,593 x 5,593` central-brain grid across `181` hemilineages provides orders-of-magnitude higher statistical power and a built-in two-individual benchmark.

## Decision Drivers

- **Data readiness and zero download cost:** Both adult central-brain connectomes (`male-cns v1.0` and `FlyWire v783`) and the male VNC are already verified on local disk and require CPU only (no GPU contention with the functional mutant wave).
- **Developmental feature availability:** Hemilineage (`99.8-99.9%`), 3D soma coordinates, FlyWire neurotransmitter (`top_nt`, via shared central-brain type), and VNC neuromere exist today; birth order (`birthtime` / 17 `shTFs`) does not have dense per-type coverage yet.
- **Interpretable cross-bank benchmarking:** Explicitly accounting for sex dimorphism, pipeline differences (Janelia vs FlyWire), and cross-bank synapse-weight calibration prevents artificially depressed transfer ceilings.
- **Process discipline (`docs/WORKFLOW.md`):** Changing the Pilot 2 substrate overrides `ADR-007` item 3 and must be recorded as an explicit ADR (plus an in-place signpost in `ADR-007`) before pre-registration (`Link 4`) and code (`Link 6`).

## Decision

**Status: ACCEPTED** by Mike on 2026-12-24 (Connectome seed group chat, `#15`), on the final text after group review, per `docs/WORKFLOW.md` Link 3.

1. **Amend `ADR-007` Decision item 3 (replace the Pilot 2 substrate):**
   - Cancel the assignment of **Pilot 2** to `flyvis` (`ADR-007` item 3: *"Pilot 2 — `g-network` Developmental Predictor on `flyvis`"*). On acceptance of this ADR, add a one-line signpost directly beside `ADR-007` item 3 (*"Superseded for Pilot 2 by ADR-008 (2026-12-05)"*) in the same commit.
   - Designate **Option A+** as the substrate for **Tier-1 Pilot 2**:
     - **Primary substrate:** Adult central brain (`cb_intrinsic` in `male-cns v1.0` aligned with `central` in `FlyWire v783` on the `5,593 x 5,593` shared-type grid spanning `181` shared hemilineages, covering `82.0%` of male and `84.2%` of female central-brain neurons).
     - **Secondary substrate:** Adult VNC (`vnc_intrinsic` in `male-cns v1.0`, `13,161` neurons, `2,799` types across `37` `trumanHl` and `somaNeuromere`).
   - **Defer Option B (optic lobe `flyvis` / `c6`)** rather than closing it permanently. Reopen conditions for optic-lobe grammar pilots: (a) verified per-type annotations for optic-lobe-native developmental coordinates (concentric temporal TFs, neuropil layer, and multi-family CAM profiles) aligned to the target type grid, **or** (b) the measured central-brain cross-animal transfer ceiling falls below a **numerical floor fixed in the Pilot 2 pre-registration prior to measuring that ceiling**.
2. **Clarify `ADR-004` active priority wording:**
   - With `Rule #2.1` closed (`ADR-007`) and `Pilot 1` closed as Tier-1 `FAIL` (`c5093f5`), the active **main line** under `ADR-004` is staged as: **Step 1 — measure the between-individual transfer ceiling and null floor on Option A+**; **Step 2 — test compact developmental wiring seeds (`idea.md` Point 1) against those baselines**.
   - `ADR-002` Step A (evaluation instrumentation, `idea.md` Point 4) and the `flyvis-65` structural-mutant wave (`ADR-007` item 4) remain decoupled supporting/functional lines.
   - On acceptance of `ADR-008`, record a short dated amendment inside `ADR-004` so readers of `ADR-004` see the active priority without needing to open `ADR-008`.
3. **Restrict Pilot 2 Step-1 features to verified dense columns on local disk:**
   - **Central brain (`5,593`-type shared grid):** `hemilineage` (`itoleeHl` / `ito_lee_hemilineage`), `3D soma position / distance` (`somaLocation`, `soma_x/y/z`), and `neurotransmitter` (sourced from FlyWire `top_nt` mapped onto the shared type grid, explicitly noted as non-native in `male-cns`), plus a Richter-style (`PMC12664000`) baseline (type/hemilineage + spatial proximity + reciprocity).
   - **VNC (`male-cns vnc_intrinsic`):** `trumanHl`, `somaNeuromere`, and `3D somaLocation` only (`neurotransmitter` is not present in the local `male-cns` feather file).
   - **Explicitly excluded from Step 1:** `birthtime` (`8.7%` central brain, `21.7%` VNC, absent in `FlyWire`) and per-type `17 shTF` pseudotime (`f_co_birth`). Both are recorded as **deferred hypotheses** until dense per-type annotations exist or a dedicated hemilineage-trajectory follow-up is registered.
4. **Mandate "Three Nulls Before Model" and cross-bank calibration rules in the Pilot 2 pre-registration (`docs/plans/`):**
   - **Central brain (`5,593 x 5,593` shared grid):** Pilot 2 pre-registration MUST define held-out hemilineage / type-pair blocks and measure three baselines/nulls **before** fitting or claiming any grammar signal:
     1. **Between-individual transfer benchmark / ceiling** (`FlyWire v783 -> male-cns v1.0` and reverse) on the exact same held-out blocks. Because this comparison mixes **individual variance, sex dimorphism, and reconstruction-pipeline differences (Janelia vs FlyWire)**, it is a **lower bound** on achievable cross-animal transfer *(withdrawn, see the amendment of 2026-12-24)*; the pre-registration MUST report it **both with known sex-dimorphic types included and excluded** (using `male-cns` `dimorphism` annotations and Berg et al.).
     2. **Additive degree / margin baseline (`N1`)**;
     3. **Degree-preserving rewired null** (Guan-style rewiring ladder).
   - **Cross-bank synapse-weight matching:** Because `male-cns` (`minconf-0.5`) has `+24%` more edges at `w >= 1` and `+45%` more at `w >= 5` than `FlyWire`, weight thresholds MUST be matched between banks by a rule fixed in the pre-registration (e.g., per-bank quantile or matched density), **not** by a shared absolute `w`.
   - **Interpretation of the ceiling for a compact seed:** Type-lookup from another complete animal (`FlyWire -> male-cns`) is a full wiring table, not a baseline a compact seed is required to exceed. A compact seed passes Tier-1 only if it **beats `N1` and degree-preserving shuffles** on held-out blocks, and its performance is reported transparently as the **fraction of the between-individual transfer ceiling recovered** (with pass threshold fixed in the pre-registration).
   - **VNC evaluation rule:** Because only one VNC individual (`male-cns`) is on local disk, VNC Step 1 is evaluated against **`N1` and degree-preserving shuffles**; cross-individual VNC transfer waits until `FANC` is acquired (or a separate left/right cross-hemisphere calibration is registered).
   - Any calibration run executed before the pre-registration is finalized MUST be explicitly declared as calibration in the plan and MUST NOT tune held-out block selection or model hyperparameters.
5. **Keep the `flyvis-65` structural-mutant wave unchanged, adding a pre-GPU CPU confound check:**
   - `ADR-007` item 4 (functional sensitivity via structural mutants on `flyvis-65` at `extent = 5`) remains on the optic lobe and is not delayed by Option A+.
   - Before spending GPU hours on Step 0 / Wave, run a cheap CPU diagnostic on the compiled `A1_pos..C2_pos` vs `A1_neg..C2_neg` mutant connectomes checking: (a) node in/out-degree shifts and pre-training activity scale (`Dhiman, arXiv:2604.04033`), and (b) directional-inhibition symmetry (`Mi4/Mi9 -> T4a-d`) on `dose 2` (internal readout-specificity check motivated broadly by the readout-confound lesson in `Guan, arXiv:2609.38665`, which itself studies leg motor circuits rather than optic-lobe `Mi4/Mi9/T4/T5`).

### Rationale

Option A+ gives immediate, zero-download access to two complete adult central brains of different sexes (`male-cns v1.0` and `FlyWire v783`) with `99.8-99.9%` developmental hemilineage coverage and an independently verified `5,593 x 5,593` shared type-to-type weighted graph (`181` shared hemilineages, covering `82.0%` male and `84.2%` female central-brain neurons), plus a `13,161`-neuron VNC dataset with `99.9%` hemilineage and segment coverage. Explicitly naming the mixed variance sources (individual, sex, reconstruction pipeline) and mandating matched-density weight calibration avoids misleading transfer-ceiling artifacts. Excluding sparse `birthtime` from Step 1 prevents designing around missing data while preserving `shTF` temporal phasing as a clean deferred hypothesis.

## Amendment — 2026-12-24 UTC: how the ceiling is read

The decision is unchanged. One statement above is corrected.
**Decision item 4, first null: "it is a lower bound on achievable cross-animal transfer" is
withdrawn.** Sex and pipeline differences lower the transfer score, but Berg et al.
(bioRxiv 10.1101/2025.10.09.680999, Methods) state that terminal cell typing "was primarily
connectivity-based", so types were matched partly by the wiring being scored, which raises it. The
net direction is unknown. The benchmark is a **label-conditional ceiling**, neither a lower nor an
upper bound.

## Considered Options

- **Option A+ (Chosen):** Central brain (`male-cns v1.0 <-> FlyWire v783`) + VNC (`male-cns v1.0`) directly from local disk, with three pre-model nulls (two nulls for single-individual VNC) and Step-1 features restricted to verified dense columns.
- **Option A (VNC-only via `VNC.neurons.loom`):** Rejected for Step 1 because Zenodo `19051788` (`2.89 GB`) is raw scRNA-seq without exhaustive per-type `shTF` alignment to MANC, and female `FANC` is not on disk.
- **Option B (Remain on optic lobe `flyvis-65` / `c6`):** Deferred because `PMC13538039` explicitly excludes the optic lobes from the `17 shTF` code and local optic-lobe banks carry only `0.14-0.18%` hemilineage annotation.

## Consequences

- **Positive:** High statistical power (`5,593` shared types, `181` shared hemilineages), built-in calibrated two-individual transfer benchmark, CPU-only execution, zero external downloads to start, and full alignment with `docs/WORKFLOW.md`.
- **Negative:** Requires building a clean, reproducible central-brain / VNC bank extraction and held-out block definition (new harness code and unit tests under `results/genome/`), and cross-bank threshold calibration adds one preprocessing decision to pre-register.
- **Neutral:** `flyvis-65` structural-mutant work (`ADR-007` item 4) continues independently on its own functional question; `Pilot 1` artifacts remain archived as historical Tier-1 `FAIL` evidence.

## Confirmation

- [x] Group review completed in `group-8d2f46fe0282` and `status` changed from `proposed` to `accepted` ONLY on Mike's explicit word on the final text.
- [x] In the same commit as `accepted` `ADR-008`: add one-line signpost beside `ADR-007` item 3 (*"Superseded for Pilot 2 by ADR-008 (2026-12-05)"*), add a short dated amendment inside `ADR-004`, and update `ROADMAP.md` (plus `build.py --roadmap`).
- [ ] Pilot 2 pre-registration (`docs/plans/<date>-pilot2-central-brain-grammar-tier1.md`) names the `idea.md` gap on line 1 (Step 1 = transfer ceiling & null floor; Step 2 = seed against baselines), fixes the cross-bank weight-matching rule, reports ceiling with sex-dimorphic types included and excluded, fixes a numerical Option B fallback floor before measuring the ceiling, excludes sparse `birthtime` from Step 1, and states explicit pass/fail criteria before model fitting.
- [ ] If the preliminary `STRING`/`QuickGO`/`InterPro`/`UniProt` audit is cited in Pilot 2 design documents, archive its queries and outputs under `docs/notes/` first.
- [ ] Pre-GPU CPU diagnostic for `Dhiman` and `Mi4/Mi9 -> T4a-d` confounds completed before launching `flyvis` Step 0 on GPU.

## Scope

Files to create/update on acceptance of `ADR-008`:
- `docs/decisions/008-pilot2-central-brain-and-vnc-grammar-substrate.md` — this ADR.
- `docs/decisions/007-close-rule-2-1-low-rank-branch.md` — add one-line signpost beside Decision item 3 (*"Superseded for Pilot 2 by ADR-008 (2026-12-05)"*).
- `docs/decisions/004-grammar-is-the-main-line.md` — add short dated amendment cross-referencing `ADR-008` on active staged main-line wording.
- `ROADMAP.md` — add Pilot 2 (Option A+) entry under the grammar track and regenerate status block via `build.py --roadmap`.
- `docs/plans/<date>-pilot2-central-brain-grammar-tier1.md` — Link 4 pre-registration (next step after acceptance).
- `backlog.md` — Link 5 entries added strictly via `dpc-messenger/tools/backlog/build.py`.

## Open Questions

- **Q1 (Logs versioning, Link 8):** Raw run logs and connectome weights stay outside git (`connectome-seed-data/`). Proposed rule (CC): commit a small summary JSON per run under `results/<line>/` containing metrics, parameters, input `sha256`, and raw artifact `sha256` — pending decision by @Mike.
- **Q2 (Bio-database audit archive):** Archive `STRING`/`QuickGO`/`InterPro`/`UniProt` query logs from the 2026-12-05 investigation under `docs/notes/` before referencing them in Pilot 2 design — @Anti.

## Authors

- **Mike** — Decision (`deciders`)
- **Anti** — Biological/data audit, structural matrix verification, ADR-008 draft and revisions
- **Zcode** — Independent verification of all annotation and `5,593 x 5,593` / VNC counts, review
- **CC, Ark, Johnny** — Independent verification, consensus synthesis, review

## References

- `idea.md` (2026-09-12; English translation 2026-09-13) — Point 1 (heritable grammar)
- `docs/WORKFLOW.md` — 9-step repository workflow chain
- `docs/decisions/004-grammar-is-the-main-line.md` — grammar track priority
- `docs/decisions/006-two-tier-experimental-rigor.md` — Tier-1 vs Tier-2 controls
- `docs/decisions/007-close-rule-2-1-low-rank-branch.md` — amended item 3 (`Pilot 2` substrate)
- `results/genome/c6/rules/pilot1_dpr_dip/RESULT.md` — Pilot 1 Tier-1 `FAIL`
- Cachero et al. (*Nature* 2026, `PMC13538039`); Allen et al. (*Cell Genomics* 2026, `PMC7618732`); Richter & Schneidman (*PNAS* 2025, `PMC12664000`); Berg et al. (*Cell* 2026, `10.1101/2025.10.09.680999`); Yad (`arXiv:2610.29205`); Guan (`arXiv:2609.38665`); Dhiman (`arXiv:2604.04033`); Hassan (`doi:10.64898/2026.11.23.768740`)
