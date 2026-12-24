**Gap closed:** `idea.md` point 1, "the seed is not all the weights, but a heritable grammar". Step 1 showed
that there is room to judge a seed. This step asks whether a compact rule that reads only developmental
labels can generate wiring it was never shown.

# Pilot 2, Step 2: a developmental seed for the central brain (Tier 1)

**Status:** DRAFT, revision 3. Anti and Zcode reviewed it and have no objection to a freeze (§12). Not frozen. No code written, nothing fitted, no connection
weight read for it.
**Depends on:** `ADR-005`, `ADR-006`, `ADR-007`, `ADR-008`; grid, folds, masks, seal, edge rule and metric of the
[Step 1 plan](2026-12-24-pilot2-central-brain-grammar-tier1.md), §4 to §6, unchanged unless stated here.

## 1. Admission sentence (ADR-005)

It closes one number on the forward path: the share of the between-individual room `R` that a compact
developmental rule recovers on wiring it has not seen.

## 2. Numbers seen before this plan

- **Step 1** ([RESULT.md](../../results/genome/pilot2_step1/real/RESULT.md)): `AP(F)` `0.029` and `0.031`; `R` `0.717`
  (male as target) and `0.723` (FlyWire as target); `R(S_block)` `0.235` and `0.254`; `RICH` `0.129` (male) and
  `0.135` (FlyWire). They were read on dev folds `0..7`, the folds used again here.
- **Annotations only, for this plan:** the `4,112` scored types fall into `270` groups with the same
  hemilineage and neurotransmitter; `4,039` (FlyWire) and `3,968` (male) have located cell bodies on both sides.
- **Soma position, folded over the midline (§3), carries the hemilineage but hardly the type.** Measured by Anti and
  Zcode, repeated by CC. The nearest other type by mean position belongs to the same hemilineage in `76 %`
  (FlyWire) and `75 %` (male). Inside a group of one hemilineage and transmitter the nearest other type lies `3.5` and
  `3.7` um away (median), and a neuron is nearest to the mean of its own type in `4.8 %` and `7.2 %` of cases,
  against `5.3 %` and `5.5 %` with shuffled type names.
- Nobody has fitted anything like §4 to these data. The author's guess, not used by any rule: the seed beats
  `N1` and recovers well under half of `R`.

## 3. What the labels are made of

- **Hemilineage** in FlyWire was assigned from cell body fibre tracts and morphology, by comparison with
  light-level clones (Schlegel et al. 2024, [doi:10.1038/s41586-024-07686-5](https://doi.org/10.1038/s41586-024-07686-5),
  read through PubMed Central). It is not made from synaptic wiring. The male labels were transferred by matched
  cell type (Berg et al., Methods), so they are not independent; this plan uses the FlyWire label in both animals. The
  neurotransmitter is FlyWire's as well, given to the male by type name.
- **Cell types** are: the 3,200 new central-brain types came from clustering by morphology **and** connectivity
  within each hemilineage (same source). Which neurons form a row is therefore partly read off wiring, as in Step 1.
- **Soma position needs a repair.** Step 1 averaged a type over both hemispheres, which puts most types near the
  midline and loses the left-right coordinate. That may have weakened `RICH`, a reported arm; the Step 1 verdict does
  not read it. Here the left-right coordinate is the distance from the midline, taken as the mean of the median left and
  median right soma of that animal, before averaging. The change comes with a test that fails on the Step 1 code.

## 4. The seed `G`

One small network, the same for every pair of types: a "g-network" (Shuvaev et al. 2024,
[literature.md](../../literature.md) §A.1) keyed on developmental labels and not on cell identity.

- **Reads, for source and target type:** hemilineage, neurotransmitter, folded soma position, and the distance
  between the two somas. **Never reads** the type's name, degree or any wiring.
- **Soma input is really quantised:** each axis is cut into 256 equal steps between the lowest and highest scored
  type of that animal and scaled to `[-1, 1]`; the distance is computed from the quantised positions, in units of
  100 um. Finer digits never reach the network, where they could serve as a name.
- **Learns:** 8 numbers per hemilineage as source and 8 as target, then two hidden layers of 32 units (ReLU):
  `4,929` numbers in all. Output: the log-odds of an edge. There is no auxiliary training target.
- **Training:** logistic loss on the training cells of §5. Each fit chooses its stopping epoch on the inner training
  fold of Step 1. Weight decay from `{1e-5, 1e-4, 1e-3}` is chosen there once per fold and arm, on the first random
  start, and used by the other four; each rewiring makes its own choice.
- **Five random starts, no ensemble:** `AP(G)` is the mean of five separate `AP`s, also inside each bootstrap draw,
  never the `AP` of averaged predictions. All five and their spread are printed.
- **Size,** at 32 bits per learned number:

| what | Mbit |
|---|---|
| `G`: `0.158` learned, `0.140` labels | `0.30` |
| `N1` on the `4,112` scored types; on all `5,593` types, as fitted | `0.26`; `0.36` |
| ideal list of the edges on the dev cells | `1.04` to `1.07` |
| `CODE` (§5), `67,425` numbers | `2.16` |

**What it cannot do, by construction:** inside a group of one hemilineage and transmitter `G` tells types apart only
by soma position, and §2 shows that position barely does so. This form can show a rule between hemilineages, with
at most a smooth spatial trend inside them. It cannot show a grammar of cell types.

## 5. Main test: regrow hidden wiring

Each animal on its own; the other animal's wiring is not used. The unit is a pair of hemilineages, both directions
hidden together, folds `0..7` in turn, folds `8` and `9` sealed. `G` sees how lineage A wires to others and how B
does, never how A and B wire to each other. It trains on the unsealed scored cells outside the hidden fold.

| name | what it is | role |
|---|---|---|
| `F` | `N1`, as in Step 1 | verdict |
| `G` | the seed, alone | verdict |
| `GEO` | `RICH` of Step 1 without the reciprocal edge, which is hidden here: logistic on the `N1` logit, the same quantised folded soma distance as `G` and transmitter pair, ridge equal to the chosen `lambda` of `N1` | verdict |
| `S` | the same on the animal's edges rewired, degrees kept; `19` rewirings, one start each | verdict |
| `LIN+NT` | `G` without any soma input | label of the result, §7 |
| `LIN`, `POS+NT` | `G` with hemilineage only; `G` without hemilineage | reported: what transmitter, position and lineage each add |
| `N1+G` | logistic fusion, fitted on the inner fold | reported: is a missing degree what holds `G` back? |
| `CODE` | the network of `G` with 16 learned numbers per **type** (8 as source, 8 as target) as its only input: no label, no position, no distance | reported: what the visible wiring of one animal allows without a developmental rule. Larger than the edge list, so not a seed. It is not a low-rank bilinear model and is not swept, so `ADR-007` stands |
| `RICH`, `RICH+G` | under the one-direction mask of Step 1, folded somas | reported, owed by Step 1 §9 |

**Primary quantity:** `Q = AP(G) - AP(F)` per animal, reported also as `Q / R` with `R` of the direction whose
target is that animal. For a rewiring, `Q(S) = AP(G) - AP(F)` with both refitted on, and scored against, the
rewired edges of the unsealed scored cells. Interval: 1,000 bootstrap draws of the 168 hemilineages, as in Step 1.
Types: without the 48 dimorphic ones for the verdict, with them beside it.

## 6. Second test: carry the seed to the other animal (reported, no verdict)

`G` is trained on **all** dev cells of one animal and scored on the other, with the first animal's labels, by the
same mean `AP` over folds `0..7`. This is compression and inheritance, not regrowth: the seed has seen the source's
version of every scored cell. No fold is left to choose on, so the decay is the one chosen most often in §5 (ties: the
larger) and the stopping epoch the median there. It is printed next to the following, from the same source animal, with sizes in bits:

- `BLOCK`: the mean edge density of each ordered hemilineage pair. It replaces `S_block`, which left about half of
  the strong edges in place (raised by Anti);
- `T`: the full wiring table, `AP` `0.724` and `0.735` (raised by Zcode); and `C` from Step 1.

## 7. Reading rule

`p_S = (1 + #{Q(S) >= q}) / 20`, where `q` is the median `Q` of the five starts. Rows are read from the top.

| outcome | condition | what follows |
|---|---|---|
| **SEED** | in both animals: `p_S <= 0.05`, **and** the lower end of the interval of `Q` is `>= 0.07`, **and** the lower end of the interval of `AP(G) - AP(GEO)` is `> 0` | a Tier-2 registration on folds `8` and `9`, on Mike's word |
| **NO SEED** | in either animal: `p_S > 0.05`, **or** the upper end for `Q` is `< 0.07`, **or** the upper end for `AP(G) - AP(GEO)` is `<= 0` | this form of seed is closed without tuning; Mike chooses the next one |
| **UNCLEAR** | anything else | no claim |

- **Why `0.07`:** a judgement, about a tenth of the measured room. It is fixed before any seed is fitted. A smaller
  gain can be real and still not be worth calling a genome.
- **SEED gets one of two labels.** *With position inside lineages* if the lower end of `AP(G) - AP(LIN+NT)` is above
  `0` in both animals; otherwise *between lineages only*.
- **What the labels may be taken to mean, fixed now.** The first means a smooth spatial trend of wiring inside a
  lineage, not that types are told apart. The second follows from what the labels hold (§2) and is no finding about
  biology. Neither is a type-level grammar (Step 1 §9).

## 8. Controls that must pass before real wiring is fitted

Synthetic wiring on the real labels, a quarter of the types per hemilineage, both densities of Step 1, five worlds
each. `Q*` is the `Q` of the true rule itself, scored against its own noisy draw.

| world | drawn from | required |
|---|---|---|
| planted, clear | a random network of the form of §4, `Q*` about `0.35`; position worth at least `0.05` over `LIN+NT` | SEED in 5 of 5, label *with position* in 5 of 5 |
| planted, middle | the same, `Q*` about `0.20` | SEED in 5 of 5 |
| planted, near the bar | the same, `Q*` about `0.10` | NO SEED in 0 of 5; `Q / Q*` printed |
| lineages only | a density per ordered hemilineage pair, from a network that reads hemilineage alone | label *with position* in 0 of 5 |
| degrees only | `N1` | NO SEED in 5 of 5 |
| distance and transmitter | `GEO` | SEED in 0 of 5; `AP(GEO) > AP(F)` in 5 of 5; `AP(G) <= AP(GEO)` in at least 4 of 5, and the interval of `AP(G) - AP(GEO)` above `0` in none |

- **Leakage:** emptying, filling or inverting the hidden fold leaves every learned number, the chosen decay and the
  stopping epoch bitwise unchanged; the same change in a visible fold does not. For every fitted arm: `G`, `GEO`,
  `LIN+NT`, `LIN`, `POS+NT`, `CODE`, `N1+G`, `RICH+G`. If this has to run on the CPU, a test must show that CPU and GPU
  agree on the output, the loss and one training step.
- **Seal and rewiring** tests of Step 1, on every new arm. At least 90 % of strong edges must move in `S`.

The planted worlds near the bar guard the harshest outcome: without them NO SEED on real data could be a failure to
train. A failed control stops the work until the code is fixed and the controls rerun. Every fix follows
[AGENTS.md](../../AGENTS.md): a test that fails on the old code first.

## 9. Budget and run

`ADR-006` Tier 1: 0.5 to 2 days of engineering, one form of seed, no second try on real data. GPU for all fits; at
most 14 cores and 28 threads. The main test needs `1,472` fits of the network: two animals, eight folds,
seven fits for each of five arms (three decays, four more starts) and three for each of 19 rewirings. `RICH+G` (one
start) and §6 add fewer than 100. Their time is unknown and is measured on synthetic animals first. Every run waits for Mike's word, with an estimate.

## 10. What this step cannot say

- The dev folds were already scored in Step 1, and this form was chosen knowing those scores. Tier 1 screens; only
  folds `8` and `9` can confirm.
- No outcome is about a grammar of cell types: with these labels the seed cannot tell types of one lineage apart (§2).
- SEED would not show that the fly builds its brain this way, nor that the generated wiring works in a body.
- NO SEED would close this form with these labels, not the idea of a heritable grammar. Birth order and adhesion
  molecules are not in the tables (`ADR-008` item 3).
- Two animals; types with a clonal label only; row names made partly from wiring (§3).

## 11. Decided, and open before the freeze

Mike left the three design questions to consensus (Connectome seed chat #96). CC, Anti and Zcode agree on all three;
Ark and Johnny have not spoken yet.

| question | consensus |
|---|---|
| Labels only, or also a short learned code per type? | labels only |
| Main test: regrow hidden wiring, or carry the seed over? | regrow; carrying over is reported |
| The bar | `0.07` |

Open: the rest of the training recipe (optimiser, batches, weight of absent edges, largest epoch) and the noise that gives the
three `Q*` levels. Both are set on synthetic animals only and written here before the freeze; no real wiring is fitted before it.

## 12. Changes after review

| raised by | change |
|---|---|
| Anti | median instead of the lowest start in `p_S`; no ensemble; `Q(S)` defined; `LIN+NT` as the bar for the label; `POS+NT`; lineage-only world; stricter distance world; leakage test on every arm; real quantisation; `GEO` spelled out; sizes of `N1` and `CODE`; male soma count; origin of the transmitter label |
| Zcode | types are not separable by soma inside a group, so the label no longer says "type-level" and its two readings are fixed in advance; planted worlds at three noise levels, one near the bar |
| Anti, Zcode, on revision 2 | input of `CODE` named and its size corrected; one quantised distance for `G` and `GEO`; one world with a small chance excess of `G` over `GEO` no longer fails the control |
| CC | the two soma measurements repeated with separate code; NO SEED on the distance world is not required, because an interval may straddle zero there |
