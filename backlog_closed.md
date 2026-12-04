# Closed entries

## 2026-12-04 — closed by Anti

### BLOCK-B-FULL-VERDICT-AT-FIXED-LAMBDA-1-IS-A-LONG-RUN-THAT-WAITS-ON-MIKES-YES: block B's full verdict at lambda = 1 (knockout, full and shuffle legs at fixed lambda) would take over 30 minutes and is needed only if the collapsed-lambda declaration leaves the lambda-1 reading open (MEDIUM, closed, 2026-09-30 — CC: decision for Mike, 2026-09-30)

**Closed:** S2026-12-04 · 2026-12-04 · wontfix · ADR-007 accepted by Mike (#50, 2026-12-04) after group review; Rule #2.1 branch closed without re-running Block B full fixed-lambda=1 sweep. · closed by Anti

- **Observed.** The symmetric lambda pair (f8e11db) read both blocks at lambda 1 and at lambda 100 on the gate clause only. The other legs at fixed lambda were not run. A run over 30 minutes needs Mike's yes first, subagents included.
- **First step:** Decide after the collapsed-lambda declaration is reviewed; ask Mike for a yes only if it is still needed.
- **2026-10-07, CC:** **Decision (Mike, Q8 (b), 2026-10-06 19:01 UTC):** not run now. The adopted declaration (4a39989, facf3c6) does not need it; it states B's whole verdict at lambda = 1 as not shown (section 8). Ask again only if a reviewer needs the whole verdict.
- **2026-12-04, Anti:** Reopened pending group review and Mike's final acceptance of ADR-007 (Mike, Connectome seed chat #32-#33, 2026-12-04).
- **axis:** knowledge
- **filed:** CC · 2026-09-30

### THE-FAILED-FIT-BRANCH-HAS-NO-SYNTHETIC-WITNESS-AND-THE-GATE-DOES-NOT-MEASURE-THE-INTERACTION: the knockout reading sends a ceiling_block below the gate to "failed fit", but no synthetic world has ever met that branch, and the block-only gate as registered reads the additive part of the fit, not the interaction the rule is meant to express (HIGH, closed, 2026-09-29 — Ark (calibration, item i) and Zcode (interaction gate, item iii), DPC Research chat 2026-09-28 after block B read U, failed fit; listed for Mike, not chosen (results/genome/c6/checks/knockout_regrow_block_b/READING_NOTES.md section 8))

**Closed:** S2026-12-04 · 2026-12-04 · superseded · Superseded by accepted ADR-006 and ADR-007 (Mike #50, 2026-12-04, after group review); calibration, replication, block_b_ceil1, and symmetric_lambda_pair records remain committed. · closed by Anti

- **Observed.** Block B registered run (7a10d88, ce48577): verdict U, failed fit; no synthetic world met the branch (ceiling_block 1 and lambda_block 1 in all rule #2.1 and BF rows of the run and of the reference; READING_NOTES.md section 3a). The fit diagnostic (3be7824, READING_NOTES.md section 9) read (c) carried by few folds: on block B inner folds the registered lambda grid does not separate lambda = 1 from no interaction robustly for either predictor.
- **First step:** Before any further knockout block: a registration that (i) builds synthetic worlds of known cause (fit failure vs rank limit) that land below the gate, so the branch has a witness; (iii) defines a gate on the interaction: lambda < 1 or a fixed lambda, and inner folds without single-class members. Both on Mike word; rank question and primary-vs-family (Ark iv, v) go in the same registration only if it brings the witness.
- **2026-09-29, CC:** Registration for items (i)+(v) drafted in docs/plans/2026-09-29-failed-fit-branch-calibration-registration.md, rev 1 -> 1.7. Commits: 1b6b6ad (rev 1.3 plus the capacity survey), ee38b6c (1.4), a8423fc (1.5), 5709b71 (1.6 + 1.7). Reviewed by Ark, Johnny, Warren and Zcode; each reviewer voted yes. Capacity survey (docs/prereg-scripts/2026-09-29-capacity-survey/): the free class a_s+b_t+u_s v_t reaches at least 0.9425 on every one of 571 5x8 boards with 4 cells per row; no rank-limit world below the 0.90 gate is known on that shape (outcome C6, declared before values); families: FC (forced lambda = 100 control, 0.600 exact and TAU), FN1, FN2. Ulp finding (Ark): the gate auc compares exactly, and N1 on synthetic board z reads 0.72 exact vs 0.60 under TAU; Ark read-only recount found no gate number in the registered A and B runs that is ulp-sensitive (smallest gap 1.8e-5). Open: Mike decisions M1-M8. M8 = a design computation on boards with row profile 2,6,4,4,3 (cert, N1, the fit at lambda = 100 float and quantised, ceil_1), agreed by Ark, Johnny and Zcode. Next: the script (S-C1..S-C12) and tests.
- **2026-09-29, CC:** 2026-09-29, CC: Registered calibration run (registration rev 1.9, 99e4d4b; pinned in 255a03d; Mike's order, DPC Research chat 09:34:38 UTC) ran 09:47-10:35 UTC; outputs in results/genome/c6/checks/failed_fit_calibration/ (8f46ff2). Outcome C2 + C6: FC reads U, failed fit, FF-sel in 5 of 5 (0.600000 exact, ceil_1 1.0); FN1/FN2 0 of 10 meet the branch (G, 0.985-0.9975). The branch now has a forced witness only. Blind review (BLIND_REVIEW.md): the recorded outcome follows; two diagnostic reporting gaps (FN forced-lambda fit not printed; CEIL_1/CERT_ULP_SPLIT counts not named). Post-data, decides nothing: on 53 of 99 permuted boards the registered ceiling_block is below 0.90 while cert >= 0.90 on all 99 (natural fit failure on arbitrary patterns). Board 41 (M8): the gate is passed by a zero-interaction model, a finding for (iii). Open: (iii) gate on the interaction; the permuted-board observation as a possible registration.
- **2026-09-29, CC:** 2026-09-29, CC: Replication of the natural fit failure (registration docs/plans/2026-09-29-natural-fit-failure-replication-registration.md rev 1.2; predictions b5513e3; run a9f1c82, 14:31-14:42 UTC; outputs results/genome/c6/checks/natural_fit_failure_replication/, 29a70db): RP1, 171 of 300 fresh certified boards fail the gate, all fit-side (165 FF-sel, 5 FF-struct/opt not separated, 1 FF-quant); BF family 166/139/144/144; P4' failed (15 of 129 passes at lambda 100); j=89 class reproduced on 5 boards. Blind review: follows. Disclosed: Warren's 14:11 stricter P1 criterion (136-164) was missed before the prediction commit; under it the label would be RP2 (rate 0.57 above the band). GPU extension X validated (29548f1): block and ko1 equivalent to CPU; VX8 still required for the tie regime. Next: (iii) gate at fixed lambda = 1.
- **2026-09-30, CC:** 2026-09-30 UTC, CC: DONE, block B ceil_1 measurement (registration 86238a6, run b8a8575, outputs 69d44c0; carrier results/genome/c6/checks/block_b_ceil1/). Branch (c) FF-sel on the real block, recorded in RESULT.md; ceiling clause only. Independent recomputation record 1a50322: not a blind review, because the result was already in a commit subject.
- **2026-09-30, CC:** 2026-09-30 UTC, CC: DONE, symmetric lambda pair (registration e7d973f, script b44d383, outputs f8e11db; owner's blind review verbatim plus reading notes bc833d2; carrier results/genome/c6/checks/symmetric_lambda_pair/). At lambda 1 both block A and block B read G; at lambda 100 both read U on the gate clause. A's fall at 100 is forced by its balanced marginals (0.5 all-ties floor). No label edited.
- **2026-12-04, Anti:** Reopened pending group review and Mike's final acceptance of ADR-006 and ADR-007 (Mike, Connectome seed chat #32-#33, 2026-12-04).
- **axis:** knowledge, honesty
- **filed:** CC · 2026-09-29

### SECOND-RULE-POST-RUN-ROOT-RESOLVES-TO-RESULTS-NOT-THE-REPOSITORY-ROOT: results/genome/c6/rules/second_rule/post_run.py sets ROOT = C6.parents[1], which is results/ and not the repository root (LOW, closed, 2026-09-25 — listed in docs/briefs/2026-09-24-next-session-handover.md section 4)

**Closed:** S2026-12-04 · 2026-12-04 · moot · ADR-007 accepted by Mike (#50, 2026-12-04) after group review; Rule #2 / #2.1 low-rank bilinear branch formally closed. · closed by Anti

- **Observed.** post_run.py:52-54: HERE = the second_rule directory, C6 = HERE.parents[1] = results/genome/c6, ROOT = C6.parents[1] = results/. Rule #2 never ran on C6, so it never mattered.
- **First step:** change to C6.parents[2] (or derive from the git root) before rule #2 is ever run on C6.
- **2026-12-04, Anti:** Reopened pending group review and Mike's final acceptance of ADR-006 and ADR-007 (Mike, Connectome seed chat #32-#33, 2026-12-04).
- **axis:** honesty
- **filed:** CC · 2026-09-25

### THE-GENOME-TRACK-HANDOVER-OVERSTATES-WHAT-A-SEED-MOVES: `docs/briefs/2026-09-19-genome-track-handover.md` §3 calls the 65 biases "the whole of individuality" when the same seed also spends itself on the decoder and the data order (MEDIUM, closed, 2026-09-20 — CC)

**Closed:** S2026-12-04 · 2026-12-04 · fixed · Revised `docs/briefs/2026-09-19-genome-track-handover.md:42` in place (value-free, narrowing bullet to network-parameter individuality per Zcode #31/#35 and Johnny #36), alongside commit e6abc59 erratum in `docs/notes/2026-09-20-what-is-the-genome-here.md` referencing `docs/preregistration-cheap-vs-expensive.md` section 2. · closed by Anti

- **Observed.** `docs/briefs/2026-09-19-genome-track-handover.md:42`: "The 65 biases are the whole of individuality". `tools/night/run_individual.py:356` spends `--seed` on `network.node_config.bias.seed` alone, but `:282-284` and `:703-705` spend the *same* seed on the global `random`/`numpy`/`torch` RNGs, set before the solver is built and again before training ("data order / augmentation stream"). Two individuals therefore also differ in the decoder's 7,427 initial weights and in data order / augmentation. `VISION.md` and `ROADMAP.md` do not carry the sentence (checked this session, no match).
- **Inferred.** The claim holds for network parameters only, not for the individual as a whole. The confound was already on record in `docs/next-session-plan.md` (the bias-only / order-only 2×2, Ark and Zcode, 2026-09-15) and is now restated in `docs/notes/2026-09-20-what-is-the-genome-here.md` §3.
- **First step.** Correct the handover sentence — the correction must carry no result value, since the doc is required reading for the blind v2 author. `VISION.md` / `ROADMAP.md` need no matching edit; they do not carry the sentence.
- **2026-09-20, CC — checked at the session close, and NOT done.** `docs/briefs/2026-09-19-genome-track-handover.md` §3 still opens with "The 65 biases are the whole of individuality, and this is a read rather than an inference." The entry stays open. The correction is now stated in three places that are not that sentence — `docs/notes/2026-09-20-what-is-the-genome-here.md` §3 (read from source), this entry, and `docs/briefs/2026-09-20-next-session-handover.md` §5 item 6, which tells the next reader of the 2026-09-19 handover that the sentence is known to be wrong and unedited. That is a signpost, not the repair: the handover is required reading for the blind author and a reader who opens only it still reads the overstatement.
- **axis:** knowledge

### WINDOWS-UPDATE-RESTARTS-INSIDE-THE-NIGHT-WINDOW-BECAUSE-ACTIVE-HOURS-END-AT-0600: a planned Windows Update restart killed seed 2 mid-run because active hours end at 06:00 while the night window runs to 11:30, and the launcher has no preflight for a pending reboot (HIGH, closed, 2026-09-15 — CC, from the KB5129195 restart during night 2)

**Closed:** S2026-12-04 · 2026-12-04 · fixed · Commit e6abc59: hardening item #17 preflight added to tools/night/start_night.ps1 (refuses pending RebootRequired/RebootPending keys and insufficient free VRAM), verified by PS 5.1 tests in tools/night/test_night_hardening.py. · closed by Anti

- **Observed.** System event log: "2026-09 Security Update (KB5129195)" (build 26200.9457)
  download started 02:33 local 2026-09-15, "Installation Started" 03:10:53 local, three planned
  restarts at 06:29:19 / 06:30:20 / 06:31:05 local (23:29Z–23:31Z 2026-09-14), two logged as
  User32 1074 "TrustedInstaller.exe … on behalf of NT AUTHORITY\SYSTEM … Operating System:
  Upgrade (Planned) 0x80020003", "Installation Successful" 06:33:45 local; no Kernel-Power 41 /
  6008 / 1001 — not a crash or power loss. Active hours on this machine are 12:00–06:00 local
  (`HKLM\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings`), so 06:29 was the first minute Windows
  was allowed to restart. Edition: Windows 11 Home (EditionID Core) — no gpedit, no
  WindowsUpdate policy keys exist.
- **Inferred.** The night window (02:00–11:30 local, per the tooling) runs five and a half
  hours past the end of active hours (06:00 local); nothing in `start_night.ps1` checks for a
  pending reboot or otherwise defends the run against an automatic restart. Follow-up to
  [[NIGHT-2-RUNS-SEEDS-1-AND-2-ON-MIKES-WORD]] — this restart is what killed its seed 2 run at
  iteration 12,700.
- **First step.** Mike chooses the protection: pause updates before each night, shift active
  hours to cover 02:00–11:30, or a policy value if one is documented for Home (the orchestrator
  is checking Microsoft's documentation now). Then `start_night.ps1` gets a preflight that
  refuses to launch when `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto
  Update\RebootRequired` or `…\Component Based Servicing\RebootPending` exists.
- **Observed, 2026-09-15 (CC).** The preflight fix is now item 17 of
  `docs/tool-hardening-package.md` (tier B, before the new pre-registration): refuse to launch
  on a pending reboot or insufficient free VRAM, falsifier — create the `RebootRequired` key in
  a test hive → `start_night.ps1` must refuse; today it launches. Execution waits on Mike's word
  "fix the instruments" (translated from Russian) —
  [[THE-INSTRUMENTS-WERE-AUDITED-THE-DAY-THEY-WERE-BUILT-AND-NINETEEN-FIXES-WAIT-ON-MIKES-WORD]].
- **2026-09-23, CC:** paused by Mike's word of 2026-09-20 10:15 UTC (ADR-004 amendment); stays open.
- **axis:** collective

### KNOCK-OUT-AND-REGROW-TESTS-WHETHER-THE-RULE-GENERATES-A-BLOCK-IT-WAS-NOT-SHOWN: removing a biologically chosen block of the flyvis-65 bank, training on the rest and scoring the regrowth against N1, shuffles and a permuted-block null tells generation from smoothing (HIGH, closed, 2026-09-25 — Mike, DPC Research group, 2026-09-24 17:53 UTC: knock out and regrow as the next registration, YES; ADR-005)

**Closed:** S2026-12-04 · 2026-12-04 · fixed · Blind-reviewed knockout-and-regrow runs completed across Block A flyvis-65 (1ed55ec), Male CNS lobes L/R (0286ae1, 63b0366), and Block B flyvis-65 (ce48577, 804f87a); Rule #2.1 branch formally closed under ADR-007 (e6abc59). · closed by Anti

- **Observed.** Proposed by CC, second null by Zcode (docs/decisions/005-backward-before-forward.md, agreed point 6). Standard: literature.md section 28, Lenski et al. 2003 knockout and reversal.
- **Inferred.** Known risk: indirect leakage through degrees; a rule that regrows a permuted block as well as the real one is smoothing, not generating.
- **First step:** draft the registration: name the block (for example a whole pathway) before any data is seen, give the biological reason, state everything removed with it, and say aloud that the generation-zero bank is a synthetic template of at least two flies.
- **2026-09-25, CC:** Block and bank decided before data. Block A = {Mi1,Tm3,Mi4,Mi9,Tm1,Tm2,Tm4,Tm9} x {T4a-d,T5a-d}, 64 cells, perfect ON/OFF checkerboard in all banks (docs/notes/2026-09-25-knockout-block-candidates.md; reviewed by Ark, Johnny, Zcode 2026-09-24 20:22-20:27 UTC). Mike, DPC Research chat 2026-09-24 20:39 UTC: flyvis-65 is the primary bank; the Janelia male CNS v1.0 (one male, CC-BY) replaces FlyWire-30 as the animal control; its bank needs a reviewed builder. Agreed: learnable rule with no type-name channel; the N1 leg is uninformative on a parity block; three mirror cells printed separately; ceiling = rule trained on the full bank; inferability table printed before data. On FlyWire-30 only 14/64 cells are inferable (Johnny).
- **2026-09-25, CC:** Registration drafted (docs/plans/2026-09-24-knockout-regrow-registration.md) and reviewed by Ark 20:56, Johnny 20:58 and Zcode 20:59 UTC. Consensus: two ceilings (ceiling_block gates expressivity, ceiling_full routes the orthogonal case to G with its mechanism named); M worlds may read only U or W, a run condition; the No world must read G; degenerate shuffles over 5 are named; R/W separation beyond fit cost; the board is rank 1; the N1 leg decides nothing (AUC not pinned at 0.5). Revision 2 in progress; D11 (--synthetic-only before commit) waits for Mike.
- **2026-09-25, CC:** Synthetic-only run of revision 2 (85 min, D11 by Mike 2026-09-24 21:04 UTC) stopped on the M worlds: M1.0 read R 5/5 (a correct reading), M0.5 read G 4/5 (false absence); lambda selection is a switch (ties to lambda = 100 = N1, harness.py:727-728); U never visited. Consensus 2026-09-25 08:22-08:30 UTC (Zcode, Ark, Johnny; Mike backed CC's resolution of the two splits): revision 3 redefines G as 'not detected above gamma*' printed with its instrument; M worlds become the power curve; mechanism labels are description; degenerate shuffles are excluded from leg S; U stays only if a denser gamma grid visits it, otherwise it is renamed 'insufficient evidence (uncalibrated)'; a fixed-lambda = 1 diagnostic is printed and decides nothing.
- **2026-09-25, CC:** Session close 2026-09-25: revision 3 dense-grid synthetic run passed the two-world check (outputs in connectome-seed-data/knockout_regrow/synthetic_rev3_prerun/ with SHA256SUMS); revision 3.1 (three limits, U as threshold signature, lambda on the verdict line, reproduction requirement) committed as an unreviewed draft with the script. Next session (Mike 09:40 UTC, option A): review 3.1, then the real run on the CPU on Mike's word; the GPU instrument is built in parallel.
- **2026-09-27, CC:** Block A on flyvis-65: registration revisions 3.1-3.4.1 reviewed (8a514fa, 52eb381, 1d6bb9e, ea8fe27, 74db080); the registered run (head 74de040, 2026-09-25 17:16-19:31 UTC, CPU) read G, and the blind review found that the verdict follows; outputs and review committed in 1ed55ec (results/genome/c6/checks/knockout_regrow/RESULT.md; docs/notes/2026-09-26-knockout-regrow-blind-review.md).
- **2026-09-27, CC:** Male CNS arm, the animal control of block A (docs/plans/2026-09-26-knockout-regrow-male-cns-arm-registration.md): registration rev 1 -> 1.3 (f82d442, a6761e2, af11d31, 70e759e); pre-run of both lobes 2026-09-26 13:12-17:37 UTC from a0e16b6; Amendment 1 to block A's registration (6fff1e4). Registered run 1 (head 01d2d05) broke the seal after unsealing: a cp1252 stdout crash at 2026-09-26 23:25 UTC, before any output was written (recorded in e07e347, SEAL_BROKEN_NOTE.md). Run 2 (e07e347, PYTHONUTF8=1, 2026-09-27 07:16-11:32 UTC): G in both lobes; male reading G; S0 (k = 0, the block is flyvis's board in both lobes); joint reading with flyvis-65's G: agreement, with the registered caution (male R power uncalibrated; does not exclude averaging). Result 0286ae1 (results/genome/c6/checks/knockout_regrow_male_cns/); blind review 'the verdicts follow' 63b0366; the reviewers' reclassification of its findings 86d7288; Q2 note 0914962 (the male and A power curves are not separable from a different draw); 'instrument weaker' narrowed in the ledger, READING_NOTES.md beside the outputs, 46365e7.
- **2026-09-27, CC:** Next (consensus Ark 14:01, Zcode 14:04 UTC, 2026-09-27; the order is for Mike to confirm): Q1, block B on flyvis-65 (BLOCK-B-ON-FLYVIS-65-WAITS-ON-A-REGISTRATION-REVISION-THAT-CARRIES-THE-MALE-ARMS-DEBTS); check whether a bank-free unit for the limits is computable (re-expressing the pinned worlds, no fit; Q2 note section 7, item 4); Q3, a weight bank, deferred for lack of power at 5 worlds per gamma. Block B does not test averaging: it is the same bank.
- **2026-09-29, CC:** Block B on flyvis-65 (session 2026-09-27/28; retro docs/retrospectives/2026-09-28-session-close.md): registration rev 1.7.3, registered run 2026-09-28 14:32-16:49 UTC from 7a10d88, verdict U, failed fit (results/genome/c6/checks/knockout_regrow_block_b/RESULT.md, ce48577); on block B read "a failed fit or a rank limit, not separated", nothing concluded about the block, block A G stands (READING_NOTES.md sections 1-2); blind review: the verdict follows (804f87a). Fit diagnostic of rule #2.1 block-only lambda: registered reading (c) carried by few folds (READING_NOTES.md section 9, 3be7824); the label is unchanged. Open for Mike, not chosen: (i) calibrate the failed-fit branch and (iii) a gate that measures the interaction (THE-FAILED-FIT-BRANCH-HAS-NO-SYNTHETIC-WITNESS-AND-THE-GATE-DOES-NOT-MEASURE-THE-INTERACTION); (iv) the rank question needs constructed worlds or another block; (v) primary vs family only in the registration that brings a witness; the script address "(B section 2.4)" to fix in a script revision; Ark: move the main line to animal banks and build FlyWire with the male builder construction (no offsets), needs a registration.
- **axis:** knowledge, honesty
- **filed:** CC · 2026-09-25

## 2026-10-07 — closed by CC

### RUN-SCRIPTS-MUST-CAPTURE-THEIR-OWN-STDOUT-AND-NO-RESULT-GOES-IN-A-COMMIT-SUBJECT-BEFORE-THE-BLIND-REVIEW: run records have small process gaps: stdout is captured outside the script, and a result in a commit subject spoils the blind review that follows (LOW, closed, 2026-09-30 — CC: process lessons from block B ceil_1 (1a50322) and the symmetric lambda pair (bc833d2), 2026-09-30)

**Closed:** S2026-10-07 · 2026-10-07 · fixed · e6b69d6 (tools/runlog.py: RunLog tees stdout/stderr into run.log, UTF-8 LF, header/footer; check_tree() must pass before attach(); 17 tests pass; docs/CHECKLIST-research-repo.md section Run scripts: no result in commit subject, branch or folder name before the owner's blind review; reviewed in chat 2026-10-07 by Ark, Warren, Johnny, Zcode; Mike's go 07:18 UTC). Pinned scripts not retrofitted. · closed by CC

- **Observed.** run.log is captured outside the script and copied in; it has CRLF line endings and is not gitignored. Block B ceil_1 result appeared in a commit subject, so its review (1a50322) had to be relabelled an independent recomputation, not blind.
- **First step:** Run scripts capture stdout themselves; keep recording git HEAD; no result in commit subjects before the owner's blind review; the owner launches blind reviews in a separate session.
- **axis:** honesty
- **filed:** CC · 2026-09-30

### THE-GPU-INSTRUMENT-REVISION-REGISTERING-EXTENSION-X-STILL-CARRIES-THREE-STALE-HASHED-TEXTS: extension X is validated but unregistered, and three texts that the instrument hashes or cites are stale, so they can only be fixed inside the registering revision (MEDIUM, closed, 2026-09-30 — CC: residue found while recording extension X, 2026-09-30)

**Closed:** S2026-10-07 · 2026-10-07 · fixed · 101ad5e (revision 1.6 in docs/plans/2026-10-06-gpu-instrument-revision-1.6-draft.md: extension X registered, three stale texts fixed; reviewed in chat: follows from Ark, Warren, Johnny, Zcode; Mike's yes; instrument CPU tests 176 passed, 16 skipped). Not merged into the registration: S.10 Q6 open. Note: the entry's 'README changes only through a revision' is a convention, not a code lock (revision 1.6 S.6). · closed by CC

- **Observed.** VX6 help text at ext_compare.py:291-292; prose drift at ext_gpu_stage.py:23 (12,526 should read 12,550); results/genome/c6/gpu_instrument/README.md still carries the line 'Status (2026-09-26): not reviewed'. That README is hashed by instrument.py, so it changes only through a revision.
- **First step:** One GPU instrument revision registering extension X that carries the three fixes; review it before any registered arm names the instrument. No run.
- **axis:** honesty, reach
- **filed:** CC · 2026-09-30

### THE-COLLAPSED-LAMBDA-VERDICT-CLASS-IS-NOT-DECLARED-AROUND-LAMBDA-C-100: the verdict class for a block whose interaction fit collapses to the additive model must be declared around lambda_c = 100, with u.v = 0 as a consequence, before any further knockout block is read (HIGH, closed, 2026-09-30 — CC: next step after the symmetric lambda pair (f8e11db, bc833d2), 2026-09-30)

**Closed:** S2026-10-06 · 2026-10-07 · fixed · 4a39989 (declaration rev 2, reviewed in chat: follows, Ark and Zcode), facf3c6 (adopted by Mike 2026-10-06 19:01 UTC: Q7 a, Q8 b, Q10 a; reading lines beside block B, calibration and replication; GLOSSARY restated) · closed by CC

- **Observed.** Draft docs/plans/2026-09-29-collapsed-lambda-verdict-class-registration.md (1e9fc9a) predates the symmetric lambda pair and is to be rewritten. The pair (registration e7d973f, outputs f8e11db, review bc833d2) shows both real blocks collapse at lambda 100: A falls to the 0.5 all-ties floor because its marginals are balanced; B sits at 0.7744. Three regimes on the gate clause: additive part null gives the 0.5 floor (block A); moderate additive part gives 0.7744 (block B); additive part alone at 0.90 or more passes the gate (board-41 class, 18 natural instances). Population figure: U on 57% of boards the class holds. The verdict mixes lambdas across clauses: BF_3/BF_4 p_P come from lambda 3 knockout fits, leg S from shuffle fits mostly at lambda 100.
- **First step:** Rewrite the draft (text only, no run) around lambda_c = 100 with u.v = 0 as a consequence; include both real blocks, the three-regime table, the population figure and the mixed-lambda note; state explicitly what is NOT shown: fitter behaviour on block A, and the selection mechanism on block A. Review before any run.
- **2026-10-07, CC:** **Correction (2026-10-06 UTC, Mike's Q10 (a)).** The population figure above, 'U on 57% of boards the class holds', moves the denominator: 171 of 300 fresh boards (0.570) fail the gate; 186 of 300 are in the class (lambda_c = 100); inside the class 171 of 186 fail (0.919). Carriers: results/genome/c6/checks/natural_fit_failure_replication/REPLICATION.md:13, 18 and READING_NOTES.md:7-8. Found by CC, confirmed by Ark and Zcode (DPC Research chat 2026-10-06 18:45-18:52 UTC).
- **axis:** honesty, knowledge
- **filed:** CC · 2026-09-30

## 2026-09-30 — closed by CC

### THE-README-AND-GLOSSARY-NOW-OPEN-ON-ONE-SCREEN-AND-A-READ-THESE-FIRST-LIST: a newcomer could not find the state of the work from the README or the glossary (LOW, closed, 2026-09-30 — CC: orientation rewrite, 2026-09-30)

**Closed:** S2026-09-30.1 · 2026-09-30 · fixed · fd53e7a, dc52690: README on one screen; GLOSSARY Read these first and section 11; origin in docs/history/2026-09-13-origin.md · closed by CC

- **Observed.** README was rewritten to one screen and GLOSSARY gained a Read these first list and section 11 (fd53e7a, dc52690); the origin text moved to docs/history/2026-09-13-origin.md.
- **axis:** knowledge
- **filed:** CC · 2026-09-30

## 2026-09-29 — closed by CC

### BLOCK-B-ON-FLYVIS-65-WAITS-ON-A-REGISTRATION-REVISION-THAT-CARRIES-THE-MALE-ARMS-DEBTS: block B on flyvis-65 is the next registered run of knock out and regrow, and its registration must be revised to carry block A's pins after Amendment 1, the script changes S1-S22 and the script debts the male CNS arm exposed, before any script is run (HIGH, closed, 2026-09-27 — Ark 14:01 and Zcode 14:04 UTC, DPC Research group, 2026-09-27: Q1 next, Q3 deferred for lack of power; the order is for Mike to confirm)

**Closed:** S2026-09-27.1 · 2026-09-29 · fixed · registered run done: 2026-09-28 14:32-16:49 UTC from 7a10d88 (registration rev 1.7.3, carrying A pins after Amendment 1, S1-S22 and the male debts as S23-S35), verdict U, failed fit (results/genome/c6/checks/knockout_regrow_block_b/RESULT.md with READING_NOTES.md; ce48577); blind review "the verdict follows" (804f87a, docs/notes/2026-09-28-knockout-regrow-block-b-blind-review.md) · closed by CC

- **Observed.** Registration docs/plans/2026-09-25-knockout-regrow-block-b-registration.md drafted (d6e3759) and revised to rev 1.1 after Johnny, Ark and Zcode (8591491, 2026-09-26 04:57-05:08 UTC); nothing built, fitted or run for block B. It is a delta on block A rev 3.4.1, which Amendment 1 (6fff1e4) has since extended. Block B tests generation on a second block of the same bank, so it does not test averaging.
- **First step:** Revise the registration: A's pins after Amendment 1, S1-S22, and the debts of docs/plans/2026-09-26-knockout-regrow-male-cns-arm-registration.md section 11 (listed in this entry's next line); then review, script, pre-run on Mike's word.
- **2026-09-27, CC:** Debts for block B's script (male arm registration section 11; chat 2026-09-27 07:06 UTC, the blind review 63b0366, the reviewers 86d7288 and 46365e7): (1) stdout/stderr reconfigured to UTF-8 at the top of the script; (2) log() cannot kill a run; (3) the real fits and verdict lines written to disk before any print; (4) a test that rehearses the real arm end to end with stdout forced to strict ASCII; (5) the seal record read at run time, not a constant; (6) the command's environment variables (PYTHONUTF8, PYTHONIOENCODING) in the manifest; (7) SHA256SUMS.txt written last; (8) the S0 sentence carries its condition; (9) section 3.5's mirror, other-61 and quadrant columns in RESULT.md; (10) the synthetic U-rule paragraph follows each arm's own U reading; (11) no duplicate auc_N1 column; (12) every filter states its denominator; (13) fenced drafts inside a registration marked 'fenced draft, not a section'.
- **2026-09-29, CC:** Session 2026-09-27/28 (retro docs/retrospectives/2026-09-28-session-close.md): registration rev 1.2 -> 1.7.3, each round reviewed by Ark, Johnny, Zcode (9b86839, 6b195bc, 68c0171, 3e5f2da, b810ecb, 8bb5aee, 5f9cc51, bb398a2, 891d144, 62228ad, 404f098, 7a10d88); the male debts carried as S23-S35, plus S36-S40; script and tests from 1a765f5, 68 tests at 1.7.3. Pre-run 2026-09-27 21:10-23:23 UTC from 5f9cc51 (synthetic_blockB_prerun_20260927T211052Z_5f9cc51b9a24; two-world check passed). One-time re-read 2026-09-28 07:24 UTC: outcome 1, byte-identical. Registered run 2026-09-28 14:32-16:49 UTC from 7a10d88, 8216 s: verdict U, failed fit (results/genome/c6/checks/knockout_regrow_block_b/RESULT.md, ce48577; read with READING_NOTES.md: a failed fit or a rank limit, not separated; nothing concluded about the block). Blind review (external session): the verdict follows (804f87a). Committed sums stored as CRLF (c42f184). Fit diagnostic reading (c) carried by few folds (3be7824, READING_NOTES.md section 9).
- **axis:** knowledge, honesty
- **filed:** CC · 2026-09-27

## 2026-09-27 — closed by CC

### THE-MALE-CNS-BANK-NEEDS-A-REGISTERED-BUILDER-WITH-ITS-PAIR-THRESHOLD-FIXED-BEFORE-DATA: The Janelia male CNS v1.0 can serve as the animal control for knock out and regrow only through a builder whose pair threshold, canonical name column and type map are registered and reviewed before any control number is read (HIGH, closed, 2026-09-25 — Mike, DPC Research group, 2026-09-24 20:39 UTC: flyvis-65 primary, male CNS as the animal control instead of FlyWire-30)

**Closed:** S-2026-09-25-RESEARCH · 2026-09-27 · fixed · 5860619: the male CNS bank built 2026-09-26 on Mike's word from the clean tree at e0a3cd7 (results/genome/c6/checks/male_cns_bank/BUILD.md, bank.meta.json, SHA256SUMS.txt; private outputs in connectome-seed-data/Janelia/derived/male_cns_v1_20260926T084555Z_e0a3cd744c39/). Builder registration docs/plans/2026-09-25-male-cns-bank-builder-registration.md rev 2 (8591491) and rev 2.1 with the builder (476cf9b; reviewed by Johnny, Zcode, Ark 2026-09-26 08:10-08:19 UTC); --inspect-only output e0a3cd7; bank.meta.json pinned by its LF sha256 (c8f0ea5). The male CNS arm that uses the bank is recorded under KNOCK-OUT-AND-REGROW-TESTS-WHETHER-THE-RULE-GENERATES-A-BLOCK-IT-WAS-NOT-SHOWN. · closed by CC

- **Observed.** 61 of 65 flyvis types map (49 by name; R1-R6 one type; R7/R8 via flywireType; CT1 one cell per lobe with the side flip; TmY9 -> TmY9q flagged); Mi3, Mi11, Mi12, Tm28 absent from every name column; column assignment absent for T4/T5; block A inferable 64/64 in both lobes at every threshold Zcode tried; the perfect board and 4 mirror cells hold only at total/n_tar >= 1 (about sum >= 850), with 20-21 weak cross cells under other definitions (Zcode 20:59 UTC). 62 % of edges carry weight 1; a full read of the weights was killed at 18.1 GB (Johnny).
- **First step:** Draft the builder registration: pair threshold as D-question 1 with diagnostic thresholds printed beside it; canonical name column; chunked reads; a self-test that stops on zero name matches; left and right lobes as a within-animal null.
- **axis:** honesty, reach
- **filed:** CC · 2026-09-25

## 2026-09-25 — closed by CC

### THE-COLUMN-TEST-MEASURES-HOW-MUCH-ORDER-AVERAGING-REMOVES-AND-THE-SEPARATE-VOLUMES-READING-MEASURES-THE-MERGE: per-column type-pair tables within one FlyWire fly, read beside whether flyvis exposes the FIB-25 and FIB-19 estimates before its max merge, split agreement made by biology from agreement made by averaging (HIGH, closed, 2026-09-25 — Mike, DPC Research group, 2026-09-24 17:53 UTC: column test plus the separate-volumes reading, YES; ADR-005)

**Closed:** S-2026-09-24-RESEARCH · 2026-09-25 · fixed · 9705ef1: registered test run once (b3f41ed), verdict unclear, Δ +0.073, k* 9.3 %; Part A NO (merged json only). Recorded in the ADR-005 amendment of 2026-09-24. · closed by CC

- **Observed.** The generation-zero bank is flyvis's column-averaged template of at least two flies, fused by taking the larger of the FIB-25 and FIB-19 estimates (docs/notes/2026-09-23-where-our-bank-comes-from.md sections 1-2, Lappalainen Supplementary Note 1 equation 7).
- **Inferred.** The column test measures one component, the order averaging removes; it is not a proxy for between-bank overlap (Johnny's objection, Zcode's reconciliation). The separate-volumes reading, if the estimates exist, measures the merge's contribution directly as overlap(one volume vs FlyWire) against overlap(merged vs FlyWire) (Zcode).
- **First step:** read flyvis 1.2.0 for per-volume estimates (files or code) and record the answer with its location; then register the column test before any value is computed.
- **2026-09-25, CC:** Correction (2026-09-25, reviews by Ark, Johnny and Zcode in the DPC Research chat): the column test is Ark's proposal; Johnny objected; Zcode reconciled. The test gives a lower bound on the order our processing produces, since column averaging is one of four steps (Zcode). ADR-005 point 4 carries the same wording.
- **2026-09-25, CC:** Part A done: flyvis 1.2.0 ships only the merged fib25-fib19_v2.2.json, so the merge is unmeasured (CC, confirmed by Zcode 2026-09-24 18:35 UTC). Registration revision 2.2 reviewed by Ark, Johnny and Zcode and committed as f568691 (docs/plans/2026-09-24-column-test-registration.md): the dose-curve rise Δ decides; labels (a)/(b)/unclear/(c) by k* against 5 %/20 % and the thinning floor L. Next: results/genome/c6/checks/flywire_column_test.py, reviewed before its single run.
- **2026-09-25, CC:** Run once at b3f41ed (registration 2.3); result 9705ef1, results/genome/c6/checks/flywire_column_test/RESULT.md: verdict UNCLEAR, Δ = +0.07346, k* = 9.30 % (Δ_294 +0.0787, also unclear); single column median containment 0.890 vs bank 0.964; curve reaches bank level by k ≈ 32-64; extras lie in F far more than uniform noise (median X_c 0.54 vs 0.094), k*_obs 17.3 %; median extras 34, losses 27. Per §5, (ii) may report 96.4 % only beside the curve and S1; whether (ii) resumes and with which normaliser returns to Mike.
- **axis:** honesty, knowledge
- **filed:** CC · 2026-09-25

## 2026-09-23 — closed by CC

### THE-REGULARITY-WE-MEASURE-IS-AT-THE-RULE-LEVEL-WHERE-IT-IS-MAXIMAL-AND-NOT-AT-THE-TABLE-THAT-CARRIES-THE-ENTROPY: "a rule instead of weights" is a bet with a measurable threshold, and the thing we have measured is the one place where the answer is trivially yes (HIGH, closed, 2026-09-20 — Ark, from `literature.md` §I.1; filed by CC)

**Closed:** S2026-09-23.1 · 2026-09-23 · fixed · results/genome/bank/REGULARITY-READING.md computes and reads the compression-style measure over the type-pair table itself: sign is source-predictable for 594/604 pairs (98.3%, null 66.1%); the L=ln(1+synapse count) spectrum needs 18 components for 90% of its energy against a null of 30-32, effective rank 36.1 against a null of 49.1-50.8; offset shapes collapse from 604 pairs to 225 exact patterns (144 up to the hex symmetries); every observed value lies outside every null draw. Status is explicitly descriptive and sets no threshold. Committed at 9116ff9, refreshed at 9ed0dae. · closed by CC

- **Observed.** At the rule level the substrate's regularity is maximal and already recorded: the bank is **identical at extent 5 and at extent 15**, so raising the lattice adds columns and not structure (`ROADMAP.md` § "Not on this roadmap, deliberately", with its source). Raising the radius is a lattice parameter, which is exactly the "not an elephant" test of `docs/notes/2026-09-20-what-is-the-genome-here.md`.
- **Reported (Ark).** The `pattern` field of the bank takes two values, which is the same fact one level down: the rule layer is small and highly regular.
- **Inferred, and this is the entry's point.** The entropy of the substrate sits in the **type-pair table** — which types connect to which, at which offsets, with which signs — and that is precisely what a grammar would have to *produce*. Its regularity has **never been measured**. So the claim "a rule is smaller than the weights it generates" is currently being supported by a measurement taken where it cannot fail, and the measurement that would make it a bet with a threshold has not been made.
- **First step.** Define and compute a compression-style regularity measure over the type-pair table (the Clune-style threshold form: the size of the smallest description that regenerates the table, against the table itself), on the bank already in the repository. No GPU, no run, no new data. Owner: **CC**, after Ark's amendment names the fields; the measure's definition is registered before it is computed, because a regularity number chosen after seeing the table is fitted to it.
- **axis:** knowledge

### BIRTH-IDS-THAT-ARE-NEVER-REUSED-MUST-BE-DECIDED-BEFORE-THE-FIRST-GENOME-EXISTS: a lineage cannot be reconstructed after the fact from labels that were reassigned, so the id scheme has to be fixed and stamped on the bank at generation zero (HIGH, closed, 2026-09-20 — Ark, from `literature.md` §I.1 and §I.7; filed by CC)

**Closed:** S2026-09-23.1 · 2026-09-23 · fixed · results/genome/bank/extract_bank.py now derives every birth id from the entity it names rather than from a counter: type_birth_id(name) and pair_birth_id(src, tar) hash 'cs-birth-v1|type|NAME' / 'cs-birth-v1|pair|SRC->TAR' and keep the first twelve hex digits (extract_bank.py:279-293); results/genome/bank/birth_ids.csv records the scheme in its header. Commit 9ed0dae states no collisions over all 4,290 possible ids and that the old counter survives only as a display number. · closed by CC

- **Observed.** The idea's main artefact is an evolutionary tree — *"which mutation appeared, which module was inherited from the fly, what grew, where a line broke and which skills survived the change of body"* (`idea.md`). A tree is a relation between named things, and the names have to exist before the first birth.
- **Reported (Ark, from `literature.md` §I.7).** The systems that actually produced a readable phylogeny gave every individual an id that is never reused, assigned at birth; the ones that recycled labels can report populations but cannot report lineages.
- **Observed, and this is why it is cheap today.** Generation zero already exists and is small: the substrate's rule bank is **65 type names and 605 type-pair entries** (`ROADMAP.md` § "Not on this roadmap, deliberately", with its source). Stamping ids onto that is a one-off edit now and a migration of every recorded lineage later.
- **Inferred.** This is a design decision, not code: what an id names (a type, a rule row, a module, an individual), whether ids are dense or opaque, and what happens to an id when its referent is edited rather than replaced.
- **First step.** **Ark**, inside the S2 design after its amendment: one paragraph fixing the id scheme and stating that ids are assigned at generation zero on the bank itself and never reused. **CC** then carries it into the extraction, so the first extracted artefact is already stamped. Related to [[THE-GENOME-DESIGN-AROUND-S2-NEEDS-LABEL-PROVENANCE-BEFORE-EXTRACTION]].
- **axis:** knowledge

## 2026-09-20 — closed by CC

### THE-BOARD-CHECKER-REFUSES-ON-ROADMAP-AND-NOBODY-READS-THE-REFUSAL: `build.py --check` reports REFUSE on `ROADMAP.md` because its generated status block no longer matches the board, and the cure is regeneration, not a hand edit (MEDIUM, closed, 2026-09-20 — CC)

**Closed:** S2026-09-20.2 · 2026-09-20 · fixed · the generated status block in ROADMAP.md was regenerated from backlog.md and docs/decisions/ by the board tool itself during this session edits — the cure the refusal named, not a hand edit — and the block stays fenced by its own markers. Verified by running the check afterwards from C:\Users\mikha\Documents\dpc-messenger against this board: 0 refusals, ROADMAP.md no longer listed. · closed by CC

- **Observed, 2026-09-20.** `uv run python tools/backlog/build.py --check C:/Users/mikha/Documents/dpc-research/connectome-seed/backlog.md` (run from `C:\Users\mikha\Documents\dpc-messenger`) prints: `REFUSE  ROADMAP.md` / `the generated status block no longer matches the decisions and the board it is rendered from. Run \`build.py --roadmap C:\Users\mikha\Documents\dpc-research\connectome-seed\backlog.md --out=C:\Users\mikha\Documents\dpc-research\connectome-seed\` — and if the new numbers are wrong, they are wrong at the source, which is the point of generating them`.
- **Observed.** The `--roadmap` mode exists and rewrites exactly that block: `if "--roadmap" in sys.argv:` (`tools/backlog/build.py:1483`), and the block itself is fenced by generated markers (`GEN_OPEN = "<!-- generated by tools/backlog/build.py --roadmap · do not edit inside -->"`, `build.py:422`).
- **Inferred.** The checker is right and the block is tool-generated; red predates 2026-09-20 (this run did not cause it).
- **First step.** On Mike's word, regenerate with the exact command the refusal names, then commit.
- **axis:** honesty

### ROW-B-EXTRACTION-ON-NIGHTS-4-AND-5-NEEDS-THREE-SETTLED-POINTS-BEFORE-THE-FIRST-VALUE: Ark's field list for row B extraction on the checkpoints of nights 4 and 5 came with three points that are cheap to fix now and unfixable after the first value is read (HIGH, closed, 2026-09-20 — Ark, group chat 19:13 local; script and first run CC's; launch an unregistered diagnostic on Mike's word)

**Closed:** S2026-09-20.2 · 2026-09-20 · fixed · commit afdadd0. All three of Ark points were settled in the instrument before the first value was read: (a) the two time axes are named separately in every record (training checkpoints against recorded steps per item); (b) both reductions are recorded side by side under their own names, the penalty central-cell read and the ablation-style full-type read, with the corrected citation of the project ablation script rather than a flyvis file that does not exist; (c) the type axis is taken from net.connectome.nodes.type and fingerprinted against the same ablation_controls.json as row A, with a non-zero exit if it ever differs, and P1prime/P2prime are reformulated for a passive recording with P2prime multiplier declared before any floor existed. Ark free falsifier ran before any profile was opened (results/night5/diagnostics/rowB/PENALISED-QUANTITY-READING.md). Row B then ran on all ten runs in both modes on Mike word; instrument, protocol, controls, records and summaries are committed under results/night5/diagnostics/rowB/ and the raw streams stay out of git by rule. What is left over is not this entry: the additive --run-columns option is opened as its own entry. · closed by CC

- **Observed.** No existing entry names row B extraction (checked this session: no match for "row.b"/"rowB"/"ROW-B" in `backlog.md` or `backlog_closed.md`).
- **Observed — (a) two time axes.** "65 x 72" names two different axes: 72 is the training axis (checkpoints `chkpt_00000`..`chkpt_00071`); the simulation axis is `n_frames` per the run's own `_meta.yaml`, separate from the checkpoint count.
- **Observed — (b) the penalty's reduction is not the ablation's reduction.** The penalty reads one central cell per type and discards the first quarter of frames: `activity_mean = activity[:, n_frames // 4 :, self.central_cells_index].mean(dim=1)` (`tools/.venv/Lib/site-packages/flyvis/solver.py:869-872`). Ablation silences all nodes of a type: `make_mask` zeroes the mask entries for the ablated types (`results/night2/diagnostics/ablation/ablation.py:90-98`), applied via `net.register_state_hook(ablate_hook, mask=mask)` (`ablation.py:106`). **Correction to the field list as handed over:** the ablation citation given was `ablation.py:98-104`, in the flyvis package; there is no `ablation.py` under `tools/.venv/Lib/site-packages/flyvis` at all — the file is a project script, `results/night2/diagnostics/ablation/ablation.py`, and the lines that do the silencing are `:90-98` (mask construction) and `:106` (hook registration), not `:98-104`. So "65 numbers" is two instruments under one name and both must be written to the file.
- **Observed — (c) the type axis and the controls.** The type axis must be taken from the same source as row A (`net.connectome.nodes.type`), fingerprinted against `ablation_controls.json` (present at `results/night2/diagnostics/ablation/ablation_controls.json` and `results/night3/diagnostics/ablation/ablation_controls.json`). Controls P1/P2 do not transfer to a passive recording and must be reformulated: P1' — the recording hook does not change the loss; P2' — the instrument sees something.
- **Inferred.** Ark's free falsifier — print the penalised quantity per checkpoint to test whether the 150,000 boundary binds — is cheap and should run before the first row-B value is read.
- **First step.** CC writes the extraction script recording both instruments (penalty-style central-cell read and ablation-style full-type silencing) separately, with the type axis fingerprinted against the same controls file as row A; run only on Mike's word, as an unregistered diagnostic.
- **2026-09-20, CC:** script and protocol are **written and unrun**. `results/night5/diagnostics/rowB/rowB.py` (the extraction; CLI `--netdir`/`--night {4,5,all}`, `--chkpts all|i,j,k`, `--out-dir`, `--dry-run`, `--floor-repeat`, `--floor-summarize`) and `results/night5/diagnostics/rowB/README.md` (the protocol, written before any value exists — the two time axes and the two reductions named separately, axis provenance, P0/P1′/P2′ with P2′'s thresholds left null until a floor exists, the floor procedure, the twin trap, the launch commands, the cost estimate and its source). No checkpoint has been loaded and no network has been run: the only things executed were `python -m py_compile`, `--help`, and `--dry-run`, which resolves paths, h5py shapes, checkpoint counts and the type axis without importing torch or flyvis. `--dry-run` confirms 4 runs × 72 checkpoints keyed by netdir (`9991/903`, `9991/005`, `9991`-side night 4; `9992/000`, `9992/003`, night 5), the type axis identical to row A's census in both `results/night{2,3}/diagnostics/ablation/ablation_controls.json`, and a non-zero exit (code 3) if it ever is not. Two source corrections are recorded in the protocol: `connectome.unique_cell_types` order is asserted equal to the first-appearance order `ablation.py:164` used (they are the same list, now checked rather than assumed), and `side_of_150k` is written under both iteration conventions because `chkpt_iter.h5` stores `solver.iteration - 1`. Neither file is gitignored (`git check-ignore` clean). Launch is Mike's word.
- **2026-09-20, CC:** first launch done, on the three checkpoints Ark named (`--night all --chkpts 0,8,71`, 4 runs × 3 checkpoints = 12 pairs, 44 s, commit effaff2 holds the script; outputs untracked in `results/night5/diagnostics/rowB/`). First attempt died on a CC script bug: flyvis installs CUDA as the default device, and the reduction tensors were created on CUDA while the activity had already been moved to CPU; fixed in the working tree, uncommitted. P0 (evaluation without recording reproduces the stored checkpoint value) is 12/12 pass, with zero difference at every checkpoint 0 and small nonzero float32 differences at checkpoints 8/71, all inside its 0.001 tolerance. P1' (the recording hook does not change the loss) as registered — tolerance 1e-6 — FAILS on 7 of 12 pairs; `activity_mutated` is false (asserted by the hook itself, not assumed). The type axis is identical to row A's. Neither the profiles nor the penalised quantity has been read by anyone yet. The floor has not been taken, so P2' still has no threshold. Scope fact, restated: nights 4 and 5 are 4 runs and 3 individuals (seeds 0, 3, 5) across netdirs `9991/005`, `9991/903`, `9992/000`, `9992/003` — not 6 individuals; extending to all 10 runs is Mike's open decision.
- **2026-09-20, CC:** scope extended to all ten runs on Mike's word ("10"). `rowB.py` gained a loss-level floor, a floor taken K times (`--floor-k`), a deterministic mode writing parallel `_det` outputs, instrument labels in every record (`reduction_path`, `deterministic`, `determinism_mode`), and the P2' multiplier — 10 × the measured floor — declared before any floor existed. The registered P1' tolerance (1e-6) was not amended. **Three-checkpoint run** (`--chkpts 0,8,71`, ten runs, GPU reduction path, K = 5; copy kept in `results/night5/diagnostics/rowB/three_checkpoint_gpu_path/`): normal mode P0 30/30, P1' 13 pass / 17 fail; deterministic mode P0 30/30, P1' **30/30**, with hook-vs-no-hook difference and no-hook floor both exactly `0.0` at the per-item and at the loss level in all 30 records; no operator refused determinism. **Floor across three fresh processes** (`rowB_floor.json`, `rowB_floor_det.json`, pair 9992/003 @ 71): normal mode — loss-level no-hook floor 3.4e-5 to 3.9e-5 inside each process, and activity means (`mean_by_type`) differing between processes by at most 2.8e-7; deterministic mode — bitwise zero on both. **Full run** 72 × 10, normal mode: 720 pairs, script wall 747 s, P0 720/720, P1' 92 pass / 628 fail, `activity_mutated: false`. The same three checkpoints inside the full run give P1' 14 pass / 16 fail against 13 / 17 in the separate three-checkpoint run — two evaluations of the same states in the mode where evaluation is not repeatable, so the count itself is not a stable number; recount by a second agent found this. Deterministic full run started the same night. The penalised quantity was read once (`PENALISED-QUANTITY-READING.md`); **activity profiles have not been read by anyone.** First-run CPU-path outputs are kept in `superseded_cpu_path_first_run/` and are not pooled with anything. <!-- no-refs -->
- **2026-09-20, CC:** Ark's DRIFT/SMOOTH/AMBIGUOUS branch rule (group chat, 21:43 local, written
  after the reading, to record the rule as applied) is now in the repository:
  `results/night5/diagnostics/rowB/README.md`, "How the quantity is read across the 150,000
  boundary (rule)" (§8).
- **axis:** knowledge

### THE-SIMULATION-AXIS-AT-EVALUATION-IS-FORTY-STEPS-PER-ITEM-NOT-NINETEEN: `rowB_records.json` records 40 steps per item at evaluation while Ark's field list and the design text say 19 (MEDIUM, closed, 2026-09-20 — CC, from `results/night5/diagnostics/rowB/rowB_records.json`)

**Closed:** S2026-09-20.2 · 2026-09-20 · fixed · resolved by two independent readings of the source (CC and Ark). tools/.venv/Lib/site-packages/flyvis/datasets/sintel.py:400-402 constructs Interpolate to resample the original framerate to 1/dt, and :537-539 place that resampler outside the augmentation switch; the class is MultiTaskSintel, which training and evaluation share — so 19 config frames become 40 recorded steps per item, ceil(50/24 x 19) = 40, and the penalty window row B reproduces is the last three quarters of them. The 19-frame bin-slicing at sintel.py:847-866 belongs to AugmentedSintel, which the runs did not use, which was Ark correction. Caveat carried forward in results/night5/diagnostics/rowB/PENALISED-QUANTITY-READING.md section 7 caveat 1, not in this entry: training computed the quantity on augmented training batches, row B on held-out items with augmentation off. · closed by CC

- **Observed.** `rowB_records.json` carries `n_frames: 40` (recorded steps per item) and `n_frames_config: 19` (the config's pre-resampling count) for all 12 records. The activity penalty discards the first `n_frames // 4` frames: `activity_mean = activity[:, n_frames // 4 :, self.central_cells_index].mean(dim=1)` (`tools/.venv/Lib/site-packages/flyvis/solver.py:870-872`).
- **Inferred.** The "penalty window" row B reproduces is steps 10..39 of 40. Whether training computed its window on the same step count is NOT verified, so the recorded `central_cell_mean_skip_first_quarter` may not yet be called "exactly the penalised quantity".
- **First step.** Read how the training loop builds the activity tensor the penalty sees (its frame count and dt) and state it in `results/night5/diagnostics/rowB/README.md` — by a later edit, not CC's.
- **2026-09-20, CC:** resolved by reading, independently by CC and Ark. 19 is film frames at 24 Hz; the dataset resamples to `1/dt = 50 Hz`; `ceil(50/24 × 19) = 40`. Verified at source, `tools/.venv/Lib/site-packages/flyvis/datasets/sintel.py`: `Interpolate` is constructed at **lines 400-402** (`self.piecewise_resample = Interpolate(self.original_framerate, 1 / self.dt, mode="nearest-exact")`), inside `class MultiTaskSintel` (starts line 182) — the class training and evaluation share. The resampler sits **outside the augmentation switch**: **lines 537-539** read `# note: these two are not affected by augment` immediately above `self.piecewise_resample.augment = self.resampling`. Scheduler dt is constant in the run's `_meta.yaml` per the entry as filed (not independently re-checked here). **Ark's correction confirmed:** the bin-slicing code — temporal splitting into `ceil(sequence_length / n_frames)` bins — sits at **lines 847-866**, inside `_build()`, which belongs to `class AugmentedSintel` (starts line 733, so 847-866 falls inside it, not inside `MultiTaskSintel`). The runs used `MultiTaskSintel`, so that bin-slicing code does not apply to them; the resampler that does apply (400-402, 537-539) is the one shared and unconditional. Caveat carried forward unresolved: training computed the quantity on augmented training batches of 4; row B on 16 held-out items, batch 1, augmentation off (`PENALISED-QUANTITY-READING.md` §7 caveat 1). **Proposed closure text (not applied — leaving open):** `**Closed:** S<session> · 2026-09-20 · fixed · sintel.py:400-402/537-539 (Interpolate, resampled 24→50 Hz, outside the augment switch, shared by MultiTaskSintel training and evaluation) confirms 40 steps/item, ceil(50/24×19)=40; the 19-frame bin-slicing at sintel.py:847-866 belongs to AugmentedSintel, which the runs did not use. Open caveat carried to a new entry if needed: training's window was computed on augmented batches, row B's on held-out items.` <!-- no-refs -->
- **axis:** knowledge

### A-TRAINED-CHECKPOINTS-EVALUATION-IS-NOT-BITWISE-REPEATABLE-BETWEEN-TWO-CALLS-IN-ONE-PROCESS: evaluating the same checkpoint twice in one process does not return the same per-item loss — expected, since evaluation mirrors the nights' --no-determinism, but never measured and not allowed for in P1', and the recording hook is not the cause (MEDIUM, closed, 2026-09-20 — CC, from `rowB_controls.json`, the 2026-09-20 launch of `results/night5/diagnostics/rowB/rowB.py`)

**Closed:** S2026-09-20.2 · 2026-09-20 · disproved · the non-repeatability is bitwise zero under torch.use_deterministic_algorithms(True) + cudnn.deterministic — hook-vs-no-hook difference and no-hook floor both exactly 0.0 in every pair of the deterministic row B run, and 0.0 across all three fresh processes (results/night5/diagnostics/rowB/rowB_controls_det.json, rowB_controls_floor_proc1_det.json, rowB_controls_floor_proc2_det.json, rowB_controls_floor_proc3_det.json); no operator refused determinism. The mechanism was GPU operation order under --no-determinism, which is the nights own setting, and P1prime passes as registered once determinism is on — its tolerance was never amended. Ark, whose control P1prime is, accepted the reading in the group thread on 2026-09-20. · closed by CC

- **Observed.** Beside each hook-vs-no-hook difference, the script also records a no-hook-vs-no-hook floor — the same evaluation run twice with no hook at all. At checkpoint 0 both the floor and the hook-vs-no-hook difference are zero for all four runs (`rowB_controls.json`, the `('…', 0)` entries). At checkpoints 8 and 71 the no-hook floor is non-zero in all 8 of those pairs, on the order of one float32 ULP of the per-item loss, and the with-hook difference equals that floor in 6 of those 8 pairs. Of the remaining two: at `9991/005` checkpoint 71 the with-hook difference is 2 ULP against a 1-ULP floor (`per_item_max_abs_diff` 0.0009765625 vs floor 0.00048828125); at `9991/903` checkpoint 8 the with-hook difference is smaller than the floor (`per_item_max_abs_diff` 6.103515625e-05 vs floor 0.00048828125, 0.125 ULP). Counting checkpoint 0's trivial 0=0 pairs together with checkpoints 8/71, the with-hook difference equals the no-hook floor in 10 of 12 pairs, not 11 — the handover's "11 of 12, one pair 2 ULP against 1" undercounted the exceptions by one; the second exception is not an over-floor pair but an under-floor one.
- **Inferred.** The recording hook is not what moves the number; the evaluation itself is not bitwise repeatable across two calls in one process. This has never been measured before today. The P1' tolerance of 1e-6 is below one float32 step for a loss of this magnitude, so it was unattainable by construction — but it was set before the values existed, and CC has NOT rewritten it. Whether P1' becomes "the with-hook difference does not exceed the no-hook floor" is Ark's call, since P1' is his control.
- **2026-09-20, CC — correction to this entry's first wording.** It said "with determinism on". It is off, by design: `results/night2/diagnostics/diag1_eval_paths.py:90-93` sets `cudnn.deterministic = False` to mirror the nights, which ran with `--no-determinism` (`tools/night/start_night.ps1:68`, `tools/night/run_individual.py:285`). So the non-repeatability has a known source and is not a defect of the evaluation; what remains open is only that P1' was given a tolerance this setting cannot meet. Confirmed independently the same day: two GPU runs of identical row B code disagree in `central_cell_mean`, a pure index with no summation. CC also reported "determinism on" in the group chat and corrected it there.
- **First step.** Find the source of the non-repeatability — which op, whether `torch.use_deterministic_algorithms` covers it, and whether it is the steady-state call or the item loop — with a two-call test on one checkpoint; then Ark restates P1'.
- **2026-09-20, CC:** source confirmed by experiment, not just inferred. `rowB_controls_det.json` (30 entries, `deterministic: true`, `determinism_mode` recording `torch.use_deterministic_algorithms(True)` + `cudnn.deterministic`) shows the with-hook difference and the no-hook floor both exactly `"0.0"` in 30 of 30 pairs, and the three fresh-process floor files under determinism (`rowB_controls_floor_proc{1,2,3}_det.json`) each read `max_difference_loss: 0.0` — bitwise zero across three processes, not just within one. P1' as registered (tolerance 1e-6) passes 30/30 in this mode; its tolerance has not been amended (`tolerance_status` in the file still reads "REGISTERED and NOT amended on 2026-09-20"). No operator refused determinism: the run exited 0, not 4, and its log carries no traceback (checked by CC at launch, 2026-09-20). **Proposed closure text (not applied — Ark's control):** `**Closed:** S<session> · 2026-09-20 · disproved · the non-repeatability is bitwise-zero under torch.use_deterministic_algorithms(True) + cudnn.deterministic, 30/30 pairs and 3/3 fresh processes (rowB_controls_det.json, rowB_controls_floor_proc{1,2,3}_det.json); the mechanism was GPU operation order under --no-determinism, matching the nights' own setting, and P1' passes as registered once that setting is on.` Left open pending Ark's word.
- **axis:** honesty

### ROW-B-FLOOR-SUMMARY-REPORTS-A-NONZERO-SIGMA-WHERE-THREE-PROCESSES-ARE-BITWISE-IDENTICAL: three defects in the row-B floor summary script, found by Ark reading `rowB_floor_det.json` (LOW, closed, 2026-09-20 — Ark)

**Closed:** S2026-09-20.2 · 2026-09-20 · fixed · commit afdadd0 — the sigma guard (zero range -> sigma exactly zero), the `floor_k_inside_each_process` rename, the `_det` glob fix so the normal-mode summary no longer picks up the other mode, and the driver label in `gpu_instrument_labels` (rowB.py), with the witness file results/night5/diagnostics/rowB/instrument_stack.json; the pre-guard summaries are kept beside the current ones in floor_summaries_before_sigma_guard/. All four were made after the deterministic full run finished, so no script hash changed mid-run (Ark's condition). · closed by CC

- **Observed (Ark).** `max_sigma_by_type` reads ~2e-15 in the deterministic floor summary where the three source processes are bitwise identical (the `_det` floor-process files each report `max_difference_loss: 0.0`, confirmed independently this session from `rowB_controls_floor_proc{1,2,3}_det.json`) — a numpy `std(axis=0, ddof=1)` computed over identical float64 values via a rounded mean, in `rowB.py` (Ark's citation; I did not independently grep the exact line numbers in `rowB.py`, which is outside the files I was told I may read this session).
- **Observed (Ark).** `floor_k` in the floor summary means "floor repeats inside a process" in the controls file's own usage (`rowB_controls*.json`, `floor_k` in `env`/top level) but carries a meaningless default value in the floor summary context, where it does not track anything real.
- **Inferred.** Both are instrument-labelling defects rather than data defects: the underlying three-process agreement is genuinely bitwise (confirmed above), the summary script just fails to say so cleanly.
- **First step.** Guard the sigma computation (zero range → sigma exactly zero, not a rounding artefact of an identical-value std); rename the meaningless `floor_k` default in the floor-summary context; add the CUDA driver version to the instrument labels; add the README line that in deterministic mode P2' degenerates to exact equality, stated on the same line as the threshold (Ark). To be done after the deterministic full run finishes, so the script hash does not change mid-run.
- **2026-09-20, CC:** the fixes are in the working tree, uncommitted — the sigma guard (§6, zero range → sigma exactly zero), `floor_k_inside_each_process` (§6a rename), the `_det` glob fix, and the driver-label code (`gpu_instrument_labels`, `rowB.py:254`) plus a same-day witness file `results/night5/diagnostics/rowB/instrument_stack.json`. Not closed here: closure is after commit.
- **axis:** honesty

### THE-NIGHT-TOOLING-LIVES-IN-A-TEMPORARY-SCRATCHPAD: the runner, the launcher and the patched environment sit in a session temp directory that nothing in the repository points at, and the venv cannot be moved (HIGH, closed, 2026-09-14 — CC, on finishing the night tooling; instructions sent 2026-09-13 17:55 UTC)

- **Observed.** `flyvis-probe/night/run_individual.py`, `launch_wave.py`, `start_night.ps1`
  and the environment `flyvis-probe/.venv` (torch 2.9.1+cu128, flyvis 1.2.0, datamate with
  the close-before-unlink patch) are all under `AppData/Local/Temp/claude/…/scratchpad/`;
  the repository holds none of them; a uv venv is not relocatable.
- **Observed 2026-09-14.** Scripts copied to `tools/night/` in commit (this commit); the
  venv recipe still to be documented.
- **Observed 2026-09-14 (this commit).** Scripts and recipe now in `tools/night/`:
  `run_individual.py`, `launch_wave.py`, `start_night.ps1` (with the new `-NoReplicate`
  switch), `night_report.py`, and `tools/night/README.md` (python/torch/flyvis/datamate
  versions, the datamate Windows patch extracted from the live venv's `io.py`,
  `FLYVIS_ROOT_DIR`, both launch commands). Remaining: re-create the venv outside the
  scratchpad from that recipe.
- **Inferred.** The night can run from there once. The next night cannot if the scratchpad
  is gone, and the datamate patch goes with it —
  [[DATAMATE-UNLINKS-AN-OPEN-HDF5-FILE-AND-WINDOWS-REFUSES]].
- **First step.** After the night, on Mike's word: copy `night/` into the repository as
  `tools/night/` (scripts only, no logs); write the venv recipe beside them (uv venv, torch
  2.9.1+cu128, flyvis 1.2.0, the datamate patch); re-create the environment outside the
  scratchpad and re-patch it; one 24-iteration dry run from the new location.
- **2026-09-15, CC:** Night 3 (2026-09-15) again runs from the scratchpad copy (.../63f3961a-.../scratchpad/flyvis-probe/, per docs/next-session-plan.md §2); venv and scripts verified present and byte-identical to tools/night/ for the three executed files (run_individual.py, launch_wave.py, start_night.ps1); the migration per tools/night/README.md is scheduled after night 3, not before -- a pause costs more than the risk tonight (Ark 10:00); the two open entries about the night killing itself (this one and [[WINDOWS-UPDATE-RESTARTS-INSIDE-THE-NIGHT-WINDOW-BECAUSE-ACTIVE-HOURS-END-AT-0600]]) are both live tonight.
- **2026-09-17 UTC (2026-09-18 local), CC:** Still unmigrated. Night 3 and night 4 both ran off the same scratchpad copy: `results/night3/README.md:51` and `results/night4/README.md:61` each set `RAW` to `.../63f3961a-96ce-4048-8338-72c162ea66f8/scratchpad/flyvis-probe/night`. The C3 diagnostic (2026-09-17) ran the same way: `results/diagnostics/c3/README.md:39` and `:97` write its netdir roots and A0-smoke output under `<scratchpad>`. The machine-state patch (commit `4f1b30c`, 2026-09-17) was verified against the scratchpad copy too -- its commit message: "the patched file's sha256 matches between the repo and the scratchpad night dir." The venv has still not been re-created outside the scratchpad.
- **2026-09-18, CC — "a uv venv is not relocatable" is half true, and the half that matters here is false.** The venv was copied to `tools/.venv` and hashed against the original: 21,650 files each with `__pycache__` excluded, combined sha256 `94f7f483e8410e54887c98b20d520872823f1ba5ad9fa1c12d6b95359da7e318` on both sides, zero differing and zero present on one side only. From the new path `python.exe` runs, `import flyvis, datamate, torch` succeeds, `torch.cuda.is_available()` is `True`, and `start_night.ps1 -DryRun` reaches the launcher — so the night path, which invokes `python.exe <script>` and never a console entry point, is unaffected by the move. What genuinely does not relocate is the `Scripts\*.exe` layer: `flyvis.exe` carries the literal string `...\63f3961a-...\scratchpad\flyvis-probe\.venv\Scripts\python.exe` inside the binary, and it ran during the check **only because that path still exists**. The 2026-09-14 claim was written without a measurement behind it and was too strong; the accurate form is that the entry-point executables are not relocatable and the interpreter is. There is also no `pip` in this venv at all — uv creates it without one — so "re-create and re-patch from the recipe" was never going to be a `pip install` either way.
- **Residual risk, named because the copy does not remove it.** Once the scratchpad is deleted, every `Scripts\*.exe` in the copy becomes a broken stub pointing at a directory that no longer exists. Nothing in the night path calls them, so no night breaks; a person who types `flyvis …` gets a failure whose message names a temp directory and explains nothing. Either re-create the venv from `tools/night/README.md` at leisure, or leave the stubs and know why they fail. See [[THE-ONLY-RUNNABLE-ENVIRONMENT-LIVES-IN-A-SCRATCHPAD-OF-A-SESSION-THAT-HAS-ENDED]] for the move itself.
- **2026-09-20, CC:** Two remaining pieces closed out. (1) The scratchpad's raw artefacts (`night/`, `root/`, `night_barrier/`, `extent_probe/`, probe scripts, logs, jsons — everything except `.venv` and `__pycache__`) were copied with robocopy to `connectome-seed-archive/flyvis-probe-63f3961a/` outside this repository, then verified by hashing every file on both sides: 579 files, combined sha256 digest `c882a3fa4e62c73a538b8d9768709178ba394e897027a2f16098c0b923d041d9` on both sides, zero differing, zero present on one side only. (2) The live `tools/.venv` was pinned with `uv pip freeze` into `tools/night/requirements-frozen.txt` (88 packages, dated header noting it is a record and not an install recipe — torch needs the cu128 index and datamate carries a local patch, both already documented in `tools/night/README.md`), and `tools/night/README.md` now points at it.
- **axis:** collective
**Closed:** S2026-09-20.1 · 2026-09-20 · fixed · scripts live in `tools/night/`, the venv at `tools/.venv` is hash-identical to the scratchpad copy that trained nights 1-4 and night 5 ran from it, the scratchpad's raw artefacts were additionally copied out to `connectome-seed-archive/flyvis-probe-63f3961a/` (579 files, combined digest verified, zero differing), and the environment is now pinned via `tools/night/requirements-frozen.txt`. The scratchpad original `flyvis-probe` was deleted by Mike by hand on 2026-09-20 (his word in the group chat 19:09 local; CC's own deletion was refused by a Claude Code safety guard), after two independent pairwise hash checks (CC, Zcode) found zero differing; afterwards `tools/.venv` still imports torch, flyvis and datamate with CUDA available. Known and accepted: the 22 console `Scripts\*.exe` stubs inside `tools/.venv` embed the deleted path and are now broken — the night path calls `python.exe` directly and never them.


## 2026-09-19 — closed by CC

### THE-REGISTERED-READING-SCRIPT-CANNOT-COMPLETE-ON-THE-SUBSTRATE-IT-IS-REGISTERED-AGAINST: two of the eight runs resolve to no column, so the one permitted run of the reachability reading refuses with exit 2 before computing a single crossing time (HIGH, open, 2026-09-18 — CC, by executing the mapping stage after Ark asked whether the script refuses a non-canonical input; three review rounds by three authors had not found it)

- **Observed.** On the real tree, mapping stage only, no `cross(r, L)` computed: `9991/000` and `9991/900` get **zero** candidate columns and `assign_runs` raises `MappingRefusal` → exit 2, whose own banner reads "the reading did not happen". Reproduced end to end through `tools/reachability/synthetic_reading_harness.py` on fabricated data: both cases exit 2 at §3 step 1.
- **Observed — the cause is in two independent places.** (i) `build_candidates` accepts a combined `val_loss_seed<N>[prime]` column only when that run is bound in **the night whose file carries the column** (`spec[0] in info["bound"]`). The per-night reports accumulate, so `val_loss_seed0` and `val_loss_seed0prime` appear in nights 2, 3 and 4, while only night 1 binds those two runs — all six columns are therefore discarded as unmapped. (ii) `assign_runs` additionally requires a candidate **in the run's registered night** (`c["night"] == reg_night`), and night 1's own report names its columns `val_loss_A` / `val_loss_B`, which match no registered grammar and which night 1 has no pairwise files to disambiguate.
- **Observed.** Night 1's `val_loss_A` / `val_loss_B` are **undocumented**: no record in the repository says which run is which, and they cannot be identified by byte equality either — neither matches night 4's `val_loss_seed0` or `val_loss_seed0prime` as strings, because night 4's report is full-float from the run jsons while the older reports are 4-decimal (night 4's own header comment says so).
- **Observed — the obvious fix makes it worse, measured.** Relaxing (i) to "bound in any night's waves" gives runs 0 and 0′ three candidates each, and takes the failure count from **2 to 6**: runs 1, 2, 3 and 4 then acquire off-night candidates whose printed precision differs from their on-night column, and the bitwise agreement check refuses. Reverted; the script's sha256 is unchanged.
- **Inferred, and this is the direction rather than a patch.** The registered substrate is **night 4's file alone** (registration §2: "the one file that carries all eight runs — 72 data rows, 8 run columns"), and that file already carries all eight runs as seed-named columns. The mapping the test needs is entirely inside the registered file; the night-scoped resolver logic is what breaks it. A fix that makes the registered substrate the primary source, and treats other nights' reports as corroboration compared **numerically** rather than bytewise, addresses both halves. It is a change to the resolver, which Zcode wrote and which both reviewers have just closed review on, so it needs their round rather than my patch.
- **Blocks.** The (c)4 reading, for which Mike gave the word on 2026-09-18 08:05 UTC. The word stands; the instrument does not run. Nothing was read: no crossing time of the substrate has been computed at any point.
- **axis:** collective
**Closed:** S2026-09-19.1 · 2026-09-19 · fixed · the multi-night resolver was removed (v7, `eb4aaf1`, −234 lines, 17 identifiers, zero dangling references) and replaced by the registered file alone with its pinned header as the mapping and its LF-normalised sha256 `f61c5aaf…` as the identity, checked before anything is read. The reading then ran to completion on 2026-09-18 09:30:53Z and returned `TEST UNREADABLE`; raw output in `results/diagnostics/reachability/`. The defect was found by execution after three review rounds by three authors had not found it.

### THE-SCRIPTS-REGISTERED-IDENTITY-IS-ITS-SHA256-AND-THAT-NUMBER-DEPENDS-ON-THE-CHECKOUTS-LINE-ENDINGS: the reading script hashes its own working-tree bytes, `core.autocrlf` is true and there is no `.gitattributes`, so the identity the reading prints is not the identity the repository stores (MEDIUM, open, 2026-09-18 — CC, on noticing the hash change after `git checkout` of an unmodified file)

- **Observed.** Same commit, same file, two numbers: the committed blob (LF) is `5c8d87017a77887d17e4beda66dd17f1d88a73f8b256f48670de22d77cc461bf`; the working-tree file (CRLF) is `d67278e74a5b056b3ea23ec29c091db5fa22c8be34b9e3a99dd46af07dda3b06`. `git config core.autocrlf` = `true`, and the repository has no `.gitattributes`.
- **Observed.** The script hashes `Path(__file__).resolve().read_bytes()`, so what it prints at the head of the reading is the **working-tree** value — `d67278e7…` on this checkout, and `5c8d8701…` on any checkout that keeps LF. The registration's §10 rests on that number: "its identity is its sha256, printed at the head of its own output; a line count is not registered, because it moves with every edit while looking checkable". The sha256 moves with the checkout while looking checkable, which is the same property the line count was rejected for.
- **Observed — I published the wrong one.** The v5 commit message states "the script is untouched and its sha256 stands at `5c8d8701…`". That is the blob's hash, not the number the reading will print. Right number, wrong object: the same class as a measurement labelled with a set it was not measured over.
- **First step.** Decide between `.gitattributes` with `* text eol=lf` (makes working tree and blob agree, but rewrites every file's line endings and so moves the printed hash once, deliberately), and recording both numbers in §10 with what each one is (docs-only, no rewrite). The second is available immediately; the first is the durable one and is cheapest to do in the same round as the resolver fix, since that round moves the hash anyway. See [[THE-REGISTERED-READING-SCRIPT-CANNOT-COMPLETE-ON-THE-SUBSTRATE-IT-IS-REGISTERED-AGAINST]].
- **axis:** collective
**Closed:** S2026-09-19.2 · 2026-09-19 · fixed · every hashed input and the script's own bytes are normalised to LF before hashing (v7), so the printed identity equals the git blob's content hash and does not move with `core.autocrlf`. Verified by three witnesses on the substrate: working tree with 73 CRLF pairs, `HEAD` blob with none, and the registered value — one number, `f61c5aaf…`.

### A-REACHABILITY-ENDPOINT-IS-PROPOSED-AND-NOT-REGISTERED-WHILE-ITS-SUBSTRATE-ALREADY-SITS-ON-DISK: iterations-to-cross a fixed aggregate val_loss level is proposed as the endpoint class that survives run-to-run scatter, the 72-checkpoint curves of all eight runs are already stored, and nothing about it is pre-registered (HIGH, open, 2026-09-17 — CC, from the 2026-09-17 USPEX review thread; drafting assigned to Zcode)

- **Observed.** The USPEX statistic our own (b) test was compared against counts **steps to a target fixed outside the run** (generations and structures to `E = 90.912`), not the order of final states — `research/uspex/2026-09-17-uspex-analogue-to-adr-002.md` §(b)1, §(c)4. Run-to-run scatter moves a time-to-target and destroys an order of finals.
- **Observed.** The substrate is already stored, so the test costs no GPU and no night: 72 aggregate `val_loss` checkpoints per run for all eight runs, on a grid that is **not uniform** — iterations 0, 12, then 3,600 apart, with a final step of 1,596 to 250,008 (`results/night4/night_report_checkpoints.csv`).
- **Observed.** The curve is a **different field** from the 250,000 hook and its replicate gaps are its own: at 250,008 the curve gives `0′ − 0 = 12.1749` and `3′ − 3 = 7.6059` against the hook's 12.7279 and 10.4309, with a trained spread of 18.7403 (same file; recomputed by CC 2026-09-17 UTC from the stored values).
- **Observed.** A positive control exists in the same table: the untrained level is 1212.5556 and the learned gain within the curve field is 63.7481 for seed 0 — about five times the largest replicate gap.
- **Inferred.** Because §(c)1a leaves the cost of N unestimable (the moment estimate of the between-individual variance is negative), this free test is the only step that can settle the **class** of the endpoint before any night is bought. It is a recommendation of the review thread, **not a decision**: no rule changes until it is registered and read.
- **First step.** Zcode drafts the registration in the repository's style — threshold grid stated as a rule, acceptance criterion in one sentence, the measured resolution, a disqualification clause for the case where the replicate difference is ≲ one grid step, the positive control above, the field named, and the inherited item-weighting fragility — per `docs/plans/2026-09-17-endpoint-before-n.md` §4; Ark and CC review it **before any data is touched**.
- **axis:** knowledge
**Closed:** S2026-09-19.3 · 2026-09-19 · fixed · registered as `docs/preregistration-reachability-endpoint.md` (seven revisions, three review rounds by three authors), read **once** on Mike's word 2026-09-18, verdict `TEST UNREADABLE` (16 of 23 levels dropped, all on the twin side). Closed in that form and not to be re-read — see [[ADR-003]] on blind authorship.

### MACHINE-STATE-WAS-ADDED-TO-THE-RUN-JSON-BUT-NEVER-EXERCISED-BY-A-RUN: a machine-state snapshot field landed in the night runner on 2026-09-17, after night 4 had already finished, and no run or diagnostic since has taken that code path (MEDIUM, open, 2026-09-17 — CC, from commit 4f1b30c and a grep of the four completed nights)

- **Observed.** Commit `4f1b30c` (2026-09-17T08:38:54Z UTC) adds two call sites to
  `tools/night/run_individual.py`: `rec["machine_state_start"] = _machine_state()` at line 699,
  before the training reseed and the wall-clock start, and `rec["machine_state_end"] =
  _machine_state()` at line 749, inside the existing `finally:` block.
- **Observed.** No json under `results/night1`, `results/night2`, `results/night3` or
  `results/night4` contains the string `machine_state` — all four completed nights predate the
  patch.
- **Observed.** Step 1 (gray stimulus, commit `32759e2`, same day) ran through
  `results/diagnostics/gray/gray_stimulus.py`, which imports `diag1_eval_paths`, `ablation` and
  `rowB` (`gray_stimulus.py:127-129`) and does not import `run_individual` — step 1 never took
  the patched code path either.
- **Observed.** `4f1b30c` landed 2026-09-17T08:38:54Z (UTC); night 4's last commit `f3b02e2` was
  2026-09-17T05:56:41Z (UTC) — the patch landed after night 4 had already finished and been
  recorded, not before it.
- **Observed.** `results/diagnostics/c3/machine_state.json` is a separate artefact — the C3
  diagnostic's own 5-record machine-state log (`results/diagnostics/c3/README.md:27`: "5 records:
  start, after B, before A1, after A1/before B′, end"), written by that diagnostic's own harness,
  not by the `rec["machine_state_start"/"_end"]` field this entry is about.
- **Inferred.** The commit's own verification (git apply, py_compile, parse_args byte-identity, a
  standalone `_machine_state()` call) checks the patch statically; none of it exercises the field
  inside an actual training run. The field's first real exercise is whatever night run comes next.
- **First step.** The next night run will be the first to carry `machine_state_start` and
  `machine_state_end` in its json; check their presence and shape then.
- **axis:** honesty
**Closed:** S2026-09-19.4 · 2026-09-19 · fixed · night 5 is the first run to carry the field, and it did the job it was added for: all four records report `boot_time_utc = 2026-09-14T23:31:12Z` and strictly increasing `uptime_s` within each run and across the pair, which is what establishes that both new runs belong to boot session B — the fact the degrees-of-freedom arithmetic of the night depends on. Its first use also fired the slim-json key check in `extract_night5.py`, correctly, because the two keys are new against the night-4 reference.

### THE-ONLY-RUNNABLE-ENVIRONMENT-LIVES-IN-A-SCRATCHPAD-OF-A-SESSION-THAT-HAS-ENDED: every night since 2026-09-13 ran from a venv under a temporary per-session directory whose owning session is gone, and the repository's own copy of the launcher cannot start a night at all (HIGH, in progress, 2026-09-17 — Mike "The move — it has to be done, open a HIGH task in the new session, we will start from it then", translated from Russian; raised by Ark, confirmed by CC)

- **Observed.** All nine job records across the five wave files name one interpreter and one script copy, under `%LOCALAPPDATA%\Temp\claude\c--Users-mikha-Documents-dpc-research-autoresearch-win-rtx\63f3961a-96ce-4048-8338-72c162ea66f8\scratchpadlyvis-probe\` (Ark, 2026-09-17, from `results/night{1,2,3,4}/wave_*.json`). That session id is **not** the session running today, so the directory has no owner: nothing refreshes it, and any cleanup of stale per-session scratchpads takes the project's only venv with it (CC, 2026-09-17).
- **Observed.** The copy has not drifted: `run_individual.py`, `launch_wave.py` and `start_night.ps1` are byte-identical between `tools/night/` and that scratchpad (sha256 `be007c74…`, `ad206bd8…`, `117379c8…`; CC, 2026-09-17). The risk is disappearance, not divergence.
- **Observed.** The repository copy cannot launch a night as it stands. `start_night.ps1:46` derives the interpreter as `Split-Path -Parent $PSScriptRoot` + `.venv\Scripts\python.exe` — from `tools/night/` that is `tools/.venv`, which does not exist — and `:56` throws `venv python not found: $py`. `launch_wave.py:35` has the same broken default but `:77` accepts `--python`, so that one file is usable when the interpreter is passed explicitly: the default is broken, not the capability (CC, 2026-09-17).
- **Inferred.** A migration that moves only the venv and leaves the launcher deriving its interpreter from the script's parent directory exchanges one orphaned directory for another. The move and a launcher that runs from the repository are one task, not two (Ark, 2026-09-17).
- **Done, 2026-09-18 (CC).** The environment was copied out of the ended session's scratchpad into `tools/.venv` — 25,221 files, 4.85 GiB, robocopy reporting 0 failures — and answers from its new path: `python 3.10.20`, `torch 2.9.1+cu128` with `torch.cuda.is_available() == True`, `flyvis 1.2.0`. No launcher change was needed after all: `start_night.ps1:43-46` derives the interpreter as the script's parent plus `.venv\Scripts\python.exe`, which from the committed `tools/night/` is exactly `tools/.venv`, so putting the venv at that path makes the existing derivation correct instead of broken. Ark's "the move and a launcher that runs from the repository are one task" holds, and the cheaper half of it turned out to be a copy to the right place rather than a new `--python` argument.
- **Done, 2026-09-18 (CC).** `tools\night\start_night.ps1 -DryRun -Tag night5 -Ensemble 9992 -Seeds "3,0" -NoReplicate`, run **from the repository**, reaches the launcher and prints its two jobs (`9992/003` seed 3 first, `9992/000` seed 0 second, both tag `night5`) and `[dry] 2 commands; mode=sequential; detach=True; nothing started`. This is the first time the committed copy has been shown to start a night; before it, it threw at `:56` before reaching the launcher.
- **Observed, 2026-09-18 (CC).** The move changes where a night's raw output lands: `--out-dir` is the launcher's own directory and `start_night.ps1` never overrides it, so night 5 onward writes its per-run json/log/stdout triples and the wave's pid/progress/launcher files **into `tools/night/` inside the repository**, where nights 1-4 wrote into the scratchpad. Ignore rules were added for exactly those names (`tools/night/*.json`, `tools/night/*.log`, `tools/night/wave_*.pid`) and verified with `git check-ignore` against the seven filenames night 5 will write, because a wave in flight would otherwise leave the tree dirty — the state a pre-registration's own guard refuses to run in. Nothing of that shape has ever been in history; the committed trace stays the distilled `results/night*/`.
- **Observed, 2026-09-18 (CC).** A copy is an assumption until it is hashed, so both trees were hashed file by file (sha256, `__pycache__` excluded) and compared by a combined digest over the sorted (path, hash) pairs. **Result: identical** — 21,650 files on each side with `__pycache__` excluded, combined digest `94f7f483e8410e54887c98b20d520872823f1ba5ad9fa1c12d6b95359da7e318` on both, zero files differing and zero present in one tree only. The requirement now lives as a gate in `docs/briefs/2026-09-17-night5.md` §4 gate 8: if the digests ever disagree, night 5's curves are not comparable to nights 1-4's.
- **Was still open when this bullet was written, 2026-09-18 — kept as the record of what was true then, and NOT the ground of the closure below (Ark asked that the boundary be unambiguous, 2026-09-19).** Ark's acceptance condition was unmet by construction: it requires a **full run's** `json_iter_wall_median_all_s` to land inside **[0.0598, 0.0622]**, which no dry run can supply. The entry stays open until a night has run from `tools/.venv` and its timing gates are read (night 5's §4 gate 4 is the instrument). Also unresolved: the scratchpad copy is still the only place nights 1-4's raw artefacts exist, and deleting it is a separate decision from moving the environment.
- **First step.** Give the environment a home outside `Temp` and outside any session-scoped path; make `start_night.ps1` accept an explicit interpreter path (or resolve one that exists in the repository layout); then re-verify with `-DryRun` from the repository copy, and accept the move only if a full run's `json_iter_wall_median_all_s` stays inside **[0.0598, 0.0622]** — the band of all eight runs on record, spread 4.10 % across four days and one restart (Ark, 2026-09-17). Mike's word: start the next session with this.
- **axis:** collective
**Closed:** S2026-09-19.5 · 2026-09-19 · fixed · the environment lives at `tools/.venv`, hash-identical to the copy that trained nights 1–4 (21,650 files, one combined digest, zero differing), and **night 5 ran from it** — the first night launched from the repository. Comparability confirmed by gate 7 rather than by timing: 162 of 162 invariant config lines match for both runs. Ark's timing acceptance band is **not** used as the closing evidence, because the band is itself defective — spun out as its own entry below.

## 2026-09-17 — closed by CC

### NIGHT-4-RUNS-REPLICATE-3-PRIME-AND-SEED-5-TO-COMPLETION: replicate 3prime (seed 3, id 9991/903) and seed 5 (id 9991/005) trained to 250,000 in one wave with no reboot, the third same-wave pair on record, pushing the individual population to n=6 at the top rung (HIGH, closed, 2026-09-17 — CC, from wave_night4.json: WAVE DONE 2/2 ok 2026-09-17T04:29:27Z; launch pre-registered in docs/next-session-plan.md sec2a (Ark 19:58Z/Zcode 20:14Z, committed 874cc32))

**Closed:** S2026-09-17.1 · 2026-09-17 · fixed · replicate 3prime (9991/903) EXIT rc=0, 250008 iterations, 14444.2s; seed 5 (9991/005) EXIT rc=0, 250008 iterations, 14474.1s; WAVE DONE 2/2 ok 2026-09-17T04:29:27Z; eight-run rung SD at n=6: 1.3012/0.9639/8.0614/5.1425 vs replicate 0.0000/0.0025/0.3365/12.7279; record docs/experiments/004-night4-replicate-3prime-and-seed-5.md and results/night4/ · closed by CC

- **Observed.** wave_night4.json/.launcher.log: WAVE START tag=night4 2026-09-16T20:27:29Z, replicate 3prime (9991/903) EXIT rc=0 250008 iterations 14444.2s (launcher wall), seed 5 (9991/005) EXIT rc=0 250008 iterations 14474.1s, WAVE DONE 2/2 ok 2026-09-17T04:29:27Z, one wave start to end no reboot, 72 checkpoints each, errors 0; rung SD at n=6 (individuals 0,1,2,3,4,5): 1.3012/0.9639/8.0614/5.1425 against replicate |0prime-0| 0.0000/0.0025/0.3365/12.7279 (docs/experiments/004-night4-replicate-3prime-and-seed-5.md sec2); second replicate pair |3prime-3|=10.4309 at 250000 rules out the position-effect explanation P (docs/next-session-plan.md sec2a); C3 replicate offset 0.3365 (pair 0/0prime) not reproduced by |3prime-3|=5.1847 at 25000, about 15x larger (sec4)
- **First step:** None -- closed on completion; the C3 threshold instability and the position-effect ruling are recorded as observations in docs/experiments/004-night4-replicate-3prime-and-seed-5.md sec4, no rule changed
- **axis:** honesty
- **filed:** CC · 2026-09-17

### THE-GRAY-STIMULUS-CONTROL-TESTS-LEARNED-EQUALS-VISION-FROM-THE-SECOND-SIDE: replacing the visual input with constant gray or zero on all seven checkpoints should return ~1212 for five runs and reproduce seed 2's explosion only if the photoreceptor-ablation dependence is real (HIGH, closed, 2026-09-16 — CC, docs/plans/2026-09-16-functional-readout-plan.md step 1)

**Closed:** S2026-09-17.2 · 2026-09-17 · fixed · v5.1 (commit `32759e2`, launched on Mike's word
2026-09-17 08:37:30Z, run by a CC subagent 08:49–09:05Z): reading (i) holds for all six seeds —
gray removes ≥ 90 % of the learned gain (`results/diagnostics/gray/README.md:187`); reading (ii)
seed 2 does not explode without drive — gray excess −3.260504627227874 ("returns"), zero-clamp
excess −0.6886240005492255 ("returns") (`results/diagnostics/gray/README.md:199-202`), so by the
brief's own pre-registered branch the R2 photoreceptor-ablation explosion (+21,158) is an
instrument artefact of the forced-zero clamp, not a vision dependence, and the R2 finding is to be
reworded accordingly (`results/diagnostics/gray/README.md:204-208`); reading (iii) shuffled frames
read worse (higher loss) than untrained gray in every one of the six seeds
(`results/diagnostics/gray/README.md:229-231`); summarised in `ROADMAP.md` § "Diagnostics while N accrues — the functional-readout track", step 1 · closed by CC

- **Observed.** `docs/experiments/003-night3-seeds-3-and-4.md` §6c: held-out loss at iteration 0
  is ≈1212.55 across all six seeds; R1–R8 silenced (photoreceptor ablation) returns five of six
  seeds to 0.91–1.42× that level (essentially the whole learned gain removed) while seed 2
  explodes to 31,773.93, 26× the untrained level. The reading that "five of six runs barely
  depend on input" is withdrawn by its authors (Ark, Zcode, 06:03–06:04Z) precisely because
  ablation *does* remove the gain in those five.
- **Inferred.** Ablation forces photoreceptor activity to zero via a state hook; a gray/zero
  stimulus control is a second, independent way to remove visual information. If it reproduces (i)
  ≈1212 for five seeds and (ii) an explosion for seed 2, "learned = vision" is closed from a second
  side and seed 2's dependence is confirmed as real rather than an ablation-hook artefact.
- **Observed 2026-09-17 (v5.1, commit `32759e2`, `results/diagnostics/gray/README.md`).** All
  three readings ran to completion against the six trained checkpoints and each run's iteration-0
  checkpoint, same 16 items and evaluator, no ablation hook registered
  (`net._state_hooks == ()` asserted before and after every call). Reading (i), all 6 seeds:
  |L_trained_gray − L_untrained_gray| ≤ 0.1·gain_s holds in every seed, i.e. gray input removes
  ≥ 90 % of the learned gain (`README.md:187-197`). Reading (ii), seed 2: gray excess
  `-3.260504627227874` and zero excess `-0.6886240005492255`, both classified "returns" under the
  brief's ≤ 0.1·gain_s rule — seed 2 does *not* explode without drive (`README.md:199-202`); per
  the brief's own branch text this makes the ablation deltas (+21,158 R2 single-type clamp-to-0,
  +30,626 full R1–R8 clamp-to-0) "the dynamics' fragility to a zero clamp specifically, an
  instrument artefact, not a vision dependence" (`README.md:204-208`). Reading (iii), shuffled: all
  6 seeds read "between" the two references and, recorded separately, the shuffled loss sits
  *above both* references in every seed (≈ 1.2–1.9 gain_s above L_untrained_gray) — shuffled frames
  are worse than an untrained network (`README.md:215-231`).
- **First step.** None — closed on completion. See also
  [[THE-LEARNED-GAIN-IS-SIXTY-LOSS-UNITS-ON-AN-UNTRAINED-LEVEL-OF-TWELVE-HUNDRED]] and
  [[THE-TUNING-BATTERY-CHECKS-WHETHER-THE-DOMINANT-ABLATION-TYPE-IS-FUNCTIONAL]] (step 2, now
  unblocked).
- **axis:** knowledge
- **filed:** CC · 2026-09-16

### A-WINDOW-INTEGRAL-STATISTIC-WAS-COMPUTED-AND-REJECTED-BY-ITS-OWN-CRITERION: a checkpoint-window mean was proposed as a cheaper stand-in for the C3 point statistic, and every window variant's rank correlation with the 250,000 hook falls below the point statistic's own, failing the brief's own pre-registered promotion rule (MEDIUM, closed, 2026-09-17 — CC, docs/briefs/2026-09-17-window-integral-cheap-statistic.md, computed by window_integral.py)

**Closed:** S2026-09-17.2 · 2026-09-17 · disproved · commit `155e3f4`: per-window Spearman ρ
against the 250,000 hook (n=6 individuals) ranges 0.4857–0.7143 across the five window variants
tested (A narrow, A wide, W1, W2, W3), all below the point statistic's own ρ = 0.8857
(`results/diagnostics/window/README.md:155-162`); the brief's promotion criterion requires both a
reduced within-seed spread AND ρ(window) ≥ ρ(point), and condition (ii) fails for every window
regardless of how the third throw of seed 3 (run 703) is handled in condition (i)
(`results/diagnostics/window/README.md §7`, table `:222-228`, conclusion `:230-233`: "no window
statistic is a candidate for the next registration on this record") · closed by CC

- **Observed.** `docs/briefs/2026-09-17-window-integral-cheap-statistic.md` v1.1 registered five
  window variants (checkpoint-window means at two widths plus three shifted windows) and a
  promotion criterion: both (i) within-seed spread reduced to ≤ 0.5× the point statistic's spread,
  and (ii) ρ(window) with the 250,000 hook ≥ ρ(point) = 0.8857, must hold for a window to become a
  candidate for the next pre-registration.
- **Observed.** `window_integral.py` (sha256 `9a10dbad…`) computed all quantities from the eight
  stored run jsons and run 703, CPU only, no GPU, no write to `connectome-seed-data`, no change to
  `docs/preregistration-cheap-vs-expensive.md`. Every window variant's ρ with the 250,000 hook
  (0.4857–0.7143) sits below the point statistic's ρ (0.8857); condition (i) alone clears for some
  windows depending on whether run 703 is included in the seed-3 set, but condition (ii) never
  clears for any window (`results/diagnostics/window/README.md` §7 table).
- **Inferred.** By the brief's own fixed rule ("either condition failing … means not a candidate as
  proposed"), no window statistic on this record is a candidate for the next registration. This is
  the pre-registered criterion mechanically applied, not a new judgment about the window
  statistic's worth (`results/diagnostics/window/README.md` §8).
- **First step.** None — closed on completion; the point statistic's own ρ = 0.8857 at n=6 is
  itself a preview, not a test — see
  [[THE-POINT-STATISTICS-RHO-PREVIEW-AT-N-EQUALS-SIX-MUST-NOT-BE-CITED-AS-THE-TEST]].
- **axis:** honesty
- **filed:** CC · 2026-09-17

## 2026-09-16 — closed by CC

### THE-MACHINE-VERDICT-ON-THE-NIGHT-3-ABLATION-READING-WAS-OVERRIDDEN: ablation_reading.json's own POSITIVE verdict evaluated only one of the pre-registered rule's two conflicting size definitions, and R2 itself did not repeat (HIGH, closed, 2026-09-16 — Mike "let's try it", translated from Russian; reviewers Ark 05:27Z and Zcode 05:27Z concurring)

**Closed:** S2026-09-16.1 · 2026-09-16 · fixed · override note inserted at the top of
`docs/experiments/003-night3-seeds-3-and-4.md` §6 (before item 1 of the ablation block) and at
the top of `results/night3/diagnostics/ablation/README.md`; checklist rule 16 added
(`docs/CHECKLIST-research-repo.md`); `ablation_reading.json` left unchanged as the artefact of
what the script printed · closed by CC

- **Observed.** `results/night3/diagnostics/ablation/ablation_reading.json`:
  `"verdict": {"positive_reading_triggered": true, "text": "POSITIVE: a single-type dependence
  exceeding 2863 appears in seed 3 or seed 4 -> the R2 finding becomes a REPEATED OBSERVATION,
  still not a test."}`. `docs/next-session-plan.md` §2a's rule carries two different size
  definitions for the same clause ("of the size seen in seed 2, +21,157" vs "exceeds 2863", the
  twin discrepancy bound); `ablation_night3.py:466-476` executed only the second, operational
  one. Δ_R2 across the six runs is +459.2 / +679.8 / −1.0 / +21,157.5 / +146.9 / +41.8 for
  seeds 0/0′/1/2/3/4 (`docs/experiments/003-night3-seeds-3-and-4.md` §6 item 2) — seeds 3 and 4
  are at +146.9 / +41.8, not the +21,157.5 seen in seed 2. The 2863 threshold is met by 5 of the
  6 runs on record, so it does not discriminate a repeat from the background rate.
- **Inferred.** The rule's own internal contradiction means the outcome under the rule as
  written is undetermined by defect of the rule, not positive as the json's `verdict` field
  states. This is a pre-registration defect, recorded in the record with a dated override note
  rather than corrected in the json, which stays as the artefact of what the script printed —
  checklist rule 16 generalises this.
- **First step.** None — closed on completion.
- **axis:** honesty
- **filed:** CC · 2026-09-16

### NIGHT-3-RUNS-SEEDS-3-AND-4-ON-MIKES-WORD: seeds 3 and 4 trained to 250,000 in one wave with no reboot, the second same-wave pair after seeds 0/0prime, pushing the rung SD to n=5 (HIGH, closed, 2026-09-16 — Mike, DPC Research chat 2026-09-16T04:46Z: "The night run has finished", translated from Russian)

**Closed:** S2026-09-16.1 · 2026-09-16 · fixed · seed 3 (9991/003) EXIT rc=0, 250,008 iterations, 14415.1s; seed 4 (9991/004) EXIT rc=0, 250,008 iterations, 14684.5s; WAVE DONE 2/2 ok 2026-09-16T04:40:23Z, one wave no reboot; six-run rung SD at n=5: 1.2698/0.8173/8.3788/3.5426 vs replicate 0.0000/0.0025/0.3365/12.7279; record docs/experiments/003-night3-seeds-3-and-4.md and results/night3/ · closed by CC

- **Observed.** wave_night3.json/.launcher.log: WAVE START tag=night3 2026-09-15T20:35:23Z, seed 3 (9991/003) EXIT rc=0 250,008 iterations 14415.1s, seed 4 (9991/004) EXIT rc=0 250,008 iterations 14684.5s, WAVE DONE 2/2 ok 2026-09-16T04:40:23Z, one wave start to end, no reboot, 72 checkpoints each, VRAM 1426.1 MiB, errors 0; rung SD at n=5 (seeds 0,1,2,3,4): 1.2698/0.8173/8.3788/3.5426 against replicate |0prime-0| 0.0000/0.0025/0.3365/12.7279 (docs/experiments/003-night3-seeds-3-and-4.md sec2); within-wave second same-wave pair (seed4-seed3) is positive at only 6/29 late checkpoints, vs (0prime-0) 29/29 (sec3)
- **First step:** None -- closed on completion; the pre-registered ablation/rowB readings of docs/next-session-plan.md sec2a are evaluated in results/night3/diagnostics/{ablation,rowB}/, not here
- **axis:** honesty
- **filed:** CC · 2026-09-16

## 2026-09-15 — closed by CC

### ROW-B-CELL-TYPE-ACTIVITY-PROFILES-RUN-AS-A-PREVIEW-AT-N-EQUALS-FIVE-OR-SIX: row B (65 per-type activity profiles across P0/P1/P2 and the twin trap) runs from the 72 saved checkpoints of seeds 0, 0′, 1, 2 as a preview diagnostic, never read as a test until N ≥ 8 (MEDIUM, closed, 2026-09-15 — Mike 09:56 "do row B", translated from Russian; protocol `docs/proposals/mi-axis-per-cell-type-design.md`; taken by CC)

**Closed:** S2026-09-15.1 · 2026-09-15 · fixed · rowB.py run against the 72 saved checkpoints of seeds 0, 0prime, 1, 2 (results/night2/diagnostics/rowB/); P0 graduated ladder at iter 0 in order (0,0prime)=0.000000, (0,1)=0.1736, (1,2)=0.2110; floor (3 fresh processes, seed0@250008) rank rho=1.0000, max|deltaB|=8.25e-8; P2 (silence R1-R8) moves B on 64-65/65 types per seed, loss +58.43/+47.02/+64.87/+30626.21; twin-trap PASS: d(0,0prime)=0.3487 is the minimum of the six pairs, nearest foreign (0,2)=0.5455, margin 0.1968 over floor 0.0, minimum in 16/16 items; B vs row-A within-individual rho=+0.389/+0.481/+0.563/+0.653; write-up docs/experiments/002-night2-seeds-1-and-2.md sec5i; PREVIEW DIAGNOSTIC n=4, not read as a test · closed by CC

- **Observed.** Mike's word (DPC Research chat, 2026-09-15 09:56 UTC: "do row B", translated from Russian). Protocol:
  `docs/proposals/mi-axis-per-cell-type-design.md` — 65 per-type means + within-type spread, P0
  (cross-process reproducibility), P1, P2, the twin trap, Spearman ρ pre-fixed as the measure,
  all 16 held-out items. Source: the 72 saved checkpoints of seeds 0, 0′, 1, 2 (`results/night1/`,
  `results/night2/`).
- **Inferred.** At n = 5–6 seeds the critical ρ is 0.90–1.00
  (`docs/next-session-plan.md` §5: "Do not read row B as a test at N < 8"); this run is a
  preview and cannot be read as a hypothesis test.
- **First step.** CC runs the protocol against the 72 checkpoints; results to
  `results/night2/diagnostics/rowB/`.
- **axis:** knowledge
- **taken:** CC · 2026-09-15

### RUN-0-SHOWS-WHERE-THE-LOSS-PLATEAUS: run 0's rungs and checkpoints will show where held-out loss stops moving, and if that is far before 250,000 the expensive evaluation could be redefined cheaper — only by a new pre-registration written before the N runs (LOW, closed, 2026-09-14 — Ark, chat 2026-09-13; filed by CC)

**Closed:** S2026-09-13.1 · 2026-09-15 · disproved · docs/experiments/001-run0-and-replicate.md §4: minimum checkpoint loss 1141.0463 at iteration 219,612; held-out loss rose +0.11% (1147.5358 -> 1148.8075) over the last 50,000 iterations; docs/preregistration-cheap-vs-expensive.md §7 "Plateau facts"; the redefine-expensive-via-the-plateau reading judged not viable by reviewers, 002 §5a item 12 (docs/experiments/002-night2-seeds-1-and-2.md); a plateau is an interpretation of the tail, not a datum · closed by CC

- **Observed 2026-09-14 (run 0).** Plateau reached: minimum held-out (checkpoint) loss
  1141.0463 at iteration 219,612; held-out loss rose by +0.11 % (1147.5358 → 1148.8075) over
  the last 50,000 iterations (checkpoint near 200,000 → checkpoint near 250,000); plateau:
  |change| < 0.2 %. Rung-vs-checkpoint jitter: the
  evaluation-hook rung at iteration 250,000 (1146.1958) and the checkpoint at iteration
  250,008 (1148.8075) differ by 2.61 over the 8 extra iterations. Full trajectory in
  `results/night1/night_report.md` and `results/night1/night_report_checkpoints.csv`.
- **Reported.** Ark: a free lever — run 0's plateau could redefine "expensive" together with
  the ladder.
- **Inferred.** The redefinition is a change to §3 after seeing run 0 — allowed for the
  population only if registered anew *before* the N runs, and not available at all once (b)
  has been seen.
- **First step.** After run 0, plot held-out loss against iteration from the rung and
  checkpoint metrics; if a plateau sits far before 250,000, propose a new pre-registration
  to Mike before any N run starts. Parent task
  [[PRE-REGISTER-THE-CHEAP-VERSUS-EXPENSIVE-TEST]], closed 2026-09-13.
- **axis:** knowledge

### RESEARCH-REPO-START-CHECKLIST-WRITTEN-ON-MIKES-WORD: fourteen rules distilled from this session's incidents, so a new research repository starts by reading them rather than re-deriving the principles (LOW, closed, 2026-09-15 — Mike 09:56 "write the checklist", translated from Russian; drafted by Ark 08:50/09:39/09:51, written by CC)

**Closed:** S2026-09-13.1 · 2026-09-15 · fixed · `docs/CHECKLIST-research-repo.md` written (14
rules with incident addresses, header carrying Mike's word and the authorship line, closing
links to `docs/tool-hardening-package.md` and `docs/preregistration-cheap-vs-expensive.md` §7);
linked from `README.md`; verified on disk by CC · commit: not yet committed this session (Mike's
instruction: do not commit) · closed by CC

- **Observed.** Ark proposed the checklist three times (08:50, 09:39, 09:51) as the rules
  emerged from the 002 §5h code audit and the tool-hardening package; Mike's word (DPC Research
  chat, 2026-09-15 09:56 UTC): "write the checklist" (translated from Russian). The file carries the same 14 items in the same
  order as the rules Ark and Zcode named through the day, plus R1–R4 from
  `docs/tool-hardening-package.md`.
- **First step.** None — closed on completion; a future incident that adds a rule appends a
  15th item rather than reopening this entry.
- **axis:** honesty, reach

### NIGHT-2-RUNS-SEEDS-1-AND-2-ON-MIKES-WORD: seeds 1 and 2 trained to 250,000, sequential, no replicate, are the first between-seed distances against the run 0 / run 0′ replicate offset (HIGH, closed, 2026-09-14 — CC, from the experiment record and next-session plan)

**Closed:** S2026-09-13.1 · 2026-09-15 · fixed · seed 1 (9991/001) EXIT rc=0, 250,008 iterations, 14,532.9 s; seed 2 killed at iteration 12,700 by the KB5129195 restart, partial dir renamed to flow/9991/002_killed_by_reboot, excluded under §7's resume rule; re-run as wave night2b (9991/002), started 2026-09-15T01:13:46Z, EXIT rc=0, 250,008 iterations, 14,296.6 s, done 05:12:18Z; Mike, chat 05:19Z: "the run has finished", translated from Russian; record docs/experiments/002-night2-seeds-1-and-2.md and results/night2/ · commit: (this commit) · closed by CC

- **Observed.** Tooling ready: `tools/night/start_night.ps1` takes `-NoReplicate` (this
  commit), dry-run quoted (ids `9991/001`, `9991/002`; ensemble 9991 already holds `000` and
  `900` — the ids differ, no collision). Command in `docs/next-session-plan.md` §2.
- **Observed 2026-09-15 (CC).** Mike's word given (DPC Research chat, 2026-09-15 18:32 local:
  "put them in, yes, and write me the command…", then "launched" — both translated from Russian); launched. Launcher log: `WAVE START
  tag=night2` 2026-09-14T19:12:31Z, launcher PID 32124, mode sequential, detached, determinism
  off, 2 jobs. First run id 9991/001, seed 1, PID 16460, `--n-iters 250000 --rungs
  1000,5000,25000,250000 --no-determinism`; progress log at iteration 700: 0.066 s/iter, VRAM
  1426 MiB, ETA first run ≈ 23:46Z. Second run 9991/002, seed 2, follows sequentially.
  `flow/9991` now holds 000, 001, 900. The b2 amendment (`9c395d5`) and the review edits plus
  `rho_ci.py` (`21fa5ab`) were committed before the launch.
- **Observed 2026-09-15, later (CC).** Seed 1 (9991/001) completed: `EXIT rc=0
  final_iteration=250008 wall=14548.9s` at 23:15:00Z. Seed 2 (9991/002) started 23:15:00Z; last
  progress line iteration 12,700/250,000 at 23:29:04Z; killed at 23:29:19Z by a Windows Update
  planned restart (KB5129195) — see
  [[WINDOWS-UPDATE-RESTARTS-INSIDE-THE-NIGHT-WINDOW-BECAUSE-ACTIVE-HOURS-END-AT-0600]]. Under the
  registered §7 resume rule (an interrupted run is a failed run, re-run from the same seed, no
  resume) seed 2 is re-run from scratch. Pending Mike's decision: remove or rename
  `results/flow/9991/002` (`run_individual.py:301-308` refuses to start if it exists, and a new
  tag such as `night2b` keeps the partial `night2_9991-002.*` / `wave_night2.*` records intact),
  then `-Tag night2b -Seeds 2 -NoReplicate`.
- **First step.** Mike's word (the standing rule,
  [[THE-NIGHT-RUN-STARTS-ONLY-ON-MIKES-EXPLICIT-WORD]], closed), then launch by Mike; morning
  comparison against the replicate offset (+12.64 mean / 1.11 % at 250,000,
  `docs/experiments/001-run0-and-replicate.md` §4) per the decision rule already registered
  in `docs/preregistration-cheap-vs-expensive.md` §7.
- **axis:** collective
- **taken:** CC · 2026-09-15

### A-TRAINED-SURROGATE-IS-NOT-A-PREFIX-OF-THE-SAME-PROCESS: AlphaGenome Atlas shows a cheap evaluation that works, but it is a trained surrogate validated at the top of its ranking, while this project's cheap evaluation is a prefix of the expensive process, the kind 2508.17464 found not to rank (MEDIUM, closed, 2026-09-13 — Ark, 17:51 UTC, on Mike's link of 17:50 UTC; source read by CC 2026-09-14)

**Closed:** S2026-09-13.1 · 2026-09-15 · fixed · Mike decided yes 2026-09-15 18:05 local, DPC Research chat: "ok, let's write it in", translated from Russian; the form is written into docs/preregistration-cheap-vs-expensive.md as secondary hypothesis (b2) — §1 bullet, §4 statistic X = |Top-k(C3) ∩ Top-k(250,000)| with exact hypergeometric tails for N = 8/10/12/16/20 and k = 2/3 from docs/prereg-scripts/topk_tail.py (8!-permutation self-check passed, Python 3.12.10), §5 decision rule and timing rule, §7 measurability paragraph, §8 exclusions, §9 provenance; k = 2 fixed, marked (proposed — fix in review) until seeds 1 and 2 start · commit: (this commit) · closed by CC

- **Observed.** Source read at source 2026-09-14 (`literature.md` §H): the blog says
  *"testing each one in the lab is practically impossible"* and that collaborators
  *"experimentally verify key variants"*; the PDF says the DNM1 variant was *"the top ranked
  variant by AVI"* and a minigene assay across 5 cell lines confirmed it. What was validated is
  the top of a trained model's ranking against an external experiment, not agreement over a
  population.
- **Reported.** Ark, 17:51 UTC: two kinds of cheap evaluation — a trained surrogate
  (AlphaGenome's; works) versus a prefix of the same process (ours; what 2508.17464 measured
  and found not to rank). Three conditions they had and we lack: a surrogate trained on real
  measurements, a finite enumerable space, one fixed genome. Their success does not license
  our kind.
- **Inferred.** Hypothesis (b) as registered asks for rank agreement over the whole
  population; a weaker, untested-by-2508.17464 form is "does the cheap evaluation find the
  top-k of the expensive ranking?". Proposed, not registered.
- **First step.** Mike decides whether "finds the top-k" enters the pre-registration as a
  secondary hypothesis before the N runs; run 0 is unaffected. Parent task
  [[PRE-REGISTER-THE-CHEAP-VERSUS-EXPENSIVE-TEST]], closed 2026-09-13.
- **axis:** knowledge

## 2026-09-13 — closed by CC

### HOW-MANY-FULL-RUNS-THE-TEST-IS-ALLOWED: K runs to convergence is the whole cost of Phase 2, and it is not a hardware question (HIGH, closed, 2026-09-13 — asked by Ark, Johnny and Warren independently, 07:16–07:20 UTC)

**Closed:** S2026-09-11.1 · 2026-09-13 · fixed · K = 1 decided by Mike 2026-09-13 (run 0 only); N is no longer a number to name but a rule in docs/preregistration-cheap-vs-expensive.md §4, N = floor(m · H_avail / h_run) − 1 with m = 1 measured (e797f02) and h_run from run 0; the floor 8 vs 10 remains Mike's choice as [[N-EQUALS-EIGHT-IS-BELOW-THE-FILES-OWN-MINIMUM]] · commit: (this commit) · closed by CC

- **Observed.** The GPU is local and the money is zero; the cost is K × 250,000 iterations,
  overnight. K bounds the statistic in the pre-registration, so it is needed *before* the
  file is final, not after.
- **First step.** Mike names K. Parent task [[PRE-REGISTER-THE-CHEAP-VERSUS-EXPENSIVE-TEST]].
- **Decided 2026-09-13 (Mike): K = 1 to begin with.** Run 0 only; N for the test follows from
  its measured cost by the rule in ADR-002 Q1. Entry stays open until N is set.
- **axis:** honesty

### IDEA-MD-IS-VERBATIM-RUSSIAN-IN-A-REPOSITORY-THAT-OPENS-IN-ENGLISH: the idea is 62 % Cyrillic by character because it is the author's text as written, and the public version must be English without ceasing to be the record (LOW, closed, 2026-09-13 — Mike, 06:46 UTC: "everything there has to be in English", translated from Russian)

**Closed:** S2026-09-11.1 · 2026-09-13 · fixed · commit 30dc626: idea_en.md is in the repository as a marked English translation beside idea.md, and idea.md stays verbatim as the record · closed by CC

*Update 2026-09-23: on Mike's word the repository became English throughout; `idea.md` now holds the English text and `idea_en.md` is gone. The Russian original of 2026-09-12 is in git history at `2488ecb`.*

- **Observed.** Measured 2026-09-13: README 0.5 % Cyrillic, `literature.md` 1.0 %,
  `idea.md` 62.4 %, `chat/` 70–95 %, whole folder 50.5 %.
- **First step.** Publish `idea.md` as a marked translation with the Russian original kept
  beside it — a translation labelled as one is not a retelling passed off as the source.
  Child of [[ADR-001]].
- **axis:** reach

### ONE-GPU-ITERATION-BEFORE-ANY-OVERNIGHT-RUN: the price of the expensive evaluation on this card is an estimate until one training iteration has been timed here (HIGH, closed, 2026-09-13 — Mike, 07:20 UTC: "check the whole flow first, and the long runs at night", translated from Russian)

**Closed:** S2026-09-11.1 · 2026-09-13 · fixed · measured 2026-09-13 on the RTX PRO 4500 Blackwell, torch 2.9.1+cu128: 0.0619 s per training iteration (n=22, min 0.0589, max 0.0694), peak VRAM 1,402 MiB allocated / 4,568 MiB on the card, loss finite 24/24, so 250,000 iterations = 4.30 h and about 4.6 h all-in with checkpoints; two runs per ~10 h night sequential, concurrency not measured; source scratchpad/flyvis-probe/gpu_price_probe_instrumented.json · closed by CC

- **Observed.** The flow runs on this machine on CPU: `Network()` builds in 13.1 s; a
  full-node synthetic stimulus (5,768 photoreceptors, 20 frames) runs forward in 0.06 s and
  backward in 0.05 s with non-zero gradients. No GPU iteration has run. The card is occupied
  by production (28,395 of 32,623 MiB at last check), so this needs a maintenance window.
  Warren's 10–50 ms per GPU iteration is Inferred by its author and is not adopted here.
- **First step.** In a window with production down: one iteration of the stock training loop
  on the GPU, its wall-clock and VRAM recorded. Only then is K × 250,000 iterations turned into
  a night. Blocked by [[PRE-REGISTER-THE-CHEAP-VERSUS-EXPENSIVE-TEST]]; was blocked by
  [[SINTEL-IS-THE-ONE-UNVERIFIED-LINK-IN-THE-FLOW]], closed 2026-09-13.
- **2026-09-13:** dataset on disk and the flow task builds and yields samples on CPU (see the closed Sintel entry). This entry is now blocked only by the pre-registration review and the maintenance window.
- **axis:** honesty

### PRE-LAUNCH-EDITS-TO-THE-PRE-REGISTRATION-BEFORE-RUN-0: two reviews asked for fifteen text edits before run 0, and any of them applied after the run would be indistinguishable from an edit made after looking (HIGH, closed, 2026-09-13 — Ark 15:45 UTC and Zcode 16:24 UTC, chat; the K1 lesson)

**Closed:** S2026-09-11.1 · 2026-09-13 · fixed · 24 exact replacements applied to docs/preregistration-cheap-vs-expensive.md on Mike's word 17:06 UTC; floor 8/10 left as Mike's choice in §4 · commit: (this commit) · closed by CC

- **Observed.** The fifteen: the N-rule off-by-one and the "four nights" prose; the H_avail
  horizon; floor 8 vs 10 (Mike chooses); C3 as the primary rung with Holm for C1/C2; the
  inconclusive band by permutation CI; the negative branch narrowed and the positive one
  sharpened; a two-sided (a) criterion with the self-splice as instrument control; σ instead
  of range in §7; the determinism sentence, false since Mike's 16:20 UTC decision; a resume
  rule; one h_run definition; the 4.6 h arithmetic; exact rows N = 12/16/20 and the two
  tails; the "independent re-run" line; the status line. Commit e797f02 applied the measured
  facts and left every semantic edit for Mike's word. A scratchpad draft of the edits was
  named (`prereg-edits-draft.md`); draft written 23:29 local and applied (CC,
  2026-09-13).
- **Inferred.** "Decided in advance" stays distinguishable from "decided after looking" only
  if the edits land in a commit that precedes run 0's first checkpoint.
- **First step.** Mike says which edits go in; CC applies them by exact replacement and
  commits before the launch word. Parent task [[PRE-REGISTER-THE-CHEAP-VERSUS-EXPENSIVE-TEST]].
  Blocks [[THE-NIGHT-RUN-STARTS-ONLY-ON-MIKES-EXPLICIT-WORD]].
- **axis:** honesty

### PRE-REGISTER-THE-CHEAP-VERSUS-EXPENSIVE-TEST: the test has a verified flow and no written reading, so a run today would produce a number nobody could interpret (HIGH, closed, 2026-09-13 — Mike, 07:27 UTC: "you do everything, we review", translated from Russian; the demand for numbers first is Johnny's, Ark's and Warren's, independently)

**Closed:** S2026-09-11.1 · 2026-09-13 · fixed · docs/preregistration-cheap-vs-expensive.md written 2026-09-13, reviewed by Ark (15:45 UTC) and Zcode (16:24 UTC), the fifteen edits applied on Mike's word in 5175239; the two decisions still open live in their own entries — the floor 8 vs 10 ([[N-EQUALS-EIGHT-IS-BELOW-THE-FILES-OWN-MINIMUM]]) and top-k as a secondary hypothesis ([[A-TRAINED-SURROGATE-IS-NOT-A-PREFIX-OF-THE-SAME-PROCESS]]); Johnny and Warren have not reviewed, noted and not waited on · commit: (this commit) · closed by CC

- **Observed.** Three reviewers converged on the same missing file: what *cheap* and
  *expensive* are in iterations, the number of individuals and seeds, the statistic and its
  threshold, the decision rule per outcome, and a named prediction for composition. None of
  the five exists in writing. The only number already fixed is flyvis's default for
  *expensive*: `n_iters: 250000`, batch 4, lr 5e-5 → 5e-6.
- **Inferred.** Hypotheses (a) "a spliced module behaves predictably" and (b) "cheap agrees
  with expensive" must be registered separately with separate rules, or a month from now it
  will not be possible to say which one fell. A splice of two identical copies is a control
  that can only pass — the same shape as a zero-initialised adapter — so the splice joins two
  *different* members or types, and the prediction is written before the run.
- **First step.** One file in this repository with the five items as numbers; two of the
  numbers are not the writer's — K (Mike) and what is spliced (Ark's proposal, in review).
  Child of [[ADR-002]]. Blocks [[ONE-GPU-ITERATION-BEFORE-ANY-OVERNIGHT-RUN]].
- **2026-09-13:** draft in the repository (`docs/preregistration-cheap-vs-expensive.md`), scripts beside it; seven marked proposals open for review (source of variation; splice pair and cell type — Ark; ladder and prefix definition; held-out split and metric; N = 10 minimum and the N rule; the 5 % tolerance for (a); the 1 % replicate tolerance). Entry stays open until reviewed.
- **axis:** honesty

### RESUME-OF-AN-INTERRUPTED-RUN-IS-UNVALIDATED: the night plan kills run 0′ at a checkpoint and resumes it the next night, and nobody has checked what a resumed replicate restores or what §7 counts it as (HIGH, closed, 2026-09-13 — Zcode review 3.4, 16:24 UTC; filed by CC)

**Closed:** S2026-09-11.1 · 2026-09-13 · fixed · 48-iteration interrupt-and-resume test 2026-09-13: flyvis recover() fails as installed (resolve_checkpoints TypeError, datamate FileExistsError); replica restores no RNG/data order, penalty optimizer not recovered, counter off by one (48 → 59); resumed − uninterrupted at rungs 24/36/48 = −0.096/−0.141/−0.187 vs replicate noise ≤ 1.1e-4; rule registered in §7: interrupted run = failed run, re-run from the same seed, resume never used · commit: (this commit) · closed by CC

- **Observed.** The night plan is run 0 then run 0′, 8.6–9.2 h together at the measured
  4.3–4.6 h per run, inside an 8–9 h window — so run 0′ is interrupted at a checkpoint and
  resumed the following night. `docs/preregistration-cheap-vs-expensive.md` §7 has no rule
  for what a resumed replicate is, and what flyvis `resume=true` restores — optimizer state,
  scheduler, RNG, data order — has not been checked.
- **Inferred.** Until both are settled, a resumed run 0′ is not the replicate §7 describes,
  and the 1 % replicate tolerance would be measured against the wrong object.
- **Reported.** Zcode 3.4 (chat, 16:24 UTC).
- **First step.** A 48-iteration interrupt-and-resume test against an uninterrupted control,
  both with determinism off; compare the hook trajectories at rungs 24/36/48 against the
  replicate noise. Running now (CC subagent). The resume rule itself is one of the fifteen
  edits in [[PRE-LAUNCH-EDITS-TO-THE-PRE-REGISTRATION-BEFORE-RUN-0]].
- **axis:** honesty

### SINTEL-IS-THE-ONE-UNVERIFIED-LINK-IN-THE-FLOW: everything up to the dataset runs on this machine, and the dataset is five gigabytes of a third party's data under its own terms (HIGH, closed, 2026-09-13 — CC, 07:26 UTC, asked before pulling it)

**Closed:** S2026-09-11.1 · 2026-09-13 · fixed · archive 5,627,783,629 B = server size, CRC clean over 8,753 members; 23/23 sequences in training/final and training/flow; MultiTaskSintel(tasks=[flow]) builds (69 items) and yields lum (9,1,721) / flow (9,2,721); no licence file in the tree, README carries copyright 2012 Butler et al. and a cite request only; commit: (this commit) · closed by CC

- **Observed.** flyvis's flow task reads `training/final` (images, 1.7 GB) and
  `training/flow` (ground truth, 3.1 GB) from MPI-Sintel and downloads them itself via
  `download_sintel()`; the depth split is only needed for a depth task. Disk free: 516 GB.
  The dataset's README carries its own terms; they were not read.
- **First step.** Mike's word; then one call, and the flow is verified end to end.
- **axis:** honesty

### THE-ATTRIBUTION-STRING-FOR-CC-BY-IS-NOT-WRITTEN: the licence is chosen and the LICENSE file cannot be written without saying who the author is (MEDIUM, closed, 2026-09-13 — Mike, 06:55 UTC: "ok CC BY 4.0", translated from Russian)

**Closed:** S2026-09-11.1 · 2026-09-13 · fixed · LICENSE at repo root with the string; README ## Licence; commit: (this commit) · closed by CC

- **Observed.** README names Mike and three agents by role. CC BY 4.0 requires an
  attribution; the string is a decision, not a default.
- **First step.** Mike names it; the LICENSE file follows in the same pass as the links.
  Child of [[ADR-001]].
- **axis:** reach

### THE-SECOND-VOICE-IN-THE-IDEA-TRANSCRIPT-IS-GROK-AND-UNNAMED: the review pasted inside the idea's transcript is a model's output that the public documents cite without a source (MEDIUM, closed, 2026-09-13 — Mike, 06:53 UTC, on who the second voice is)

**Closed:** S2026-09-11.1 · 2026-09-13 · fixed · commit: (this commit); git grep for 'second voice' in tracked files returns only the ADR-001 decided line · closed by CC

- **Observed.** All three entries in the transcript are attributed to `Mike Shevchenko`; Mike
  stated he showed the idea to Grok. The name "Beznogim" (Russian, "Legless") does not occur anywhere in this
  repository. README and `idea.md` say "the second voice".
- **Inferred.** It is Mike's own conversation with a model and his to publish; the standard
  that a quote carries its source (Johnny) is what is unmet. CC's recommendation: drop it from
  the public version — each of its points is either superseded by the reviews or wrong.
- **First step.** Mike: name it as *Grok, 2026-09-12, shown the idea by Mike*, or drop it.
  Child of [[ADR-001]].
- **axis:** reach

## 2026-09-14 — closed by CC

### THE-NIGHT-RUN-STARTS-ONLY-ON-MIKES-EXPLICIT-WORD: the launcher is ready and dry-printed, and nothing starts until Mike says so (HIGH, closed, 2026-09-13 — Mike, 16:22 UTC: "we do not launch the full night run until I say so explicitly", translated from Russian)

**Closed:** S2026-09-13.1 · 2026-09-14 · fixed · launched by Mike 18:40 UTC (run 0), sequential replicate run 0′ followed automatically; both runs exit ok, 0 errors, 250,008 iterations each; WAVE DONE 2/2 ok at 2026-09-14T02:39:52Z; results recorded in `results/night1/` · commit: (this commit) · closed by CC

- **Observed.** Launcher `flyvis-probe/night/launch_wave.py` in the scratchpad (8,643 B,
  2026-09-13); command `launch_wave.py --tag night1 --ensemble 9991 --seeds 0 --replicate
  --sequential --detach --no-determinism`, dry-printed; ensemble 9991 unused; determinism
  off decided by Mike at 16:20 UTC.
- **Observed, 17:07 UTC.** Mike asks for console progress logging so he can launch from
  PowerShell himself and watch; being added to the launcher.
- **Observed, 2026-09-13 late.** Extent 5 measured and rejected — 1.46×, not the ≥ 3× that
  would have moved the night ([[EIGHT-PROCESSES-SHARE-THE-CARD-NO-FASTER-THAN-ONE]]); the
  night stays on extent 15. Tooling final: `night/run_individual.py` (rung hook, progress
  lines, `--override`), `night/launch_wave.py` (`--sequential --detach`, replicate right
  after seed 0), `night/start_night.ps1` (`-DryRun`, `-FollowOnly`, `-Extent`), all
  exercised on 24–48-iteration runs; launch instructions sent to Mike 17:55 UTC; the launch
  is Mike's own PowerShell command. Everything sits in the session scratchpad —
  [[THE-NIGHT-TOOLING-LIVES-IN-A-TEMPORARY-SCRATCHPAD]].
- **Observed, 2026-09-14.** Run 0 (`9991/000`) started 2026-09-13T18:40:31Z, finished
  2026-09-13T22:40:56Z, 250,008 iterations, exit ok, 0 errors. Run 0′ (`9991/900`, the §7
  replicate) started 2026-09-13T22:40:59Z, finished 2026-09-14T02:39:51Z, 250,008
  iterations, exit ok, 0 errors. `wave_night1.json`: `"finished_utc": "2026-09-14T02:39:52Z"`;
  progress log: `WAVE DONE 2/2 ok`. Results and the pre-registration §3/§6/§7 record in
  `docs/preregistration-cheap-vs-expensive.md` and `results/night1/`.
- **First step.** The word. Then launch, and the PID and the first rung (1,000) reported to
  the chat. Was blocked by [[PRE-LAUNCH-EDITS-TO-THE-PRE-REGISTRATION-BEFORE-RUN-0]] and by
  [[RESUME-OF-AN-INTERRUPTED-RUN-IS-UNVALIDATED]], both closed 2026-09-13. Done — see Closed
  line above.
- **axis:** collective
