# Tier-1 Exploratory Pilot 1: Discrete Dpr/DIP Molecular Adhesion Code

**Status:** Tier-1 Design Note (ADR-006 compliant: 0.5–2 day engineering budget, `0–1` lightweight review round; revised after Zcode `#31` and Johnny `#28`/`#36` reviews; **no real-bank fits executed**).
**Depends on:** `ADR-005`, `ADR-006`, `ADR-007`, `results/genome/tier2_blocks_registry.json`, `docs/notes/2026-12-04-tier2-blocks-provenance.md`.

## 1. ADR-005 Admission Sentence

Tests whether a discrete combinatorial lock-and-key molecular adhesion grammar (inspired by *Drosophila* Dpr/DIP immunoglobulin superfamily interactions) regenerates held-out biological connectivity blocks where continuous rank-1 bilinear factorization (`Rule #2.1`) failed — answering whether discrete receptor/ligand tagging is a viable primitive for the `idea.md` heritable genome.

## 2. Motivation Beyond Rank-1 (`Rule #2.1`)

`ADR-007` proposes closing `Rule #2.1` because smooth rank-1 matrices (`u · v` on top of `N1`) either overfit in-sample (`ceil_1 = 0.9624` on Block B at `lambda = 1`) or fail held-out knockout regeneration (`Block A`: `Rule #2.1` AUC `0.5327` < `N1` `0.5352`; `Block B`: `0.5063` < `N1` `0.5226`). Biological synapse specificity in the optic lobe uses discrete cell-surface label families (Dpr/DIP, Beat/Side) that produce crisp sub-block compatibility rather than smooth scalar inner products.

## 3. Candidate Generative Rule (Lock-and-Key Adhesion)

Over the additive degree/margin baseline `N1` fitted strictly on the **dev-and-Tier-2-masked training view** (`mask_train = all - dev_block - T2-1 - T2-2`):

1. Assign each cell type $i \in \{0, \dots, 64\}$:
   - a sparse binary presynaptic adhesion tag vector $r_i \in \{0, 1\}^K$, and
   - a sparse binary postsynaptic compatibility vector $l_i \in \{0, 1\}^K$.
2. Small dictionary size $K \in \{4, 6, 8\}$ (tuned only on synthetic worlds / Tier-1 dev blocks; cardinality per type capped at $m \le 2$ active tags so code length remains compact and modular).
3. Interaction logit on cell $(s, t)$:
   $$\Delta \text{logit}(s, t) = \sum_{k=1}^{K} w_k \, r_{s, k} \, l_{t, k}$$
   with non-negative adhesion match weights $w \in \mathbb{R}_{\ge 0}^K$ (`nonnegative_w=True` by default, matching attractive Dpr/DIP specificity and avoiding sign-flipped local minima on multi-tag optimization). No continuous per-type unconstrained rank-$r$ embeddings beyond the discrete codebook $(r, l, w)$.
4. **Fitting:** Spectral SVD initialization + greedy coordinate ascent over $(r, l)$ jointly optimizing ridge-regularized binary cross-entropy on `mask_train` only (`dpr_dip_solver.py`).

## 4. Hold-Out Block Discipline (`ADR-006` §3 — Hard `T2-1`/`T2-2` Exclusion)

- **Procedural Sealing Caveat (`flyvis-65`):** Because `results/genome/bank/type_pairs.csv` is tracked in git (unlike the external Male CNS files), `T2-1` and `T2-2` sealing is procedural + code-enforced (`docs/notes/2026-12-04-tier2-blocks-provenance.md`).
- **Mandatory Training Mask (`all - dev - T2-1 - T2-2`):** `build_tier1_masks()` in `results/genome/c6/rules/pilot1_dpr_dip/dpr_dip_solver.py` builds `mask_train` by removing **both** the evaluated dev block (`Block_A` or `Block_B`) **and** all `72 + 56 = 128` cells belonging to `T2-1` and `T2-2`, and `assert_not_sealed_tier2()` rejects any training or evaluation cell set that touches `T2-1` or `T2-2`. Thus `T2-1` and `T2-2` can never enter hyperparameter/K selection or in-sample fits during Tier 1.

## 5. Mandatory ADR-006 Tier-1 Controls

1. **Positive synthetic controls (1-tag & 2-tag modes):** Plant sparse lock-and-key adhesion worlds ($K = 4, 6$ with `tags_per_type=1`, plus $K = 6$ with `tags_per_type=2` matching real `max_tags=2`) and verify the discrete learner recovers the held-out planted block with **AUC $\ge 0.90$**.
2. **Null & Equal-Capacity Baselines (four-way on identical `mask_train`):**
   - Additive degree baseline `N1` (`fit_n1`);
   - Continuous rank-$K$ bilinear baseline **`BF_K` (specifically `BF_8` via `fit_bf_baseline` / C6 harness)** on the exact same train/eval mask so discrete lock-and-key structure is tested against continuous rank $> 1$;
   - `99` degree-preserving shuffled banks (`sh:*`);
   - Permuted-block control (ADR-005 Zcode null: swap block endpoint labels to ensure the learner captures real block structure rather than density smoothing).
3. **Automated leakage & Hypothesis invariant tests (`pytest`):** Assert bitwise equality of all fitted parameters `(r, l, w)` (and `BF_K`) across empty, true, and adversarially inverted masked blocks; verify `build_tier1_masks` excludes all `128` sealed cells on the real `65x65` grid; verify `assert_not_sealed_tier2` via `Hypothesis` property fuzzing.

## 6. Pre-Declared Tier-1 Graduation Gate (`ADR-006` §2)

- **Evaluated negatives definition:** Within each block grid, negatives are the **absent `(src, tar)` pairs inside that block** (NOT the remaining cells of the `65x65` matrix):
  - **Block A (primary decision block):** `64` cells (`32` present, `32` absent);
  - **Block B (secondary non-regression check):** `40` cells (`19` present, `21` absent);
  - *(Tier-2 sealed blocks for future reference: `T2-1` `22` present / `50` absent; `T2-2` `23` present / `33` absent).*
- **Chance-level (`H_0`) unpaired Hanley–McNeil SEs** $\sqrt{(m+n+1)/(12mn)}$:
  - Block A (`32/32`): **`0.0727`** (`+0.08 = 1.10 SE`);
  - Block B (`19/21`): **`0.0925`** (`+0.08 = 0.86 SE`);
  - T2-1 (`22/50`): **`0.0744`**; T2-2 (`23/33`): **`0.0791`**.
  Because a single small sealed block has chance-level SE `~0.08`, if Pilot 1 passes Tier 1, the exact Tier-2 primary endpoint (binary AUC on positives vs negatives vs proper log-loss across `T2-1`, `T2-2`, or pooled `T2-1 + T2-2`) must be frozen before Pilot 2.
- **Primary numeric metric:** Held-out dev-block existence AUC margin over `N1` on **Block A**, paired with non-regression on **Block B**:
  $$\Delta \text{AUC} = \text{AUC}_{\text{Dpr/DIP}} - \text{AUC}_{N1}.$$
- **Exact definition of `p_S`:** One-sided empirical shuffle permutation p-value over `99` degree-preserving shuffled banks (`sh:*`):
  $$p_S = \frac{1 + \#\{M_{\text{sh}} \ge M_{\text{real}} - 10^{-9}\}}{100}, \quad M = \text{AUC}_{\text{Dpr/DIP}} - \text{AUC}_{N1}.$$
- **Pass threshold (all required — no best-of-2 selection):**
  1. Positive synthetic controls (1-tag and 2-tag modes) AUC $\ge 0.90$;
  2. Automated leakage & `mask_train` Tier-2 exclusion tests pass (`0` mismatches);
  3. On **Block A** (primary decision block), $\Delta \text{AUC}_A \ge +0.08$ over `N1` AND one-sided shuffle permutation $p_S \le 0.05$ (and report side-by-side comparison vs continuous `BF_8` on the identical `mask_train`);
  4. On **Block B** (secondary check), non-regression $\Delta \text{AUC}_B \ge 0.0$ over `N1`.
- **Decider:** `Mike` (reviews a 1–2 page pass/fail pilot note in `0–1` round). Failing this gate closes Pilot 1 immediately and advances directly to Pilot 2 (`g-network` on `flyvis`) with no `rev 1.7.3` iteration.
