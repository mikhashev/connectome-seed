# Pilot 1 Tier-1 Outcome: Discrete Dpr/DIP Lock-and-Key Adhesion (`FAIL`; Mechanism Diagnosis in §3 Exploratory, Post Hoc)

**Decision:** Close `Pilot 1` as **Tier-1 `FAIL`** (`TIER1_PASS = False` across `K in {2, 4, 6, 8, 16, 32}`) under `ADR-006` and the pre-declared §6 gate (`docs/plans/2026-12-04-pilot1-dpr-dip-adhesion-tier1.md`). Sealed Tier-2 blocks **`T2-1` and `T2-2` (`128` cells) remained masked out and uninspected** throughout all fits and evaluations. Because exact min-K biclique cover needs `K = 2` (`Block_A`), `5` (`Block_B`), `5` (`T2-1`), and `6` (`T2-2`), `K = 8` already provided `1.3x–4.0x` headroom, ruling out capacity truncation. Note the `3`-cell rank quantum on `Block_A` (`32` present / `64` cells): passing `+0.08` requires moving at least `3` cell ranks (`3/32 = +0.0938`).

- **Driver:** `results/genome/c6/rules/pilot1_dpr_dip/run_pilot1_tier1.py` (`total_wall_s = 275.72 s` CPU)
- **Machine record:** `results/genome/c6/rules/pilot1_dpr_dip/tier1_results.json`
- **Real bank:** `65` cell types, `604` instantiated `(src, tar)` pairs matching `harness.REAL.exists` (`results/genome/bank/type_pairs.csv` has `605` rows; `Lawf1->Lawf1` has `instantiated=False` and is filtered out by `load_flyvis_bank_grid()`). Note: diagonal autapses (`22` instantiated) remain in the `65x65` grid outside the masked blocks.

---

## 1. Pre-Declared Tier-1 Graduation Gate (`K = 4, 6, 8`, `max_tags = 2`)

Threshold (`docs/plans/2026-12-04-pilot1-dpr-dip-adhesion-tier1.md` §6): `Delta AUC(Block_A) >= +0.08` AND `99`-shuffle one-sided `p_S(Block_A) <= 0.05` AND `Delta AUC(Block_B) >= 0.0`.

| Model | `Block_A` (`32/32`, H0 SE `0.0727`) | `Delta AUC_A` vs `N1` | `p_S` (`Block_A`) | `sh_p95` (`Block_A`) | `Block_B` (`19/21`, H0 SE `0.0925`) | `Delta AUC_B` vs `N1` | `TIER1_PASS` |
|---|---|---|---|---|---|---|---|
| `N1` (additive) | `0.5146` (`BCE 0.8368`) | `0.0000` | — | — | `0.5551` (`BCE 0.8029`) | `0.0000` | baseline |
| `BF_8` (continuous) | `0.7031` (`BCE 0.6524`) | `+0.1885` | — | — | `0.5915` (`BCE 0.7611`) | `+0.0363` | ref |
| `Dpr/DIP K=4, mt=2` | `0.5010` (`BCE 0.7433`) | `-0.0137` | `0.62` | `+0.0886` | `0.5526` (`BCE 0.7923`) | `-0.0025` | `False` |
| `Dpr/DIP K=6, mt=2` | `0.5488` (`BCE 0.8126`) | `+0.0342` | `0.40` | `+0.0964` | `0.5627` (`BCE 0.7644`) | `+0.0075` | `False` |
| `Dpr/DIP K=8, mt=2` | `0.5410` (`BCE 0.8099`) | `+0.0264` | `0.41` | `+0.1451` | `0.6391` (`BCE 0.7089`) | `+0.0840` | `False` |

All `3` pre-registered `(4, 6, 8)` runs also matched `n_restarts = 10` (`auc_restarts10`: `0.5010 / 0.5488 / 0.5410` on `Block_A`, `0.5526 / 0.5627 / 0.6391` on `Block_B`) and remained near `0.50` on the permuted-block null (`0.491–0.518`). On `Block_B` (`p_S` = `0.54 / 0.45 / 0.17`), `K = 8` reached `+0.0840` without passing the shuffle null (`16/99` shuffles >= real).

---

## 2. Full `K` Sweep (`K = 2..32`) & Continuous `BF` Rank Non-Monotonicity

To rule out capacity truncation (`K <= 8`), both blocks were swept across `K in {2, 4, 6, 8, 16, 32}` and `max_tags in {1, 2}`, alongside `BF_2, BF_4, BF_8, BF_16`:

### Minimal Exact Biclique Cover (`max_tags = 1`) — Capacity Pre-Check

Before attributing any failure to tag budget, exact bipartite biclique cover gives the minimum `K` (`max_tags = 1`) needed to represent each block noiselessly (pre-requisite bound for future `Pilot 2` metric design so Tier-2 evaluation does not fail for trivial dictionary shortage):

| Block | Grid cells | Instantiated edges | Exact `min K (mt=1)` |
|---|---|---|---|
| `Block_A` | `64` | `32` | **`2`** |
| `Block_B` | `40` | `19` | **`5`** |
| `T2-1` (`medulla_to_tmy`) | `72` | `22` | **`5`** |
| `T2-2` (`chromatic_tm5_tm20`) | `56` | `23` | **`6`** |

Thus at `K = 8`, the model dictionary already had **`1.3x–4.0x` headroom** over the exact representational minimum on every block.

### `Block_A` & `Block_B` Sweep + Discrete-Term Diagnostics

- **Continuous `BF` ladder is non-monotonic (`BF_8` is not an upper envelope):**
  - `Block_A`: `BF_2 = 0.5059`, `BF_4 = 0.4893` (below `N1`), `BF_8 = 0.7031`, `BF_16 = 0.5596`.
  - `Block_B`: `BF_2 = 0.5263`, `BF_4 = 0.5414`, `BF_8 = 0.5915`, `BF_16 = 0.4812` (below `N1`).

- **`Dpr/DIP` sweep with discrete-term magnitude (`w_l1`, active eval cells, `Delta train BCE`):**

| Block | Config | `AUC` | `Delta AUC` vs `N1` | `train_obj` | `w_l1` | `n_eval_nonzero_disc` | `mean\|disc_eval\|` | `Delta train BCE` vs `N1` |
|---|---|---|---|---|---|---|---|---|
| `Block_A` | `K2_mt1` | `0.5010` | `-0.0137` | `1176.8` | `3.814` | `32` | `0.6694` | `0.0276` |
| `Block_A` | `K4_mt1` | `0.4688` | `-0.0459` | `1120.5` | `6.537` | `24` | `0.5240` | `0.0421` |
| `Block_A` | `K4_mt2` | `0.5010` | `-0.0137` | `1117.6` | `6.202` | `32` | `0.6694` | `0.0427` |
| `Block_A` | `K8_mt1` | `0.5576` | `+0.0430` | `1076.8` | `16.868` | `12` | `0.3815` | `0.0559` |
| `Block_A` | `K8_mt2` | `0.5410` | `+0.0264` | `1034.3` | `13.639` | `16` | `0.4168` | `0.0650` |
| `Block_A` | **`K16_mt1`** | **`0.5820`** | **`+0.0674`** | `1063.6` | `28.576` | `3` | `0.1286` | `0.0633` |
| `Block_A` | `K16_mt2` | `0.5723` | `+0.0576` | `960.3` | `30.498` | `12` | `0.3315` | `0.0877` |
| `Block_A` | `K32_mt1` | `0.5146` | `0.0000` | `1069.0` | `27.661` | `0` | `0.0000` | `0.0614` |
| `Block_A` | `K32_mt2` | `0.5254` | `+0.0107` | `926.8` | `52.858` | `6` | `0.2156` | `0.1028` |
| `Block_B` | `K2_mt1` | `0.5551` | `0.0000` | `1207.4` | `3.109` | `0` | `0.0000` | `0.0245` |
| `Block_B` | `K8_mt2` | **`0.6391`** | **`+0.0840`** | `1052.7` | `13.591` | `7` | `0.2170` | `0.0650` |
| `Block_B` | `K16_mt1` | `0.5551` | `0.0000` | `1074.0` | `31.813` | `0` | `0.0000` | `0.0663` |
| `Block_B` | `K32_mt1` | `0.5551` | `0.0000` | `1062.1` | `31.790` | `0` | `0.0000` | `0.0697` |
| `Block_B` | `K32_mt2` | `0.6040` | `+0.0489` | `946.9` | `50.715` | `3` | `0.1523` | `0.1010` |

Whenever `AUC == N1` (`K32_mt1` on `Block_A`; `K2_mt1`, `K16_mt1`, `K32_mt1` on `Block_B`), the discrete model was **not** a degenerate `w = 0` fit (`w_l1 = 27.7–31.8`, training BCE improved by `+0.061–0.070` over `N1`), but instead assigned all nonzero tag matches outside the held-out block (`n_eval_nonzero_disc = 0`).

---

## 3. Exploratory, Post-Hoc Hypothesis: Out-of-Block Edge Dominance / Signal-Share Dilution

*(Exploratory, post-hoc diagnostic only: run after the Tier-1 verdict on `1` block [`Block_A`], `1` configuration [`K = 8, mt = 2`], and `5` starts without a shuffle null on the reweighted fit; `+0.1299` AUC gain is `~1.8` H0 SE and is NOT a confirmatory mechanistic conclusion.)*

1. **Exact representability:** `Block_A` consists of two disjoint `4x4` bicliques (`{Mi1, Mi4, Mi9, Tm3} -> {T4a..d}` and `{Tm1, Tm2, Tm4, Tm9} -> {T5a..d}`), so `Dpr/DIP` at `K = 2, max_tags = 1` represents `Block_A` with `AUC = 1.0000`. Note total instantiated edges incident to the `16` `Block_A` types = **`351`** (`32` inside `Block_A` + **`319` (`90.9%`) outside** `Block_A` in the `604`-edge bank).
2. **Oracle-init unconstrained vs constrained (`Block_A`, `K = 8, mt = 2`, `5` restarts):**
   - Pinning the 16 `Block_A` types to the exact biclique partition on slots `0, 1` while fitting the remaining 49 types on `mask_train` yields best `train_obj = 1150.88` (`AUC_A = 0.6729`).
   - Initializing unconstrained coordinate descent at that exact biclique partition causes **`10 of 16` oracle types to move out of the partition** (`train_obj = 1145.13`, `AUC_A = 0.4893`), while unconstrained `fit_dpr_dip` reaches `train_obj = 1034.33` (`AUC_A = 0.5410`). Thus the `mask_train` BCE objective itself prefers an external grouping for those 16 types.
3. **Signal-share reweighting (`Block_A`, `K = 8, mt = 2`, `Block_A` still masked out of `mask_train`):**
   - Here `mask_train = all - A - T2` (`4,033` trainable cells, including `Block_B`'s `40` cells / `19` edges, vs `all - A - B - T2 = 3,993` in §1), in which `1,698` cells (`287` real edges, `42.1%` of cells) are incident to the 16 `Block_A` types while `Block_A` itself remains masked.
   - Upweighting those incident training cells while holding `Block_A` masked gives (`AUC_N1` vs `AUC_DPR`):
     - Baseline `42.1%` weight share (`1.00x`, 5 random starts): `N1 = 0.5146`, `Dpr/DIP = 0.5078` (`-0.0068`)
     - `50%` weight share (`1.38x`): `N1 = 0.5146`, `Dpr/DIP = 0.4775` (`-0.0371`)
     - **`80%` weight share (`5.50x`): `N1 = 0.5112`, `Dpr/DIP = 0.6411` (`+0.1299`, exploratory `~1.8` H0 SE, no shuffle null)**.

**Exploratory summary:** Whole-matrix masked BCE appears dominated by the `319` (`90.9%`) out-of-block incident edges of `Block_A`'s `16` types; any causal claim would require fresh pre-registration on an unburned dev block. Pilot 1 is closed cleanly without touching `T2-1`/`T2-2` or iterating `rev 1.7.3`, advancing directly to `Pilot 2` (`g-network` / `flyvis` mutants).
