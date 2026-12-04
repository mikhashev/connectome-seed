# ADR-002 step A: the computation, fixed before the curve is read

**Status: rev 3 (committed at `89c819c`, amended 2026-12-04 UTC; revises earlier uncommitted working-tree rev 2 on Mike's go-ahead and Phase-0/audit reviews in the `Connectome seed` group chat — note Zcode reviewed the Phase-0 audit rather than rev 3 directly; `git log --all` had no commit on this path prior to `89c819c`). Rev 3 adds the unbalanced one-way ANOVA estimand over all 10 runs, the reproducible value-free a priori power table from `tools/adr002_power_table.py`, the conditional shared-start, night-aliasing, and routing requirements for Step B, and the ADR-003 authorship boundary. Text only: no value of the curve has been computed or read for it. Uncommitted rev 2 added the shared start of replicates (§1), the estimator's null (§2) and the night aliasing (§5), from reviews by Ark (16:28:50 UTC; follows with these edits), Warren (16:30:33, no objection) and Johnny (16:34:14, follows), DPC Research group.** It fixes *what is computed* at each checkpoint. It does **not** say how the result is read: the threshold that reads a checkpoint as "individuals told apart", and the definition of the cheap rung, are written by a blind author (ADR-003; ADR-004 amendment of 2026-10-07). Review of this file is for logic only (ADR-003: "may review logic and may not review thresholds").

**Origin.** ADR-004 amendment of 2026-10-07 (the measurement line resumes for step A only);
ADR-002 "Status of the condition", last paragraph (the 72 checkpoints per run already on disk);
reviews by Ark (13:45:09 UTC) and Johnny (13:48:08 UTC), DPC Research group, 2026-10-07.

## 1. Input

- **The table:** `results/night5/night_report_checkpoints.csv`, as committed. Two comment lines, a
  header, then 72 rows, one per checkpoint. The first column is `iteration`; the checkpoints run
  from 0 to 250,008 (0, 12, then every 3,600 from 3,612 to 248,412, then 250,008). Each other column
  is the held-out loss of one run at that checkpoint ("checkpoint field").
- **The run → column mapping:** `results/night5/run_columns.csv`, as committed. It is read
  explicitly; nothing is derived from column names (the file says why).
- **The structure** (from `run_columns.csv`):

  | seed | runs | roles |
  |---|---|---|
  | 0 | 3 | canonical + 2 replicates |
  | 3 | 3 | canonical + 2 replicates |
  | 1, 2, 4, 5 | 1 each | canonical |

  Ten runs, six individuals. Runs were made in different nights and two boot sessions (`night`,
  `boot_session` columns); the computation does not use them, and the output prints them beside
  each run so a reader can see the confound (§5).
- **Replicates of one individual start from one state.** All runs of a seed share their initial
  weights, so at the earliest checkpoints the within-individual spread is at or near the last
  digits of the float, and the ratio there reflects the shared start, not the individuals (Ark,
  Johnny, review 2026-10-07).
- **"End of training" on this curve is the last checkpoint, 250,008**, not the 250,000 hook of
  the registered test (b); the two are different fields.
- **Not an input:** the hook-field values recorded elsewhere (the 250,000 hook and its derived
  replicate differences and SDs). They must not enter this computation
  (`docs/preregistration-reachability-endpoint.md:114`: carrying the hook's numbers into a
  curve-based computation is a population error).

## 2. What is computed at each checkpoint t (all 72)

Let y(r, t) be the held-out loss of run r at checkpoint t. Let k = 6 individuals, N = 10 total
runs, with group sizes n_0 = n_3 = 3 (seeds 0 and 3) and n_1 = n_2 = n_4 = n_5 = 1 (seeds 1, 2, 4,
5). Let ybar_i(t) be the mean of y over the n_i runs of individual i, and ybar(t) be the grand
mean over all N = 10 runs.

### Primary estimand — unbalanced one-way ANOVA over all 10 runs

1. **Between-individual mean square, `ms_between(t)`:**
   `ms_between(t) = (1 / (k - 1)) * sum_{i=0..5} n_i * (ybar_i(t) - ybar(t))^2`, **df = 5.**
2. **Within-individual variance per replicated seed:** for seed 0 and for seed 3 separately, the
   sample variance (denominator n_i - 1) of y over that seed's three runs. **df = 2 each.** Printed
   per seed: `var_within_seed0(t)`, `var_within_seed3(t)`.
3. **Pooled within-individual mean square, `ms_within(t)`:**
   `ms_within(t) = (1 / (N - k)) * sum_{i in {0, 3}} sum_{j=1..3} (y_{ij}(t) - ybar_i(t))^2`
   `= 0.5 * (var_within_seed0(t) + var_within_seed3(t))`, **df = 4.**
4. **ANOVA F-statistic and square root, `f_anova(t)` and `sqrt_f_anova(t)`:**
   `f_anova(t) = ms_between(t) / ms_within(t)` and `sqrt_f_anova(t) = sqrt(f_anova(t))`, printed
   only when `ms_within(t) > 0`; otherwise printed as `undefined (ms_within = 0)`. A zero there
   would be structural (identical initial state), not numerical. Because the two seeds' variances
   are pooled, a zero needs both seeds' runs to be bit-identical; one seed alone at zero leaves the
   pool small but positive, inflating `f_anova(t)` for the reason in §1, not because of the
   individuals.

**Exact null property of the primary estimand.** Under **no individual differences** and iid normal
errors, `ms_between(t)` and `ms_within(t)` are **independent** by Cochran's theorem (all 10 runs
enter the numerator through group means, eliminating the canonical-6 reuse dependence) and
`f_anova(t)` follows an **exact F(5, 4)** distribution. Its expectation under the null is centred
near 1 in variance ratio (`E[F(5, 4)] = 4 / (4 - 2) = 2.0`, median near `1.0`), not 0, and its
tail width is set by the 5 and 4 degrees of freedom.

### Secondary continuity estimand — canonical-6 ratio (from experiment 005)

Kept beside the primary estimand for continuity with `docs/experiments/005-night5-third-runs-of-seed-0-and-seed-3.md`
(the individual as its canonical run; replicates pooled over seeds 0 and 3):

1. **Between-individual SD, `sd_between(t)`:** the sample standard deviation (denominator k - 1)
   of y over the **six canonical runs** (`role = canonical`, one per seed). **df = 5.**
2. **Pooled within-individual SD, `sd_within(t)`:** `sqrt(ms_within(t))`. **df = 4.**
3. **Ratio, `ratio(t)` = `sd_between(t) / sd_within(t)`**, printed as `undefined (sd_within = 0)`
   when `sd_within(t) == 0`. Under no individual differences, `ratio(t)` is centred near 1, and
   `sqrt(F(5, 4))` is only approximate because the canonical runs of seeds 0 and 3 enter both the
   numerator and the denominator.

The mean-of-runs `sd_between` (unweighted across the six individual means) is **not** computed here;
the blind author may ask for it, and it would be a revision of this file.

**Nothing else is computed:** no confidence interval, no test, no threshold, no smoothing, no
"first checkpoint where …". Each of those carries a choice, and every choice that reads the curve
belongs to the blind author.

## 2a. A priori power and requirements for Step B — value-free, structural only

Every number in this section is derived purely from the design structure (`k = 6`, `N = 10`,
`n = [3, 1, 1, 3, 1, 1]`, `df = (5, 4)`, 72 checkpoints) without opening or computing any value of
the curve.

**Exact critical thresholds under F(5, 4):**

| nominal level | F_crit(5, 4) | sqrt(F_crit) |
|---|---|---|
| single checkpoint, alpha = 0.05 | 6.256 | 2.501 |
| single checkpoint, alpha = 0.01 | 15.522 | 3.940 |
| Bonferroni over 10 effective tests (alpha = 0.005) | 22.456 | 4.739 |
| Bonferroni over 20 effective tests (alpha = 0.0025) | 32.261 | 5.680 |
| Bonferroni over all 72 checkpoints (alpha = 0.05 / 72) | 62.295 | 7.893 |

**Monte Carlo power under the random-effects model** `y_{ij} = u_i + eps_{ij}`,
`u_i ~ N(0, rho^2)`, `eps_{ij} ~ N(0, 1)` (`tools/adr002_power_table.py`, `M = 200,000` draws,
`seed = 20261204`, `n = [3, 1, 1, 3, 1, 1]`), where `rho` is the true individual-to-replicate SD ratio:

| true ratio rho | power at alpha = 0.05 (ANOVA, F_crit = 6.256) | power at F_crit = 6.256 (canonical-6, null size 3.6%) | power at calibrated 5% cutoff = 5.205 (canonical-6, null size 5.0%) | power at alpha = 0.005 (ANOVA, 10 eff. tests, F_crit = 22.456) |
|---|---|---|---|---|
| 0.0 (null) | 5.0% | 3.6% | 5.0% | 0.5% |
| 0.9 | 17.4% | 11.2% | 14.9% | 2.3% |
| 1.5 | 38.2% | 26.6% | 32.8% | 7.3% |
| 2.0 | 56.3% | 42.5% | 49.9% | 14.8% |
| 2.4 | 67.7% | 54.4% | 61.7% | 22.5% |
| 3.0 | 80.6% | 69.7% | 75.9% | 35.4% |
| 4.6 | 94.7% | 90.3% | 93.0% | 65.9% |
| 5.5 | 97.3% | 94.7% | 96.3% | 77.0% |
| 6.0 | 98.1% | 96.1% | 97.3% | 81.8% |

Once calibrated to the same 5.0% null size (cutoff `ratio^2 = 5.205` vs uncalibrated `6.256` where
`canonical-6` has empirical size `3.6%`), ANOVA over all 10 runs still dominates canonical-6 across all
positive `rho` (e.g., `56.3%` vs `49.9%` at `rho = 2.0`; `80.6%` vs `75.9%` at `rho = 3.0`). Because
`df = (5, 4)` is small, Step A reaches `>= 80%` power only when true individual separation at a
checkpoint is large (`rho >= 3.0` at a single checkpoint `alpha = 0.05`, or `rho >= 6.0` under a
10-test Bonferroni correction `alpha = 0.005`, yielding `81.8%`).

**Four binding requirements passed to Step B (the blind author):**

1. **Shared-start divergence guard:** if `ms_within(t)` at early checkpoints sits at zero or near
   float resolution due to the shared initial state (§1), raw `f_anova(t)` can spike artificially
   without reflecting usable ranking signal; the actual Step A run will establish whether early
   `ms_within(t)` is zero or near float noise, and Step B must guard against selecting an
   early-divergence singularity on `f_anova(t)` alone (e.g. requiring non-trivial within-seed
   divergence / burn-in and checking agreement with later training, rather than chasing an early
   singularity).
2. **Pre-declared routing on non-detection or unreadable power:** if no checkpoint clears the
   calibrated threshold (or if the blind author finds the 10-run design underpowered for the
   declared correction), Step B must route directly to a **new population (structural mutants) or a
   new measure**, never to another round on the same seed-only population.
3. **ADR-003 authorship boundary:** Step B must be written by a **fresh blind session** from a new
   value-free brief. Both Zcode and Anti have read the night-5 / ADR-002 status documents and are
   restricted to logic review only under ADR-003.
4. **Night and boot-session aliasing (§5):** The six canonical runs span nights 1–4 and boot
   sessions `A, A, B, B, B, B` (and the seed 0 / seed 3 replicate groups span different nights).
   Because night or boot-session shifts enter `sd_between` unaveraged for four of the six
   individuals, any positive Step B "told apart" outcome on these 10 runs is strictly a hypothesis to
   test on a fresh balanced population (e.g. structural mutants), never a standalone validated cheap rung.

## 3. Output

- `results/adr002/step_a_curve/curve.csv`: one row per checkpoint with `iteration`, `n_total`,
  `n_between`, `df_between`, `ms_between`, `ms_within`, `f_anova`, `sqrt_f_anova`, `sd_between`,
  `var_within_seed0`, `var_within_seed3`, `df_within`, `sd_within`, `ratio`; full float precision
  (`repr`).
- `result.json`: the same table, the input sha256s (both CSVs, LF), git HEAD and the porcelain
  snapshot from `tools/runlog.py` `check_tree()`, and the run → column mapping as read.
- `run.log` through `tools/runlog.py` (`docs/CHECKLIST-research-repo.md`, "Run scripts").
- No reading, no label, no figure.

## 4. Order (binding)

1. Both the 2026-10-07 amendment to `docs/decisions/004-grammar-is-the-main-line.md` (recording Mike's
   authorization to resume ADR-002 Step A) and this Step A plan are reviewed for logic in the group
   chat and committed to git (the ADR-004 amendment in its own commit or before any Step B brief is
   issued).
2. The blind author writes the reading rule (threshold and cheap-rung definition) from a brief
   that carries no value of the curve; it is committed.
3. The script that implements §2 is written and tested **on synthetic tables only**; the tests
   include: the mapping read from `run_columns.csv`, not from column names; df 5 and 4; the
   unbalanced one-way ANOVA formula (`ms_between`, `ms_within`, `f_anova`, `sqrt_f_anova`) and the
   canonical-6 `ratio`; the zero within-SD case printed as undefined; a hand-computed 3-checkpoint
   toy table.
4. Only after 1–3 are committed is the script run on the real table (CPU, seconds), on the owner's
   word.
5. The reading rule is applied as written. No result value goes into a commit subject, branch name
   or folder name before the owner's blind review of the run.

## 5. What this file does not decide

Two structural facts the reading rule has to face (Ark, review 2026-10-07):
- **Night and individual are aliased.** The six canonical runs come from nights 1, 2, 2, 3, 3, 4
  and boot sessions A, A, B, B, B, B, so any shift from night to night enters `sd_between`
  unaveraged.
- **The two replicate groups span different nights** (seed 0: nights 1, 1, 5; seed 3: nights 3,
  4, 5), so the pooled `sd_within` mixes two different spreads. Both variances are printed
  separately for that reason.
- If the mean-of-runs estimand is requested later, it has its own null (a mean of three runs
  against single runs), not the one in §2.


- What counts as "told apart" at a checkpoint (blind author).
- Which checkpoint, if any, becomes the cheap rung, or whether the dear estimate stays at the last
  checkpoint (blind author; Ark's D4).
- Anything about new nights or more individuals (paused; ADR-004 amendment of 2026-10-07).
