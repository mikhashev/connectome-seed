# Parallel Track Design: Graduated Topological Mutants on `flyvis-65` (`extent = 5`)

**Status:** Tier-1 Exploratory Design (decoupled from Pilot 1 per ADR-007 §4; revised after Johnny's `#28`/`#36`/`#46`/`#51` and Zcode's `#31`/`#35`/`#47` reviews; **Step 0 kill-gate parameters selected by Anti per Mike `#50`; no GPU runs started yet**).
**Depends on:** `ADR-002`, `ADR-003`, `ADR-004`, `ADR-005`, `ADR-006`, `ADR-007`.

## 1. ADR-005 Admission Sentence

Tests whether held-out `flyvis` optic-flow loss and 65-cell-type response signatures separate *genuinely distinct connectome structures* when wiring topology itself is mutated in strictly mass-ordered doses — unblocking the functional readout required for the `idea.md` evolutionary tree in parallel with grammar pilots rather than waiting on seed-only `val_loss` spread.

## 2. Why Pure Edge Deletion Replaces Scalar Scaling & Single-Offset Trim

1. **Spatial scale (`extent = 5`):** `flyvis` compiles `45,669` nodes at `extent = 15` (`721` nodes/cell type for stride-1) and **`5,759` nodes** at `extent = 5` (`91` nodes/cell type), preserving all 65 cell types and wiring rules at ~`7.93x` lower node count.
2. **Why multiplicative `n_syn` scaling fails:** Inspecting `flyvis` source (`network/initialization.py:450,500-501`, `network/network.py:110-116`, `network/dynamics.py:166`) confirms `SynapseCountScaling` initializes `syn_strength = 0.01 / grouped_edges.n_syn.values` while dynamics computes `sign * syn_count * syn_strength`. Positive scalar multiplication cancels at iteration 0, and `0.0` produces `inf/nan`.
3. **Why single-offset RF trimming was replaced by whole-edge deletion:** Johnny (`#36.1`) measured that trimming all targeted edges down to 1 offset deletes *more* `n_syn` mass in `4/6` families (`A1_pos`, `A2_neg`, `B1_pos`, `B2_pos`) than deleting 50% of edges (and also suppresses `fill_hull`, which only triggers at `len(offsets) >= 3`). Therefore all 3 doses now use **pure whole-edge `(src, tar)` deletion** with explicit **strict monotonicity in `removed_n_syn_mass`** (`0 < dose 1 < dose 2 < dose 3`).

## 3. Mass-Monotonic Mutant Population (`6` Sign-Pure Families × `3` Doses + `WT` = `19` Genotypes)

Each perturbation targets one of **6 sign-pure `(src, tar)` sub-families** in an isolated copy of `fib25-fib19_v2.2.json` (`37/37` target pairs verified present in `fib25-fib19_v2.2.json`, total bank `n_syn` mass = `8087.3`; `alpha` verified uniform per family):

| Family (`alpha`) | Targeted Pairs (`n`) | Total `n_syn` Mass (`% bank`) | Dose 1 Deleted Edges (`% fam`) | Dose 2 Deleted Edges (`% fam`) | Dose 3 (`100%`) |
|---|---|---|---|---|---|
| `A1_pos` (`+1`) | `Mi1, Tm3 -> T4a-d` (`8`) | `311.18` (`3.85%`) | `Tm3->T4a-d` (`4/8`, `76.17`, `24.5%`) | `d1 + Mi1->T4a,b` (`6/8`, `186.17`, `59.8%`) | `8/8` (`311.18`, `3.85%` bank) |
| `A2_neg` (`-1`) | `Mi4, Mi9 -> T4a-d` (`8`) | `141.32` (`1.75%`) | `Mi4->T4a-d` (`4/8`, `52.44`, `37.1%`) | `d1 + Mi9->T4a,b` (`6/8`, `97.46`, `69.0%`) | `8/8` (`141.32`, `1.75%` bank) |
| `B1_pos` (`+1`) | `Tm1, Tm2 -> T5a-d` (`8`) | `211.62` (`2.62%`) | `Tm1->T5a,b` (`2/8`, `51.18`, `24.2%`) | `Tm1->T5a-d + Tm2->T5a` (`5/8`, `128.50`, `60.7%`) | `8/8` (`211.62`, `2.62%` bank) |
| `B2_pos` (`+1`) | `Tm4, Tm9 -> T5a-d` (`8`) | `259.27` (`3.21%`) | `Tm4->T5a-d` (`4/8`, `66.06`, `25.5%`) | `d1 + Tm9->T5a,b` (`6/8`, `162.07`, `62.5%`) | `8/8` (`259.27`, `3.21%` bank) |
| `C1_neg` (`-1`) | `L1 -> Mi1, Tm3` (`2`) | `198.87` (`2.46%`) | `L1->Tm3` (`1/2`, `62.59`, `31.5%`) | `L1->Mi1` (`1/2`, `136.29`, `68.5%`) | `2/2` (`198.87`, `2.46%` bank) |
| `C2_pos` (`+1`) | `L2 -> Tm1, Tm2, Tm4` (`3`) | `341.18` (`4.22%`) | `L2->Tm4` (`1/3`, `73.92`, `21.7%`) | `L2->Tm4, Tm2` (`2/3`, `197.09`, `57.8%`) | `3/3` (`341.18`, `4.22%` bank) |

*(Note: when a full multi-genotype wave runs, include a matched `frandom`-style random-edge control deleting ~`2.5–4.2%` of non-pathway `n_syn` mass to separate pathway-specific ablation from generic mass loss.)*

**Full-Wave Replicate Policy (`n = 3` Chosen, `#50` / `#51`):** After Step 0 clears its kill-gate, the full wave targets **`n = 3` replicates per genotype** (`19` genotypes × `3` = `57` runs, `df = (18, 38)`, `F_crit(18, 38, 0.01) = 2.4487`), because Johnny (`#51`) and Zcode (`#47.3`) showed `n = 2` leaves per-family exact Spearman at `p = 0.0267` against the `0.03` threshold (margin `0.0033`), whereas `n = 3` (`N = 12` per family) lowers exact `p(rho >= 0.72)` to **`0.0049`** and raises wave pass probability at `4σ` from `~65%` to **`~95%`**. Any run finishing with `exit != "ok"` (crash, OOM, or hardening #15 `state_check_failed`) may be retried **at most once**; if a retry fails, fall back to unbalanced one-way ANOVA over valid runs (`df_within = N_valid - k_valid`, exact `F_crit(k_valid - 1, df_within, alpha = 0.01)`), excluding any genotype with `0` valid runs explicitly.

## 4. Cache Isolation, Runner Invocation, Provenance & Budget (`extent = 5`)

- **Required Runner Flags (`#46.1`, `#47`, `tools/night/start_night.ps1:25-28`):**
  Every `tools/night/run_individual.py` launch at `extent = 5` MUST pass **all three Hydra overrides**:
  `--override network.connectome.file=<abs_path_to_mutant_or_WT_json> --override network.connectome.extent=5 --override task.dataset.boxfilter.extent=5`.
- **Resolved Connectome & `.gitattributes` Integrity (`#36.5`, `#44`, `#46.1`, `#46.5`):**
  - `tools/mutants/build_mutants.py` writes `.gitattributes` (`* -text`) into `results/genome/mutants/`, copies `WT` byte-for-byte (`sha256_raw == bfbb0766251ff09e...`), writes LF mutant JSONs under content-hashed filenames `fib25-fib19_v2.2_mut_<id>_<sha16>.json`, and records both `sha256_raw` and `sha256_lf` plus `removed_n_syn_mass` in `manifest.json`.
  - `.gitignore` ignores `results/genome/mutants/*.json` while keeping `manifest.json` and `.gitattributes` trackable (Mike `#44`, avoiding `11.2 MB` of JSON duplication in git).
  - `tools/night/run_individual.py` (`record_resolved_connectome` in `night_checks.py`) resolves the actual Hydra `args.network.connectome.file` using `connectome.py:167-176` precedence and writes `rec["connectome_file_resolved"]`, `rec["connectome_file_resolved_sha256"]`, `rec["connectome_extent_resolved"]`, and `rec["boxfilter_extent_resolved"]` (whereas legacy `rec["connectome_sha256"]` records the static package default).
- **Measured `extent = 5` Cost & Compile-Time Split (`#46.7`):**
  - The committed 2026-09-13 probe (`docs/next-session-plan.md:355`) measured `extent = 5` at **`1.46x` speedup** (~`2.7 h / run` for `250k` iterations; ~`104` GPU-hours for `38` runs at `n = 2`, ~`154` GPU-hours at `n = 3`).
  - Because `ConnectomeFromAvgFilters_0001` (`WT`, `extent = 5`) already exists warm on disk (`#46.7`), Step 0 logs separate **`compile_wall_s`** (on cold mutant `C2_pos_d3`) and **`train_wall_s`** plus peak VRAM. If `1.46x` holds and parallel multi-process GPU packing or horizon adjustment is needed, contingent adjustments require Mike's explicit go-ahead before the full wave.
- **Mandatory CPU Controls (`tools/mutants/test_build_mutants.py`):**
  Strict `0 < removed_n_syn_mass(d1) < removed_n_syn_mass(d2) < removed_n_syn_mass(d3)` (`Hypothesis`), `.gitattributes` + `sha256_raw`/`sha256_lf`, real `ConnectomeFromAvgFilters(extent=5)` 4-way compile check (`WT`, `d1`, `d2`, `d3`), and `SynapseCountScaling` finiteness (`0 NaN/Inf`).

## 5. Step 0 Separate `4 + 4` Kill-Gate, Blind ADR-002 Binding & Full-Wave Criterion

- **Step 0 Separate Kill-Gate Pilot (`4 WT + 4 C2_pos_d3`, chosen by Anti per Mike `#50`):**
  - **Isolation:** Step 0 is an **independent 8-run pilot** (`4` replicates `WT` + `4` replicates `C2_pos_d3`, 4.22% bank mass); Step 0 runs are **never pooled** into the full 19-genotype wave ANOVA (`ADR-003` isolation and balanced nights).
  - **Provenance Assert:** Every Step 0 run must satisfy `rec["connectome_file_resolved_sha256"] == entry["sha256_raw"]`, `rec["connectome_extent_resolved"] == rec["boxfilter_extent_resolved"] == 5`, and valid `eval_idempotence_guard` (`guarded_eval_no_mutation`).
  - **Exact Endpoint:** `rung_metrics` entry at `iteration == 250000`, field `"val_loss"` (`run_individual.py:634`, default `--n-iters 250000 --rungs 1000,5000,25000,250000`).
  - **One-Sided Kill-Gate Rule (`n = 4 + 4`, `df = 6`):**
    $$\text{mean}\!\left(\text{val\_loss}_{C2\_\text{d3}}\right) - \text{mean}\!\left(\text{val\_loss}_{WT}\right) \;\ge\; 3.0 \cdot \text{sd}_{\text{pooled}}.$$
  - **Calibrated Operating Characteristics (Monte Carlo `M = 400,000`, `seed = 20261204`):** `0σ` null false-pass = **`0.3%`**; `2σ` pass = **`21.6%`**; `3σ` pass = **`55.3%`**; `4σ` pass = **`84.5%`** (avoiding `K = 4.0`'s `56%` pass risk at `4σ`); `5σ` pass = **`96.9%`**. If Step 0 fails this gate, stop the mutant wave immediately.
- **Blind ADR-002 Binding Protocol (`#47.2`, `#44`, `ADR-003` — executed strictly between Step 0 PASS and Full-Wave Launch):**
  1. Add all Step 0 numeric outputs (`WT` and `C2_pos_d3` losses/curves) to the external `contamination_values.txt` held outside the repository;
  2. Regenerate `docs/blind-author-exclusions.txt` via `tools/contamination_scan.py` immediately before opening the blind session, ensuring all Step 0 output paths are listed in full;
  3. Launch a fresh blind session **outside this group chat** from a value-free brief to freeze the ADR-002 cheap-vs-expensive reading rule before the 19-genotype wave starts.
- **Full-Wave Tier-1 Pass Criterion (`ADR-006`):**
  1. **Global Genotype Separation:** One-way ANOVA across valid genotypes clears exact **`F_crit(18, 38, alpha = 0.01) = 2.4487`** (`n = 3`), or **`F_crit(18, 19, 0.01) = 3.0541`** if reduced to `n = 2`, or exact `F_crit(k_valid - 1, N_valid - k_valid, 0.01)`.
  2. **Pooled & Run-Level Per-Family Dose–Response (`#46.4`):**
     - **Pooled test:** One-sided Spearman rank correlation over all valid runs against **within-family normalized removed mass fraction** (`removed_n_syn_frac_family in [0, 1]`, or equivalently within-family dose index `0..3` — note raw mass spans `2.41x` across families with `C2_pos d2` `197.1` > `A2_neg d3` `141.3`, inter-family `rho = 0.9049`), exact permutation **`p <= 0.01`**;
     - **Per-family consistency (run-level `N = 12` at `n = 3`, or `N >= 8` at `n = 2`):** At least **4 of 6** sign-pure families satisfy `mean(loss at dose 3) > mean(loss at WT)` AND run-level one-sided Spearman **`rho_s >= 0.72`** (`p <= 0.03`; at `N = 12`, `p = 0.0049`).
- **Decider:** `Mike` (reviews Step 0 kill-gate + cost report first, then 1–2 page mutant-wave outcome note).
