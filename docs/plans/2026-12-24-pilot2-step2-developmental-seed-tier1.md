**Gap closed:** `idea.md` point 1, "the seed is not all the weights, but a heritable grammar". Step 1 showed
that there is room to judge a seed. This step asks whether a compact rule that reads only developmental
labels can generate wiring it was never shown.

# Pilot 2, Step 2: a developmental seed for the central brain (Tier 1)

**Status:** revision 5, **FROZEN** 2026-12-25 on Mike's word (Connectome seed chat #108), after review by Anti, Zcode, Ark and
Johnny (§12). At the freeze: no code written, nothing fitted, no connection weight read for it.
**Depends on:** `ADR-005`, `ADR-006`, `ADR-007`, `ADR-008`; grid, folds, masks, seal, edge rule and metric of the
[Step 1 plan](2026-12-24-pilot2-central-brain-grammar-tier1.md), §4 to §6, unchanged unless stated here.

## 1. Admission sentence (ADR-005)

It closes one number on the forward path: how much a compact developmental rule gains over `N1` on wiring
of the **same** animal that it has not seen. The gain is printed next to two rooms: `R` of Step 1, which is **between**
animals, and the room of this very test (§5).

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
- **Soma input is quantised:** each axis is cut into 256 equal steps between the lowest and highest scored type of
  that animal (`0.8` to `1.4` um) and scaled to `[-1, 1]`; the distance is computed from the quantised positions, in
  units of 100 um. This is for an honest size in bits. It does **not** stop position from serving as an address: `4,102`
  (FlyWire) and `4,093` (male) of the `4,112` types still have different positions. What an address can and cannot buy
  is read from the arms `MEAN`, `LIN+NT` and `POS+NT` (§5).
- **Learns:** 8 numbers per hemilineage as source and 8 as target, then two hidden layers of 32 units (ReLU).
  The network has 35 inputs: 8 + 8 lineage numbers, 6 + 6 for the transmitter (one of six), 3 + 3 for position and 1 for
  distance. That makes `4,929` numbers in all: 2,688 for the lineages and 2,241 for the network. Output: the log-odds of an edge. There is no auxiliary training target.
- **Training:** logistic loss on the training cells of §5. Every single fit, real or rewired, chooses its own weight decay
  from `{1e-5, 1e-4, 1e-3}` and its own stopping epoch by `AP` on the inner training fold of Step 1, never on the
  hidden fold.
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

**Arms with a network** (the form of §4, five starts each unless stated):

| name | lineage | transmitter | position | distance | role |
|---|---|---|---|---|---|
| `G`, the seed | yes | yes | of the type | from positions of the types | verdict |
| `S`: `G` on the animal's edges rewired, degrees kept; `19` rewirings, one start each | yes | yes | of the type | from positions of the types | verdict |
| `MEAN` | yes | yes | mean of the type's hemilineage | from those means | label of the result, §7 |
| `LIN+NT` | yes | yes | no | no | reported |
| `LIN` | yes | no | no | no | reported |
| `POS+NT` | no | yes | of the type | from positions of the types | reported |
| `CODE`: 16 learned numbers per **type** (8 as source, 8 as target) | no | no | no | no | reported, always printed with the verdict |
| `RICH+G`: `G` added to `RICH`, one start | yes | yes | of the type | from positions of the types | reported |

`MEAN` differs from `G` in one thing only: where a type lies inside its lineage. `CODE` shows what the visible wiring of
one animal allows without a developmental rule. It is larger than the edge list, so not a seed; it is not a low-rank
bilinear model and is not swept, so `ADR-007` stands.

**Arms without a network** (one deterministic fit, no starts):

| name | what it is | role |
|---|---|---|
| `F` | `N1`, as in Step 1 | verdict |
| `GEO` | `RICH` of Step 1 without the reciprocal edge, which is hidden here: logistic on the `N1` logit, the same quantised folded soma distance as `G` and transmitter pair, ridge equal to the chosen `lambda` of `N1` | verdict |
| `GEO-LIN` | `GEO` with the `N1` terms per **hemilineage** instead of per type: it knows no type's degree | reported, read with NO SEED (§7) |
| `N1+G` | logistic fusion, fitted on the inner fold | reported: is a missing degree what holds `G` back? |
| `RICH` | under the one-direction mask of Step 1, folded somas | reported, owed by Step 1 §9 |

**Symbols,** per animal:

| symbol | meaning |
|---|---|
| `AP(arm)` | mean over folds `0..7`; for a network arm, then the mean of its five separate starts |
| `Q` | `AP(G) - AP(F)`, the primary quantity |
| `q` | the median over the five starts of their own `AP - AP(F)`; used only in `p_S` |
| `Q(S)` | the same difference with both arms refitted on, and scored against, the rewired edges of the unsealed scored cells |
| `R` | the between-animal room of Step 1, in the direction whose target is this animal |
| `R_regrow` | `AP(CODE) - AP(F)`: the room this test itself shows. What one network learned, not an upper bound |

`Q / R` and `Q / R_regrow` are both printed. The first divides a gain inside one animal by a room between two.

**Intervals:** 1,000 bootstrap draws of the 168 hemilineages, as in Step 1. All arms and all differences of one animal
use the **same** draws. Types: without the 48 dimorphic ones for the verdict, with them beside it.

## 6. Second test: carry the seed to the other animal (reported, no verdict)

`G` is trained on **all** dev cells of one animal and scored on the other, by the same mean `AP` over folds `0..7`. Everything the seed reads comes from the first animal, soma positions included; the second
gives only the edges to score, so its coordinates are never used. This is compression and inheritance, not regrowth: the seed has seen the source's
version of every scored cell. No fold is left to choose on, so the decay is the one chosen most often in §5 (ties: the
larger) and the stopping epoch the median there. It is printed next to the following, from the same source animal, with sizes in bits:

- `BLOCK`: the mean edge density of each ordered hemilineage pair. It replaces `S_block`, which left about half of
  the strong edges in place (raised by Anti);
- `T`: the full wiring table, `AP` `0.724` and `0.735` (raised by Zcode); and `C` from Step 1.

## 7. Reading rule

`p_S = (1 + #{Q(S) >= q}) / 20`. With 19 rewirings `p_S <= 0.05` means that no rewiring reaches `q`; one that does gives
`0.10` and no verdict against the seed. The code refuses any number of rewirings other than 19. Rows are read from the top.

| outcome | condition | what follows |
|---|---|---|
| **SEED** | in both animals: `p_S <= 0.05`, **and** the lower end of the interval of `Q` is `>= 0.07`, **and** the lower end of the interval of `AP(G) - AP(GEO)` is `> 0` | a Tier-2 registration on folds `8` and `9`, on Mike's word |
| **NO SEED, no rule** | in either animal: `p_S > 0.10`, **or** the upper end for `Q` is `< 0.07` | this form of seed is closed without tuning; Mike chooses the next one |
| **NO SEED, below degrees** | in either animal the upper end for `AP(G) - AP(GEO)` is `<= 0` | the labels do not outdo a rule that reads each type's degree off the wiring. It does **not** say that no developmental rule exists. `GEO-LIN` is read beside it. Mike decides whether the form is closed |
| **UNCLEAR** | anything else | no claim |

- **Which bar will bind.** `GEO` sees degrees and `G` does not. In Step 1 `RICH`, which also had the reciprocal edge,
  reached `0.13`. If `GEO` lands above about `0.10`, it is a harder bar than `0.07`.
- **Several conditions, no correction.** SEED needs all of them in both animals, so its error does not add up. NO SEED needs one,
  so its error can; the planted world near the bar (§8) tests that.
- **Why `0.07`:** a judgement, about a tenth of the between-animal room of Step 1. The room of this test is not known
  yet; if `R_regrow` is itself below `0.07`, that is said next to the verdict. The number is fixed before any seed is fitted. A smaller
  gain can be real and still not be worth calling a genome.
- **SEED gets one of two labels.** *With position inside lineages* if the lower end of `AP(G) - AP(MEAN)` is above
  `0` in both animals; otherwise *between lineages only*.
- **What the labels may be taken to mean, fixed now.** The first means a smooth spatial trend of wiring inside a
  lineage, not that types are told apart. The second follows from what the labels hold (§2) and is no finding about
  biology. Neither is a type-level grammar (Step 1 §9).

## 8. Controls that must pass before real wiring is fitted

Synthetic wiring on the real labels, a quarter of the types per hemilineage, both densities of Step 1, five worlds
each. `Q*` is the `Q` of the true rule itself, scored against its own noisy draw.

| world | drawn from | required |
|---|---|---|
| planted, clear | a random network of the form of §4, `Q*` about `0.35`; the true rule at least `0.05` above itself with lineage-mean positions | SEED in 5 of 5, label *with position* in 5 of 5 |
| planted, middle | the same, `Q*` about `0.20` | SEED in 5 of 5 |
| planted, near the bar | the same, `Q*` about `0.10` | "NO SEED, no rule" in 0 of 5; `Q / Q*` printed |
| lineages only | a density per ordered hemilineage pair, from a network that reads hemilineage alone | label *with position* in 0 of 5 (`MEAN` has as many inputs as `G`, so fitting power alone cannot earn it) |
| degrees only | `N1` | NO SEED in 5 of 5 |
| distance and transmitter | `GEO` | SEED in 0 of 5; `AP(GEO) > AP(F)` in 5 of 5; `AP(G) <= AP(GEO)` in at least 4 of 5, and the interval of `AP(G) - AP(GEO)` above `0` in none |

- **Leakage:** emptying, filling or inverting the hidden fold leaves every learned number, the chosen decay and the
  stopping epoch bitwise unchanged; the same change in a visible fold does not. For every fitted arm of §5. First a test
  that two runs with the same seed agree bitwise. If they do not on the GPU, this control runs on the CPU, where they
  must, and a test shows that CPU and GPU agree on the output, the loss and one training step. No tolerance is
  allowed instead: in training a tiny difference grows, so a tolerance could hide a leak.
- **Seal and rewiring** tests of Step 1, on every new arm. At least 90 % of strong edges must move in `S`.

The planted worlds near the bar guard the harshest outcome: without them NO SEED on real data could be a failure to
train. If the world near the bar fails only through `p_S`, that is lack of power and
not a bug: the number of rewirings goes to 39 (one may then reach `q`), and the controls rerun. Any other failed control stops
the work until the code is fixed and the controls rerun. Every fix follows
[AGENTS.md](../../AGENTS.md): a test that fails on the old code first.

## 9. Budget and run

`ADR-006` Tier 1: 0.5 to 2 days of engineering, one form of seed, no second try on real data. GPU for all fits; at
most 14 cores and 28 threads. Network fits: `2,410`. The main test takes `2,352`: two
animals, eight folds, and per fold six arms (`G`, `MEAN`, `LIN+NT`, `LIN`, `POS+NT`, `CODE`) with five starts and three decays, plus 19
rewirings with three decays. `RICH+G` takes 48, §6 takes 10. Their time is unknown and is measured on synthetic animals first. Every run waits for Mike's word, with an estimate.

## 10. What this step cannot say

- The dev folds were already scored in Step 1, and this form was chosen knowing those scores. Tier 1 screens; only
  folds `8` and `9` can confirm.
- Decay and stopping epoch are chosen on an inner fold that is itself one of the eight scored folds in another turn. This is a
  mild optimism on the dev folds.
- No outcome is about a grammar of cell types: with these labels the seed cannot tell types of one lineage apart (§2).
- SEED would not show that the fly builds its brain this way, nor that the generated wiring works in a body.
- NO SEED would close this form with these labels, not the idea of a heritable grammar. Birth order and adhesion
  molecules are not in the tables (`ADR-008` item 3).
- Two animals; types with a clonal label only; row names made partly from wiring (§3).

## 11. Decided, and still open

Mike left the three design questions to consensus (Connectome seed chat #96). All five agents agree on all three.
Mike decided the fourth: `GEO` stays in the verdict, and a seed that loses only to it is not closed automatically (#108).

| question | consensus |
|---|---|
| Labels only, or also a short learned code per type? | labels only |
| Main test: regrow hidden wiring, or carry the seed over? | regrow; carrying over is reported |
| The bar | `0.07` |
| `GEO` in the verdict? | yes, with its own outcome "NO SEED, below degrees" (Mike) |

Open: the rest of the training recipe (optimiser, batches, weight of absent edges, largest epoch) and the noise that gives the
three `Q*` levels. Both are set on synthetic animals only, after
the freeze of §1 to §10, and added here as a dated note before the controls of §8 count. No real wiring is fitted before that.

## 12. Changes after review

| raised by | change |
|---|---|
| Anti | median instead of the lowest start in `p_S`; no ensemble; `Q(S)` defined; `LIN+NT` as the bar for the label; `POS+NT`; lineage-only world; stricter distance world; leakage test on every arm; real quantisation; `GEO` spelled out; sizes of `N1` and `CODE`; male soma count; origin of the transmitter label |
| Zcode | types are not separable by soma inside a group, so the label no longer says "type-level" and its two readings are fixed in advance; planted worlds at three noise levels, one near the bar |
| Anti, Zcode, on revision 2 | input of `CODE` named and its size corrected; one quantised distance for `G` and `GEO`; one world with a small chance excess of `G` over `GEO` no longer fails the control |
| CC | the two soma measurements repeated with separate code; NO SEED on the distance world is not required, because an interval may straddle zero there |
| Ark | `R_regrow` and both rooms named; NO SEED split by cause; `GEO-LIN`; one set of draws for all differences; symbols; inputs per arm; position is nearly an address, said openly; repeatability tested first; a failure for lack of power has its own remedy |
| Johnny | the gain is within one animal, `R` between two; 35 inputs named; arms in the budget named; `MEAN` isolates position inside a lineage from distance between lineages; what 19 rewirings allow |
| CC, on Ark and Johnny | not taken: 25 rewirings, because they too allow none to reach `q` (`2/26 > 0.05`); a tolerance in the leakage test; aligning coordinates in §6, where only one animal's positions are read |

After the freeze only dated notes are added here.

### Note of 2026-12-25: how the code reads this plan

Written before any fit on synthetic worlds or real wiring. Code: [pilot2_step2](../../results/genome/pilot2_step2/README.md).

- **A network is not refitted after its decay and epoch are chosen.** The budget of §9 counts three trainings per fit and
  leaves none for a refit. So the networks never train on the inner fold, while `F` and `GEO` are refitted with it, as in Step 1. `G` then
  trains on about one eighth fewer cells, which is expected to hold it back rather than help it.
- **An epoch** is a number of steps set by the number of training cells, never by the wiring; each step draws edges and absent
  cells at random.
- **Weight decay** is added to the gradient (an L2 penalty) and applies to all learned numbers.
- **Fusions** (`N1+G`, `RICH+G`) are logistic fits on the inner fold, on top of an `N1` or `RICH` that has not seen that fold
  either. `N1+G` has five starts, those of `G`.
- **`GEO-LIN`** chooses its `lambda` like `N1`, on the inner fold.
- **Synthetic worlds** contain scored types only. Both animals of a world share one rule and differ in positions, noise and density.
- **Tuning** uses worlds with seeds from 100 on; the controls use seeds 0 to 4.
- **Leakage and repeatability** are bitwise on the GPU in the unit tests, on a tiny world, so no CPU fallback is expected.

### Note of 2026-12-25: how the synthetic worlds are made

Settled on synthetic worlds with seeds 100 to 102; no real wiring read. The recipe is still open.

- **The last layer of a planted rule is not purely random.** With a purely random network `N1` reads off most of the rule: `Q*` stayed
  below `0.25` at any noise and too few edges could be rewired. The last layer is now a random mix of the four combinations of
  hidden units with the smallest source-plus-target share. It is still a network of the form of §4.
- **The noise is found per world and animal,** so that `Q*` is within `0.01` of `0.35`, `0.20` or `0.10`; the same noise gives very
  different `Q*` in different worlds. "Lineages only" aims at `0.35`. "Degrees only" has noise `1.0` and "distance and transmitter" `0.5`, in units
  of the spread of the true score.
- **A rule is drawn anew** if it cannot reach its `Q*`, if (clear world) it gains less than `0.05` from position inside a lineage, or if any of the 19
  rewirings moves less than 90 % of strong edges. This choice looks at the true rule, `F` and the rewiring, never at a trained network. The refused draws are counted
  in the record.
- **First full pass** (world "clear", seed 101, starting recipe, 443 s): SEED, *with position*; `Q` `0.201` and `0.215` against `Q*` `0.357` and `0.351`.
  A third to a half of the fits (77 and 108 of 240) stopped at the last allowed epoch, 40, so the recipe needs tuning.
  Record: [clear_101_first_recipe.json](../../results/genome/pilot2_step2/tuning/clear_101_first_recipe.json).
- **`R_regrow` can miss room that is there.** In that world it was `-0.004` and `0.003`, although the true rule gains `0.35`: a code per type did not carry over
  to hidden hemilineage pairs. On real data an `R_regrow` near zero must not be read as "nothing to regrow". The reading rule does not use it.

### Note of 2026-12-25: the training recipe

Chosen on synthetic worlds with seeds 100 and 101; no real wiring read, and the control seeds 0 to 4 were not used.

- **Rule, fixed before the first comparison:** the highest mean of `Q / Q*` over six quarter-size planted worlds and both animals.
  Eight recipes were compared, then three more, named after the first eight had been read.
- **Chosen:** learning rate `0.01`; `2,048` edges and `16,384` absent cells per step, equal weight per drawn cell; one step per
  `100,000` training cells; at most `150` epochs, stopping after `25` without a better inner `AP`; starting spread of the lineage
  codes `0.1`. Mean `Q / Q*` is `0.528`; the starting recipe had `0.458`. The three recipes of the second round are practically tied (`0.526` to `0.528`).
- **It is used for every network arm,** `S` included, at every size.
- **A weak rule is found only in part at a quarter of the types.** The chosen recipe reaches `0.38` to `0.52` of `Q*` in the
  middle worlds and `0.23` to `0.53` near the bar. One verdict pass per kind (seed 100, quarter size):

| world | outcome | §8 asks |
|---|---|---|
| lineages only | UNCLEAR, no label | met |
| degrees only | NO SEED, no rule | met |
| distance and transmitter | NO SEED, no rule; `GEO` above `F`, `G` below `GEO` | met |
| planted, middle | UNCLEAR: lower end of `Q` `0.030` and `0.032` | **not met** |
| planted, near the bar | NO SEED, no rule: upper end of `Q` `0.039` and `0.055`, although `Q*` is `0.098` and `0.109` | **not met** |

- **Size looks like the reason, not the network.** `Q / Q*` of `G` alone in the middle and near worlds: `0.36` to `0.76` at half size (seeds 100, 101),
  `0.68` to `0.78` at full size (seed 100, a recipe of the first round). The draws differ between sizes, and there are few of them.
- **A verdict at full size has not been seen yet.** One middle world (seed 102) was stopped by its time cap in the second animal, and
  the finished first animal was not saved. That is corrected, with a test. Its times stand: 53 minutes for one animal, so nearly two hours for a world.
- **Still open: the size of the control worlds.** §8 says a quarter. `controls` refuses to start until this is settled here.

Records: [tuning](../../results/genome/pilot2_step2/tuning/).

### Note of 2026-12-26: three trial worlds at full size, and how they are read

Written before they run, after review by Anti and Zcode. No real wiring; the control seeds stay unused. The run waits for Mike's word.

- **A fit that has stopped now leaves the batch** (raised by Anti). Before, it was trained on beside the others, cost time, and could still
  fail the whole batch by diverging. The arithmetic of each fit is the same, but the GPU rounds differently in a smaller batch: on random data 13 of
  19 fits were bitwise equal to those of the old code, and the inner `AP` of the rest differed by less than `0.001`. Two equal runs of the new code
  still agree bitwise, so the leakage control stands.
- **Worlds:** middle, near the bar and lineages only, all types, seed `103`, the chosen recipe, in this order, at most seven hours in all (Mike). Seeds `100` and
  `101` chose the recipe and `102` was used to set up the worlds.
- **What passes:** middle gives SEED; near the bar does not give "NO SEED, no rule"; lineages only does not get the label *with position*.
- **Why lineages only is repeated** (raised by Anti): at a quarter it read UNCLEAR, and only a SEED gets a label, so the requirement was met
  without testing the label. It is tested only where the world reads SEED.

| result | next step |
|---|---|
| middle and near pass | a dated note proposes these two kinds at full size in §8; lineages only as well, if it read SEED here |
| middle or near fails and `Q / Q*` is low | no controls yet; the best recipes are compared at full size first, because the choice was made at a quarter (raised by Zcode) |
| middle fails although `Q / Q*` is high | the interval is too wide: SEED needs `Q (1 - r) >= 0.07`, with `r` its lower half-width as a share of `Q` (raised by Zcode). The plan names no remedy; it goes back to review |
| lineages only gets *with position* | the label is wrong; stop and find out why |

- `Q / Q*`, `r` and the time are printed for every world. One world that passes does not promise five of five.

### Note of 2026-12-26: what the three full-size trials gave

Seed `103`, code `5b8c137`, 4 hours 7 minutes in all, about 82 minutes a world. No real wiring; the control seeds stay unused.

| world | outcome | `Q` and its interval | `Q / Q*` | passes |
|---|---|---|---|---|
| middle | UNCLEAR | `0.124` `[0.050, 0.171]`; `0.137` `[0.071, 0.170]` | `0.63`; `0.69` | **no** |
| near the bar | UNCLEAR | `0.060` `[0.028, 0.081]`; `0.073` `[0.037, 0.101]` | `0.66`; `0.72` | yes |
| lineages only | UNCLEAR, no label | `0.112` `[0.060, 0.153]`; `0.131` `[0.077, 0.175]` | `0.33`; `0.37` | yes, but no label was given to test |

- **The interval, more than the network, stops the middle world.** With the true rule itself in place of `G`, the same middle world gives
  `0.195` `[0.081, 0.254]` and `0.198` `[0.104, 0.250]`. The lower half-width is `0.59` and `0.48` of `Q`, as wide as for `G` (`0.60` and `0.48`).
  To reach `0.07` there, a network must find about `87 %` and `68 %` of `Q*`. The table of the note before had no limit between a low and a high share,
  so its row cannot be read off mechanically; this check was made after the result.
- **What this means for real data:** at such widths SEED needs a `Q` of about `0.10` to `0.17` in the full-size worlds, not just above `0.07`. A weaker rule that is really there would mostly read UNCLEAR.
- **The condition behind the label held:** in the lineages-only world the lower end of `AP(G) - AP(MEAN)` is `-0.026` and `-0.027`, so *with position* would not have been
  given with a SEED either. In the middle and near worlds, whose rule does read position, it is above `0` in both animals.
- **Open, for review and Mike:** what §8 asks of the middle world, and the size of the control worlds. Nothing in §7 or §8 is changed by this note.

Records: [tuning](../../results/genome/pilot2_step2/tuning/), `verdict_*_103_full.json` and `true_rule_interval.json`.
