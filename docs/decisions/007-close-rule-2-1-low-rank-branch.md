---
adr: 007
title: "Close the Rule #2.1 low-rank bilinear branch and pivot to biologically motivated grammar pilots"
status: accepted
date: 2026-12-04
deciders: [Mike]
consulted: [Zcode, Ark, Johnny, Anti]
depends_on: [ADR-004, ADR-005, ADR-006]
related: [ADR-002, ADR-003]
supersedes: []
session: "Connectome seed audit and group review (group-8d2f46fe0282), 2026-12-04"
axis: knowledge
---

## Context and Problem Statement

`Rule #2.1` (`results/genome/c6/rules/second_rule_v21/`) models held-out cell-type connectivity via an
additive degree/margin baseline (`N1`) plus a rank-1 bilinear interaction term (`u · v`, paired alongside
bilinear family predictors `BF_1..BF_4`). Across late September 2026, this model family underwent an
exhaustive confirmatory campaign using the knockout-and-regrow protocol across three biological datasets:

1. **Block A on `flyvis-65`** (ON/OFF bipolar inputs → T4/T5 motion outputs, 64 block cells, 32 present).
2. **Male CNS optic lobe arm** (55 placed types, independent left and right lobes `L` and `R`, same
   64-cell Block A mask).
3. **Block B on `flyvis-65`** (second held-out biological block).

We also deferred a potential >30-minute GPU/CPU follow-up listed in the 2026-09-30 handover
(`docs/briefs/2026-09-30-next-session-handover.md`, §4, item 4): running Block B's full registered verdict
with `λ` fixed at `1` across knockout, full, and 99 shuffle legs. Before investing further compute or
registration cycles into low-rank bilinear factorization, we need a clear decision on whether `Rule #2.1`
and its `BF_r` family warrant further work or should be closed in favor of richer biological grammars.

## Decision Drivers

- **Observed held-out knockout-and-regrow performance fails to beat `N1` and shuffles.**
- **Opportunity cost:** Keeping the low-rank bilinear branch open consumes GPU time, confirmatory
  reviews, and maintenance overhead for negligible signal.
- **Scientific goal (`idea.md`, ADR-004):** We need generative rules capable of capturing discrete
  cell-type compatibility, molecular specificity, and modular/hierarchical circuit structure — not smooth
  low-rank matrix smoothing.

## Evidence Summary (Observed & Blind-Reviewed)

All numbers below come directly from committed `RESULT.md` / `summary.json` records and their blind-review reports:

0. **C6 primary exam (`second_rule_v21_r1`, `k = 10` starts, `r = 1`) — `FAIL`:**
   - Primary C6 verdict (`results/genome/c6/rule_runs/second_rule_v21_r1/RESULT.md:3`):
     `FAIL -- copy or marginal; below threshold for this family; family fits anything` (`P1` held-out existence: rule beats `N1` at `0.3287` vs `0.3625` across 10 folds, 10/10 wins, pass; `P1` offset: rule trails `N1` at `0.4685` vs `0.4204`, fail; `rule - BF_1 = +0.00563`, `rule - BF_3 = -0.00656`).

1. **Block A on `flyvis-65` — Verdict `G` (null/chance):**
   - `N1` baseline knockout AUC: **`0.5352`** (`0.53515625`), which **exceeds** `Rule #2.1` (**`0.5327`**,
     `0.53271484375`, `p_P = 0.3288`, `λ_ko = 1.0`).
   - All four `BF_1..BF_4` predictors also trail `N1` (`0.5215`, `0.5029`, `0.5000`, `0.5010`;
     all `p_P >= 0.3837`, `n_ge = 98..99` of 99 shuffles).
   - Source: `results/genome/c6/checks/knockout_regrow/summary.json`,
     `docs/notes/2026-09-26-knockout-regrow-blind-review.md`.

2. **Male CNS (Lobes `L` and `R`, Block A) — Verdict `G in both lobes`:**
   - Lobe `L`: `Rule #2.1` AUC **`0.5020`** (`0.501953125`, `M_real = +0.0020`, `n_ge = 62/99`,
     `p_P = 0.4905`); `BF_1..BF_4` `p_P >= 0.3256` (`n_ge = 1..99`).
   - Lobe `R`: `Rule #2.1` AUC **`0.5127`** (`0.5126953125`, `M_real = +0.0205`, `n_ge = 20/99`,
     `p_P = 0.4318`); `BF_1..BF_4` `p_P >= 0.1858` (only `BF_4` reached `n_ge = 0/99`, `p_P = 0.1858`,
     far above the `0.0125` W cut and `0.10` G cut).
   - Source: `docs/notes/2026-09-27-knockout-regrow-male-cns-blind-review.md`.

3. **Block B on `flyvis-65` — Verdict `U` (failed fit at `λ = 100`, `ceiling_block = 0.7744 < 0.90`):**
   - On the actual **knockout** evaluation (which already selected `λ_ko = 1.0`), `N1` AUC **`0.5226`**
     (`0.52255639`) **beats** `Rule #2.1` (**`0.5063`**, `0.50626566`, `p_S = 0.69`, `p_P = 0.4795`).
   - Across `BF_1..BF_4`, shuffle rank tests reached `p_S = 0.02, 0.01, 0.01, 0.01` with knockout AUCs above `N1` (`BF_1 = 0.5238` at `λ_ko = 1.0`, `BF_2 = 0.5589` at `λ_ko = 1.0`, `BF_3 = 0.5589` at `λ_ko = 3.0`, `BF_4 = 0.5664` at `λ_ko = 3.0`), yet all four failed the registered permutation threshold (`p_P = 0.4040, 0.2704, 0.2698, 0.2442`, far above the `0.0125`/`0.10` W/G cuts).
   - Source: `results/genome/c6/checks/knockout_regrow_block_b/summary.json`,
     `docs/notes/2026-09-28-knockout-regrow-block-b-blind-review.md`.

4. **Block B ceiling at fixed `λ = 1` (`block_b_ceil1`, independent recomputation — NOT blind, per handover §2):**
   - Branch `(c) FF-sel on the real block`: `ceil_1 = 0.962406`, `ceil_1_float = 0.959900`, and
     `cert = 132/133 = 0.992481` against the original `ceiling_block (lambda 100) = 0.774436090225564`.
   - Recorded conclusion in the carrier: *"the U is the lambda choice; the word 'cannot' in B's
     label is wider than the measurement."* In-sample capacity on Block B is therefore a **`λ`-limit,
     not a rank-1 limit**.
   - Source: `results/genome/c6/checks/block_b_ceil1/RESULT.md` (marked `independent recomputation, not blind`
     in `docs/briefs/2026-09-30-next-session-handover.md` §2).

## Decision

**Accepted:** 2026-12-04 by `Mike` (Connectome seed group chat `#50`, following group reviews by Johnny `#28/#36/#46` and Zcode `#31/#35/#47`).

1. **Close `Rule #2.1` (rank-1 bilinear) definitively as a generative candidate for connectome wiring.**
   On every tested biological block (`flyvis-65` Block A, Male CNS Lobes `L`/`R`, and `flyvis-65`
   Block B), held-out knockout regeneration performance is indistinguishable from random guessing and
   does not even outperform the additive degree baseline `N1` on `flyvis-65` Blocks A or B.
   This separates in-sample fit capacity from out-of-sample generalization: while `block_b_ceil1` shows
   rank-1 can fit Block B in-sample once `λ = 1` (`ceil_1 = 0.962406 >= 0.90`), it still fails to
   regenerate the held-out block above `N1` (`0.5063` vs `0.5226` at `λ_ko = 1.0`, `p_P = 0.4795`).
2. **Close the broader low-rank bilinear family (`BF_1..BF_4`) operationally, and reject spending
   compute on Block B's full fixed-`λ = 1` verdict** (`docs/briefs/2026-09-30-next-session-handover.md`, §4, item 4).
   - **Recorded Scope Caveat:** Rank-1 held-out knockout regeneration closes cleanly across Block A,
     Male CNS, and Block B, whereas in-sample Block B `U` is explicitly recorded as a `λ`-limit rather
     than a rank-1 representational limit (`block_b_ceil1`, not blind). For `BF_1..BF_4`, we explicitly
     record that Block B's full verdict with `λ` fixed at `1` across all shuffles was not executed,
     Block B's original shuffle fits mostly collapsed to `λ = 100`, and `BF_3`/`BF_4` knockout fits
     ran at `λ = 3` without recorded `|u · v|` norms (`docs/briefs/2026-09-30-next-session-handover.md`
     §3). Nevertheless, because Block B's held-out knockout evaluation already ran `Rule #2.1`/`BF_1`/`BF_2`
     at `λ_ko = 1.0` with `p_P >= 0.2442` across all `BF_r` (and `p_P >= 0.1858` on Block A and Male CNS),
     re-registering a >30-minute confirmatory sweep for `BF_r` has negative expected value.
3. **Pivot grammar research under ADR-006 (Tier-1 Pilots) in the following order:**
   - **Pilot 1 — Dpr/DIP-like Molecular Adhesion Code:** discrete receptor/ligand family matching and
     layer/column specificity rules rather than dense smooth low-rank matrices.
   - **Pilot 2 — `g-network` Developmental Predictor on `flyvis`:** nonlinear developmental rule
     predicting connectivity from per-type feature codes, tested under Tier-1 dev blocks and nulls.
     *(Superseded for Pilot 2 by ADR-008 (2026-12-05).)*
   - **Pilot 3 (last) — Hierarchical Modular Grammar:** multi-level module/motif decomposition evaluated
     on fresh Tier-1 dev blocks (never reusing Block A or Block B for tuning).
4. **Decoupled Parallel Functional Track — Structural Mutants on `flyvis-65`:**
   - Do **not** wait for a generative grammar to pass C6 before measuring whether `flyvis` behavior is
     sensitive to structured wiring perturbations. Run a small graduated set (e.g. 16–24 structural
     knockout/scaling mutants at `extent = 5`) in parallel with Tier-1 grammar pilots.

### Rationale

Closing a branch whose registered outcomes read `G` (not detected) on Block A and Male CNS and `U` (cannot be separated under the registered `lambda` grid) on Block B — after failing the primary C6 exam (`FAIL -- copy or marginal; below threshold for this family; family fits anything`) — is a resource-allocation decision that prevents sunk-cost drift. Rank-1 bilinear factors cannot represent crisp all-or-none receptor compatibility, developmental compartment rules, or motif reuse without smooth averaging — which matches why `Rule #2.1` reached high in-sample fit on Block B once fixed at `lambda = 1` (`ceil_1 = 0.962406`, whereas Block A `ceiling_full` was `0.8442` and Male CNS lobes L/R were `0.5449` and `0.5732`) yet failed to predict held-out blocks above `N1`. Moving to discrete molecular-adhesion grammars and `g-network` predictors under ADR-006's fast Tier-1 cadence aligns tooling effort with biological plausibility. Meanwhile, parallel structural mutants establish the functional-response readout needed later regardless of which generative grammar wins.

## Considered Options

- **Option A:** Run Block B's full confirmatory verdict at fixed `λ = 1` first before closing `Rule #2.1`.
  Rejected: `block_b_ceil1` already establishes `ceil_1 = 0.962406` at `λ = 1` (`not blind`), and on the
  held-out Block B knockout leg `Rule #2.1` already selected `λ_ko = 1.0` yet trailed `N1` (`0.5063` vs
  `0.5226`, `p_P = 0.4795`), so another confirmatory run cannot turn held-out knockout regeneration positive.
- **Option B:** Close `Rule #2.1` cleanly, document the `BF_3`/`BF_4` `λ = 3` and Block B full-verdict
  caveats transparently, and immediately pivot compute and engineering to Pilots 1–3 + parallel
  structural mutants (Chosen).

## Consequences

- **Repository / Cleanup:** `Rule #2.1` artifacts and `knockout_regrow*` verification checks remain intact
  as reproducible historical evidence (`results/genome/c6/checks/`), while open low-rank follow-up items
  in `backlog.md` can be closed or marked won't-do under ADR-007.
- **No Unapproved Runs:** Pilot 1 and the structural-mutant protocol will undergo Tier-1 design + unit-test
  verification before requesting Mike's approval for GPU compute.

## Confirmation

1. No further low-rank `Rule #2.1` / `BF_r` sweeps are scheduled or registered unless an explicit reopen condition is met: an independent connectome dataset (not burned dev blocks `Block A`/`Block B`) or a pre-registered mechanism variant demonstrates out-of-sample knockout regeneration above both `N1` and degree-preserving shuffles under ADR-006 Tier-2 confirmation rules.
2. Next Tier-1 grammar deliverable is the Pilot 1 (Dpr/DIP molecular adhesion) prototype with its three
   mandatory ADR-006 Tier-1 controls.
3. Next functional deliverable is the `flyvis-65` (`extent = 5`) structural-mutant design specification.
