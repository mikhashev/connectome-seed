# Provenance Note: Sealed Tier-2 Biological Blocks (`T2-1` and `T2-2`)

**Date:** 2026-12-04  
**Scope:** Documents the selection rule, prior knowledge seen by the selector, historical overlap with rejected September 2026 block candidates, procedural sealing caveat, and literature citation status for `results/genome/tier2_blocks_registry.json`.

---

## 1. Block Definitions and Verified `fib25-fib19_v2.2.json` Sizes

| Block ID | Pathway Role | Cell Grid (`n_sources x n_targets`) | Present in `fib25-fib19_v2.2.json` | Absent | Canonical Entry SHA-256 (16-hex) |
|---|---|---|---|---|---|
| `T2-1` (`medulla_to_tmy`) | Medulla/centrifugal inputs to transmedullary Y-cells (`{Mi1,Mi4,Mi9,Mi10,Mi12,Mi13,C2,C3} x {TmY3,TmY4,TmY5a,TmY9,TmY10,TmY13,TmY14,TmY15,TmY18}`) | `72` (`8 x 9`) | **`22`** | `50` | `2cacb36d2a2056c0` |
| `T2-2` (`chromatic_tm5_tm20`) | Inner-photoreceptor/L3/medulla chromatic inputs to `Tm5*/Tm16/Tm20/Tm28` (`{R7,R8,L3,Mi4,Mi9,Tm1,Tm2,Tm3} x {Tm5Y,Tm5a,Tm5b,Tm5c,Tm20,Tm16,Tm28}`) | `56` (`8 x 7`) | **`23`** | `33` | `20ad5cfd46dceeaa` |

Disjointness policy (`_meta.policy`): disjointness with `Block_A` (`32/64`) and `Block_B` (`19/40`) holds strictly on **`(src, tar)` cell pairs** (`0` pair overlap across `Block_A`, `Block_B`, `T2-1`, `T2-2`). Type-level overlap across biological stages (e.g., `6` shared types between `T2-2` and full `Block B`: `L3, Mi4, Mi9, Tm1, Tm2, Tm3`) is intentional so source/target endpoint degrees remain observable under block knockout.

## 2. Selection Rule and What the Selector Already Knew

1. **Rule:** Named pathways were selected to sample non-T4/T5 circuits in `fib25-fib19_v2.2.json` (transmedullary Y-cell targets in `T2-1`; chromatic `R7/R8 -> Tm5*/Tm20` targets in `T2-2`) that have zero `(src, tar)` pair intersection with `Block_A` and `Block_B`, moderate positive density (`>= 20` present edges), and preserved endpoint connectivity outside the block.
2. **What was seen prior to selection:** The selector (`Anti`) had read all `Block A`, `Block B`, and `Male CNS` knockout results, `docs/notes/2026-09-23-where-our-bank-comes-from.md`, `results/genome/bank/types.csv`, and `results/genome/bank/type_pairs.csv` summary membership counts (including verifying `n_present_in_fib25_fib19` / `n_absent_in_fib25_fib19` for `T2-1` and `T2-2`). No rule (including Pilot 1) was fitted or evaluated on `T2-1` or `T2-2`.

## 3. Historical Overlap & Bank Notes

- **Relation of `T2-2` to Candidate C (2026-09-25):** In `docs/plans/2026-09-25-knockout-regrow-block-b-registration.md:281`, raw "Candidate C" (`{R7, R8} x non-R`) was rejected on the old 30-type grid ("too small and too noisy": 4 FlyWire-30 / 7 flyvis-30 pairs; whole-row knockout risk). `T2-2` expands the source side with `{L3, Mi4, Mi9, Tm1, Tm2, Tm3}` and restricts targets to `{Tm5Y, Tm5a, Tm5b, Tm5c, Tm20, Tm16, Tm28}` (`23/56` present pairs, endpoint degrees kept visible outside the block).
- **`TmY15` row share (`docs/notes/2026-09-23-where-our-bank-comes-from.md:118-119`):** Previously recorded bank statistics note that `TmY15` contributes `75` of `200` subunit/synapse-group rows in the bank inspection (`T2-1` includes `TmY15` among 9 Y-cell targets).

## 4. Citation Audit Status (`literature.md`)

- `Gao et al. 2008` and `Melnattur et al. 2014` referenced in registry prose (`T2-2` chromatic pathway background) are **not** read-at-source entries in `literature.md` (status: unverified background references, not primary-source citations in `literature.md`). `T2-1` and `T2-2` block validity rests on structural `(src, tar)` disjointness in `fib25-fib19_v2.2.json`, not on external literature claims.

## 5. Procedural Sealing Caveat (`flyvis-65`)

- Unlike `Male CNS` (`male_cns_bank_builder.py`, whose source Feather tables sit outside git), `results/genome/bank/type_pairs.csv` is **tracked inside the repository**. Therefore `T2-1` and `T2-2` sealing on `flyvis-65` is **procedural + code-enforced**: `build_tier1_masks()` and `assert_not_sealed_tier2()` in `results/genome/c6/rules/pilot1_dpr_dip/dpr_dip_solver.py` exclude `T2-1` and `T2-2` from both `mask_train` and evaluation cells and refuse any Tier-1 call touching them.
