---
adr: 006
title: "Adopt a two-tier experimental rigor policy separating exploratory pilots from confirmatory verdicts"
status: accepted
date: 2026-12-04
deciders: [Mike]
consulted: [Zcode, Ark, Johnny, Anti]
informed: []
depends_on: [ADR-004, ADR-005]
related: [ADR-002, ADR-003, ADR-007]
supersedes: []
session: "Connectome seed group review (group-8d2f46fe0282), 2026-12-04"
axis: honesty
---

## Context and Problem Statement

Up to late September 2026, the repository applied a single confirmatory engineering standard to every
experiment on the grammar track (`Rule #2.1` and its knockout-and-regrow variants): multi-thousand-line
single-purpose scripts, multi-round registration revisions (up to rev 1.7.3), SHA-256 file pinning
across auxiliary documentation, and bespoke independent-reimplementation blind reviews before even an
exploratory signal had been observed.

That discipline successfully protected confirmatory claims against subtle defects (leakage,
degenerate shuffles, state-check bugs, post-hoc threshold drift). However, when applied indiscriminately
to speculative hypothesis generation, it created severe latency: across roughly 18 days of active
development (`181` tracked `.md` files totaling `59,985` lines and `177` tracked `.py` files totaling
`64,130` lines at `19840f4`), only a single mathematical family (`Rule #2.1`, low-rank bilinear
factorization) was tested on connectome regeneration. Generating one exploratory test required
disproportionate overhead, stalling scientific iteration.

## Decision Drivers

- **Confirmatory trust requires full registration and auditability (ADR-003, ADR-005).** Publication
  claims and biological verdicts cannot rely on unverified scripts, silent edits, or post-hoc thresholds.
- **Hypothesis search requires fast, cheap falsification.** Exploratory pilots need quick turnarounds
  so unproductive families can be eliminated within hours or days rather than weeks.
- **Repeated peeking at sealed biological blocks invalidates held-out inference (Zcode).** If fast
  Tier-1 pilots iterate repeatedly on the same biological target blocks used for confirmatory evaluation,
  Tier 1 becomes an indirect optimizer over the confirmatory test set.
- **Every experiment must remain tied to the forward question (ADR-005).** Speed cannot become a license
  for aimless metrics without a clear question.

## Decision

**Accepted:** 2026-12-04 by `Mike` (Connectome seed group chat `#50`, following group reviews by Johnny `#28/#36/#46` and Zcode `#31/#35/#47`). *(Provenance note: ADR-006/ROADMAP documentation first landed in `5a2aa72` before `dpr_dip_solver.py`, `build_mutants.py`, and `guarded_eval_no_mutation` were added in `2cc4c6c`.)*

**Separate experimental work into two explicit tiers — Tier 1 (Exploratory Pilots) and Tier 2
(Confirmatory / Publication-Grade) — with strict separation of budgets, review depth, and test blocks.**

### 1. Tier 1 — Exploratory Pilots (Fast Falsification)

- **Purpose:** Quickly test whether a candidate generative rule, representation, or developmental
  mechanism shows any genuine non-trivial predictive or generative signal above degree/additive baselines.
- **Scope and Cap:** 0.5–2 days of engineering effort; modular library code rather than bespoke multi-thousand-line
  monoliths; 1–2 page pilot outcome note instead of a multi-round specification.
- **Review Process:** **0–1 lightweight review round** before running, focused exclusively on data leakage,
  baseline soundness, and alignment with ADR-005.
- **Mandatory Controls (Non-Negotiable Minimal Set):**
  1. **Positive synthetic control:** verify the implementation recovers a known planted signal generated
     by its own mechanism class.
  2. **Degree / additive + shuffle null:** compare against the additive/degree baseline (`N1`) and
     edge/type-preserving shuffled banks (`sh:*`).
  3. **Automated leakage unit test:** assert bitwise invariance of held-out training inputs under
     arbitrary mutations to the held-out target block (both empty and adversarially filled).
- **Admission Rule (ADR-005):** Every Tier-1 pilot proposal must state in one sentence which concrete
  number on the forward path ("make an elephant out of a fly") it closes, falsifies, or unlocks.
- **Hold-Out Block Discipline:** Tier-1 pilots run **only** on synthetic planted worlds and designated
  **Tier-1 dev/exploratory blocks**. Tier-1 pilots must **not** tune hyperparameters, iterate architectures,
  or peak repeatedly against **sealed Tier-2 biological blocks**.
- **Publication Constraint:** Tier-1 numbers are internal screening signals and may never be reported as
  confirmatory biological verdicts without promotion to Tier 2.

### 2. Tier 2 — Confirmatory / Publication-Grade

- **Entry Gate (Explicit Promotion Rule):** Every Tier-1 pilot note must declare **before running**:
  1. **One primary numeric metric** (e.g., held-out dev-block AUC or log-loss margin over `N1`);
  2. **One pre-specified pass/fail threshold** that must be cleared alongside the three mandatory minimal
     controls (positive synthetic recovery, `N1` + shuffle null beat, and passing leakage unit test);
  3. **The decider** (`Mike`, reviewing the 1–2 page Tier-1 outcome note in `0–1` review round).
  A candidate failing to clear its pre-declared metric within the `0.5–2` day cap is closed without
  `rev 1.7.3` iteration.
- **Requirements:** Full preregistration committed before seeing sealed-block data, biologically named
  **sealed Tier-2 blocks** disjoint from Tier-1 dev blocks (per the Block Registry below), SHA-256 pinning
  of the immutable evaluation harness and data manifests, blind threshold authoring where post-numeric
  rules are required (ADR-003), and independent recomputation / blind review prior to acceptance.

### 3. Block Registry: Tier-1 Dev vs. Sealed Tier-2

| block role | identifier / path | LF sha256 (16-hex prefix) | biological basis & status |
|---|---|---|---|
| `Tier-1 dev (reclassified, burned)` | `flyvis-65 Block A` (`results/genome/c6/checks/knockout_regrow/summary.json`) | `1337c57728bb54ed` | ON/OFF bipolar → T4/T5 motion pathway (`32` present / `64` total cells); touched over 18 days of Rule #2.1 runs — now dev-only. |
| `Tier-1 dev (reclassified, burned)` | `flyvis-65 Block B` (`results/genome/c6/checks/knockout_regrow_block_b/summary.json`) | `a43e0319bf040d42` | Second public flyvis-65 block (`19` present / `40` total cells); touched in Rule #2.1 and `block_b_ceil1` — now dev-only. |
| `Historical confirmatory (unsealed)` | `Male CNS Block A, Lobe L` (`male_cns_L_blockA.sealed.csv`) | `eb611f6805484c4f` | Unsealed on 2026-09-27 (`results/genome/c6/checks/knockout_regrow_male_cns/summary.json`); cannot serve as a fresh sealed block. |
| `Historical confirmatory (unsealed)` | `Male CNS Block A, Lobe R` (`male_cns_R_blockA.sealed.csv`) | `c53a44670b784f7a` | Unsealed on 2026-09-27 (`results/genome/c6/checks/knockout_regrow_male_cns/summary.json`); cannot serve as a fresh sealed block. |
| `Tier-2 sealed (T2-1: medulla_to_tmy)` | `results/genome/tier2_blocks_registry.json#T2-1` (`{Mi1,Mi4,Mi9,Mi10,Mi12,Mi13,C2,C3} x {TmY3,TmY4,TmY5a,TmY9,TmY10,TmY13,TmY14,TmY15,TmY18}`, `22` present / `72` total cells) | `2cacb36d2a2056c0` (per-block canonical JSON) | Medulla/centrifugal interneurons projecting to lobula/LP transmedullary Y-cells; disjoint `(src, tar)` pair set from Block A/B (`0` pair overlap) and pinned before Pilot 1. |
| `Tier-2 sealed (T2-2: chromatic_tm5_tm20)` | `results/genome/tier2_blocks_registry.json#T2-2` (`{R7,R8,L3,Mi4,Mi9,Tm1,Tm2,Tm3} x {Tm5Y,Tm5a,Tm5b,Tm5c,Tm20,Tm16,Tm28}`, `23` present / `56` total cells) | `20ad5cfd46dceeaa` (per-block canonical JSON) | Inner-photoreceptor (R7/R8) and L3/medulla chromatic/transmedullary pathway; disjoint `(src, tar)` pair set from Block A/B/T2-1 (`0` pair overlap) and pinned before Pilot 1. |

*Registry integrity, provenance, and sealing scope:* `results/genome/tier2_blocks_registry.json` whole-file LF sha256 = `fc9f925b274a2533df1fbd6c4400af488b8c0573b6191cba7be0895ed543718b` (per-block hashes above are canonical JSON `sort_keys=True, separators=(',', ':')` over each entry under `tier2_sealed_blocks`; full selection rule, prior knowledge seen, and citation audit in `docs/notes/2026-12-04-tier2-blocks-provenance.md`). Here `n_cells = n_sources * n_targets` is the full binary existence-classification grid (present + absent pairs in `fib25-fib19_v2.2.json`). **Disjoint** strictly means **`(src, tar)` cell-pair disjointness**: per-type overlap across pathways (`6` shared types between `T2-2` and full `Block B`: `L3, Mi4, Mi9, Tm1, Tm2, Tm3`; plus medulla sources in `T2-1`) is biologically expected and required so endpoint degrees remain observable under knockout (`results/genome/tier2_blocks_registry.json`, `_meta.policy`). Because `results/genome/bank/type_pairs.csv` is tracked in git on `flyvis-65` (unlike the external Male CNS files), Tier-2 sealing here is **procedural and code-enforced**: Tier-1 training masks MUST exclude **both** dev and sealed Tier-2 cells (`mask_train = all - dev - T2-1 - T2-2`), verified programmatically on both training and evaluation cell sets (`assert_not_sealed_tier2`).

**Falsifier:** If no fresh sealed Tier-2 rows appear in the table above before Pilot 1 evaluates any
real connectome block, Tier-2 promotion is blocked by definition.

### 4. Principles for Future Benchmark Revision (`C6 v2`)

`C6 v1` (`results/genome/c6/harness.py`) remains immutable for reproducibility of existing records. Any
successor benchmark (`C6 v2`) introduced alongside Tier-2 grammar evaluations will enforce:

1. **Formatted-source description length:** charge `lzma` compression over canonically formatted AST/source
   (e.g., normalized formatting) rather than raw whitespace-compressed source bytes, preventing
   code-golfing from distorting Minimum Description Length (`DL`) comparisons.
2. **Block-scaled regularization grid:** scale fit regularization (`lambda`) to the block size and residual
   magnitude rather than reusing an unscaled fixed `lambda` grid on small blocks (the mechanism behind Block B's
   `lambda = 100` collapse documented in `results/genome/c6/harness.py:535` and
   `docs/plans/2026-09-28-block-b-fit-diagnostic.md:169-171`).
3. **Partitioned biological blocks:** explicitly separate **Tier-1 dev blocks** (for rapid rule design
   and ablation) from **sealed Tier-2 blocks** chosen on anatomical/developmental criteria before
   any rule is evaluated on them.

### Rationale

Splitting exploration from confirmation resolves the false dilemma between scientific rigor and research
velocity. Requiring rev 1.7.3 rigor at hypothesis birth wastes effort proving a flawed guess with
cryptographic certainty; dropping rigor altogether invites self-deception and leakage. Enforcing minimal
automated leakage + synthetic + null controls on dev blocks catches broken hypotheses in hours while
preserving untouched sealed biological blocks for genuine confirmatory tests.

## Considered Options

- **Option A (Status quo — single confirmatory tier for all work):** High safety, prohibitive latency;
  already produced an 18-day bottleneck with only one rule family tested.
- **Option B (Ad-hoc unstandardized prototyping without controls):** Fast initially, high risk of data
  leakage and false positives propagating into long GPU campaigns.
- **Option C (Two-tier rigor with disjoint dev vs. sealed Tier-2 blocks — Chosen):** Captures fast
  iteration with hard leakage/null guardrails in Tier 1 while keeping Tier-2 evidence publication-grade.

## Consequences

- **Positive:** Unblocks parallel Tier-1 pilots (e.g., molecular adhesion grammars, developmental neural
  predictors, modular hierarchical grammars) within 0.5–2 day cycles.
- **Positive:** Eliminates multi-round pre-pilot bureaucracy without relaxing leakage or null-model hygiene.
- **Negative / Discipline Cost:** Requires maintaining clean registry separation between Tier-1 dev blocks
  and sealed Tier-2 blocks so confirmatory blocks are never burned during exploratory tuning.

## Confirmation

1. Subsequent Tier-1 pilots reference this ADR, stay within the 1–2 page note + modular test budget,
   and include the three mandatory minimal controls (positive synthetic, baseline/shuffle null, leakage).
2. Any candidate promoted to Tier 2 names disjoint sealed biological blocks not previously touched by
   Tier-1 development runs.
