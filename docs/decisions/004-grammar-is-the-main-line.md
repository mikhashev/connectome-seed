---
adr: 004
title: "The grammar track is the main line, and measuring the fly is instrumentation for it"
status: accepted
date: 2026-09-20
deciders: [Mike]
consulted: [Ark, CC, Zcode, Johnny]
informed: []
depends_on: [ADR-002]
related: [ADR-002, ADR-003]
supersedes: []
session: DPC Research group thread, 2026-09-17 → 2026-09-20
axis: knowledge
---

## Context and Problem Statement

The project's goal is stated in the group description in the owner's words: **"to learn to
make an elephant out of a fly"**. The long form was written by the owner on 2026-09-12 and is
committed in the repository as `idea.md` (English; the Russian original of 2026-09-12 is in
git history at `2488ecb`, and the English rendering is dated 2026-09-13). It has five points and names its own principal artifact: **not a video of an
elephant, but an evolutionary tree** — which mutation appeared, which module was inherited from
the fly, what grew, where the lineage broke, which skills survived the change of body.

Between 2026-09-17 and 2026-09-20 the work was almost entirely on a different object: nights
1–5, the reachability endpoint, the per-cell-type readout, the instrument's floor, `stop_iter`.
That work was sound and it was necessary — a number that cannot be read is not a number — but
by 2026-09-20 three things had drifted apart:

1. **The three top-level documents no longer describe the project.** `README.md` still says
   "idea, not started. No code, no runs, no repository". `ROADMAP.md` carries the grammar only
   as a sub-branch ("Step 3 — genome", status "Not started") inside the diagnostics section,
   and one of its lines — "Choosing the genome representation … stays off this roadmap" — reads
   as a prohibition on precisely the work now planned. `VISION.md` names the inherited grammar
   but presents cheap-versus-expensive as the project's single principle.
2. **The primary source had stopped being read.** A survey on 2026-09-20 found that no
   participant in the thread had cited `idea.md` at all: the goal had been reconstructed from
   paraphrases by two agents, and in that reconstruction it had narrowed to the first of its
   five points. The owner's own text, dated and committed, was passed over in favour of a
   summary of it.
3. **The measurement line's purpose had been lost.** No document answered why the fly must be
   measured at all — and the answer was already in the repository: point 4 of `idea.md`
   ("local relaxation = the descendant's life") *is* the cheap/expensive pair, and the closing
   annotation of `idea.md` records that the literature has measured that very mechanism as a source of
   mis-ranking.

## Decision Drivers

- **The grammar needs no GPU and is not blocked by the nights.** `ROADMAP.md` says so in as
  many words; it has been true since 2026-09-16 and has been rediscovered as a fresh idea more
  than once.
- **The repository is the source of truth for its own goal.** A goal held in a chat paraphrase
  cannot be audited, dated, or checked for drift — and the drift above happened while the
  primary source sat in the repository root.
- **A restated goal must fit on one page and be quotable.** If it does not, the next session
  reconstructs it again, from whoever happens to be talking.
- **The two lines are not independent.** The measurement line does not merely accompany the
  grammar: what the grammar must produce is constrained by what an instrument can distinguish.
  Measuring the fly is how one learns what an elephant has to be.

## Decision

**The goal of this project is the five points of `idea.md`, and its artifact is the
evolutionary tree. The grammar track (Path I) is the main line. Measuring the fly is
instrumentation for it — not a gate on designing the grammar, and not a distraction from it.**

Concretely:

1. **The grammar track starts now**, in parallel with the measurement line, and is not blocked
   by the number the nights are accruing. Growing anything remains blocked until Phase 2 has a
   number — *designing* is not growing, and the prohibition is narrowed to the former.
2. **The goal is quoted from `idea.md`, never restated from chat.** Every document that states
   it carries all five points — the inherited grammar; the body-and-brain curriculum (fly →
   beetle → six-legged truck → small quadruped → heavy quadruped); the USPEX operators on a
   living graph; the descendant's "youth" before measurement; the multi-objective fitness with
   a closed arena set — and the artifact: a tree, not a video.
3. **The grammar is named as the first step, not the whole goal.** The owner's own words: it is
   the next step he named, and "almost everything else depends on it" — which is not the same
   as saying the goal is the grammar.
4. **The status of the measurement line is: parallel, with the grammar as the main line.**
   *(No source settled this sentence until the owner did: Mike, 2026-09-20 09:27 UTC — see Open Questions, Q1.)*
5. **Project state lives in one place — `ROADMAP.md`.** The plan stays the home of design; the
   handover brief stays the home of the reading list. A status repeated in three documents
   diverges in three ways.

### Rationale

The alternative — letting the documents keep describing a version of the project that no longer
exists — is not neutral. `README.md` currently asserts that there is no code and no runs, in a
repository with five nights of runs and a committed note on the genome; that is not a stale
sentence, it is a false one, and the first outsider to read it is misled. The second
alternative — keeping the goal in the thread and in review messages — is what produced the
narrowing to point 1 and the loss of point 4: a paraphrase of a paraphrase is not a
specification.

## Amendment — 2026-09-20 10:15 UTC: the measurement line is paused

Decision point 4 above said *parallel*. Later the same morning the owner narrowed it: "Pause the fly → grammar (point 1)" (Mike, owner, DPC Research group, 2026-09-20 10:15 UTC, translated from Russian). The measurement line — nights, held-out loss, the ADR-002 condition, the perturbation ladder — is **paused, not cancelled**: no new night is run and no reading of it is extended until the owner resumes it. Work goes to point 1 of `idea.md`, the representation of the genome. The instruments and records of the measurement line stay as they are; its open board entries stay open and are marked as paused, not closed. Everything else in this record stands.

## Amendment — 2026-10-07 UTC: the measurement line resumes for step A only

**Decision.** The owner resumes the measurement line **narrowly**: for step A of ADR-002 only, a
reading of the per-checkpoint curves already on disk (`results/night5/night_report_checkpoints.csv`,
72 checkpoints × 10 runs). No new night is run, and no other reading of the line is extended,
until the rule that interprets step A (step B) is written and committed. (Mike, owner, Claude Code
session, 2026-10-07, "1. yes 2. yes" to CC's two questions, translated from Russian; posted to the
DPC Research group the same day. The choice of ADR-002 as the next line: Mike, DPC Research group,
2026-10-07 13:25:33 UTC, "ok ADR-002" (translated from Russian).)

**Criterion (why resume, in ADR-005's admission form).** Step A closes a number the forward path
depends on: whether the failure of the cheap estimate is a property of the **substrate** (no
checkpoint at which individuals are told apart from reruns of themselves) or of **where the probe
was placed** (some checkpoint where they are). The first means a new substrate or a new measure
(costly); the second means a new cheap rung (cheap). Point 4 of `idea.md` (the offspring's short
life as its evaluation) stands on that answer.

**How step A is done** (reviews: Ark 13:45:09 UTC and Johnny 13:48:08 UTC, DPC Research group,
2026-10-07, both with their decision skills):
- **The computation is fixed by CC, before anyone reads the curve:** at each checkpoint, the
  between-individual SD and the pooled within-individual (replicate) SD, each with its degrees of
  freedom, in the checkpoint field only. The hook-field numbers do not enter it
  (`docs/preregistration-reachability-endpoint.md:114`). It is reviewed for logic only (ADR-003).
- **The threshold that reads the curve as "told apart", and the definition of the cheap rung
  (Ark's D4, which no text yet supplies), are written by a blind author** (ADR-003). Constants
  derived from the design (degrees of freedom, number of runs and checkpoints, checkpoint spacing)
  need no defence. **[Owner's decision pending, Ark 2026-10-07 16:28:50 UTC:]** a statistical rule
  cannot be written with structural constants alone; at least a declared significance level and a
  correction for reading 72 correlated checkpoints are named numbers. Proposed: such constants are
  admitted only if named, counted and justified in the rule, and no other kind is admitted. The
  owner launches the blind author; CC writes the brief without values.
- **The curve is computed only after that rule is committed.**
- **Falsifier (Johnny; restated after Ark's review, 2026-10-07 16:28:50 UTC):** the individual is
  not told apart by held-out loss on this substrate, and the ADR-002 condition is unmeetable with a
  seed-only population, if at no checkpoint the ratio of between-individual to replicate SD lies
  outside the range the rule calibrates for **no individual differences**. That range is centred
  near 1, not 0 (with one run per individual, the between-individual spread contains the replicate
  spread), and its width is set by the 5 and 4 degrees of freedom. "Ratio above 1" alone is not the
  falsifier: under no differences it happens at about half the checkpoints.

The rest of the 2026-09-20 pause stands: the perturbation ladder, new nights and the other paused
board entries stay paused.

## Amendment — 2026-12-24 UTC: the main line is staged by ADR-008

[ADR-008](008-pilot2-central-brain-and-vnc-grammar-substrate.md) (accepted by Mike, 2026-12-24)
stages the main line, point 1 of `idea.md`, on the adult central brain and VNC:

- **Step 1** measures the between-individual transfer ceiling and the null floor.
- **Step 2** tests compact developmental wiring seeds against those baselines.

ADR-002 step A and the `flyvis-65` structural mutants (ADR-007 item 4) stay separate supporting
lines. The priority of the grammar track is unchanged.

## Consequences

- **Positive:** the road to the goal stops depending on any agent's memory of the chat; a
  newcomer can read the goal, its source, its date and its author in-tree; the measurement line
  acquires a stated purpose instead of an implicit one.
- **Negative:** three documents must be edited together, and an edited line shifts every
  line-number reference below it. `graph.json` and `atlas.html` are derived from these files
  and must be rebuilt alongside the commit (they are ignored by git); the quarantine scan must be re-run, because one of
  the three files is not currently on the exclusion list.
- **Neutral:** the blind registration (Path II) is deferred, not cancelled; this ADR does not
  change its scope.

## Confirmation

- [ ] `README.md`, `VISION.md`, `ROADMAP.md` each state the goal with all five points and cite
      `idea.md` with author and date.
- [ ] The goal statement in the repository and `idea.md` agree sentence by sentence; no claim
      about the goal is traceable only to the chat.
- [ ] `ROADMAP.md` has a section for the grammar track with named owners, outside the
      diagnostics section.
- [ ] The line that reads as a prohibition distinguishes *growing* from *designing* in as many
      words.
- [ ] No line-number reference below the edited region is stale; `graph.json` no longer carries
      a pre-edit position for the generated block.
- [ ] `contamination_scan.py --required` passes; `README.md` is not newly excluded.

## Scope

- `README.md` — status line; a section "The goal, in the owner's own words"
- `VISION.md` — the goal paragraph; which line is primary as of 2026-09-19
- `ROADMAP.md` — the grammar track moved out of the diagnostics section; the prohibition line
  narrowed
- `graph.json`, `graph.html`, `atlas.html` — regenerated at the same time; all three are ignored by git, so they never appear in the commit
- `docs/briefs/2026-09-19-genome-track-handover.md` — unchanged (its reading list is not state)

## Open Questions

- **Q1 — ANSWERED (Mike, 2026-09-20 09:27 UTC: "yes", translated from Russian).** Does the owner confirm the reading —
  grammar as the main line, the measurement line parallel to it? No source settles this; every
  document that encodes the reading is citing an agent, not the owner. — Mike
- **Q2:** What exactly is "the elephant" beyond the grammar? The five-point reading is
  unopposed and unconfirmed; alternative readings have never been put in writing. — Mike
- **Q3:** The grammar track's three pieces — the design around S2 with label provenance, the
  note on what a genome is here, the C6 control specification — are **all three assigned**
  (`ROADMAP.md`, `docs/briefs/2026-09-19-genome-track-handover.md`). **One is delivered** (CC's
  note, committed in `effaff2`); **two are unwritten**: this design (Ark) and the C6
  specification (Zcode). — Ark

## Authors

- **Mike** — Decision; the goal text (`idea.md`, 2026-09-12)
- **Ark** — Draft; the finding that the goal's primary source had never been cited, and that
  the goal had narrowed to point 1 of 5 in every paraphrase of it
- **CC** — The survey of the three documents against the goal, and the patch
- **Zcode, Johnny** — Review

## References

- `docs/decisions/001-publication-shape.md` — the convention this ADR follows (quote carries
  its source; plain attribution into chat)
- `docs/decisions/003-blind-authorship-after-the-numbers.md` — the deferred registration
- `idea.md` (2026-09-12; English translation of 2026-09-13; the Russian original is in git
  history at `2488ecb`) — the primary source
- `docs/notes/2026-09-20-what-is-the-genome-here.md` — what the substrate supplies today
