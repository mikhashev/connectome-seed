**Gap closed:** `idea.md` point 1, "the seed is not all the weights, but a heritable grammar". Step 1 showed
that there is room to judge a seed. This step asks whether a compact rule that reads only developmental
labels can generate wiring it was never shown.

# Pilot 2, Step 2: a developmental seed for the central brain (Tier 1)

**Status:** DRAFT, revision 1, for group review. Not frozen. No code written, nothing fitted, no connection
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
  hemilineage and neurotransmitter; `4,039` (FlyWire) and `3,985` (male) have cell bodies on both sides.
- Nobody has fitted anything like §4 to these data. The author's guess, not used by any rule: the seed beats
  `N1` and recovers well under half of `R`.

## 3. What the labels are made of

- **Hemilineage** in FlyWire was assigned from cell body fibre tracts and morphology, by comparison with
  light-level clones (Schlegel et al. 2024, [doi:10.1038/s41586-024-07686-5](https://doi.org/10.1038/s41586-024-07686-5),
  read through PubMed Central). It is not made from synaptic wiring. The male labels were transferred by matched
  cell type (Berg et al., Methods), so they are not independent; this plan uses the FlyWire label in both animals.
- **Cell types** are: the 3,200 new central-brain types came from clustering by morphology **and** connectivity
  within each hemilineage (same source). Which neurons form a row is therefore partly read off wiring, as in Step 1.
- **Soma position needs a repair.** Step 1 averaged a type over both hemispheres, which puts most types near the
  midline and loses the left-right coordinate. That may have weakened `RICH`, a reported arm; the Step 1 verdict does
  not read it. Here the left-right coordinate is the distance from the midline, taken as the mean of the median left and
  median right soma of that animal, before averaging. The change comes with a test that fails on the Step 1 code.

## 4. The seed `G`

One small network, the same for every pair of types: a "g-network" (Shuvaev et al. 2024,
[literature.md](../../literature.md) §A.1) keyed on developmental labels and not on cell identity.

- **Reads, for source and target type:** hemilineage, neurotransmitter, folded soma position (three coordinates,
  8 bits each), and the distance between the two somas. **Never reads** the type's name, degree or any wiring.
- **Learns:** 8 numbers per hemilineage as source and 8 as target, then two hidden layers of 32 units: `4,929`
  numbers in all. Output: the log-odds of an edge.
- **Training:** logistic loss on the training cells of §5; weight decay from `{1e-5, 1e-4, 1e-3}` and the stopping
  epoch are chosen on the inner training fold of Step 1. Five random starts; the score is their mean, never the
  best. The rest of the recipe is set on synthetic animals and written here before the freeze.
- **Size,** at 32 bits per learned number: `0.158` Mbit, plus `0.140` Mbit for the labels, `0.30` Mbit in all.
  `N1` takes `0.36` Mbit. An ideal list of the edges on the dev cells takes `1.04` to `1.07` Mbit.

**What it cannot do, by construction:** two types with the same hemilineage and transmitter differ for it only
by soma position. If partner choice inside a hemilineage follows something else, such as birth order or adhesion
molecules, `G` will miss it.

## 5. Main test: regrow hidden wiring

Each animal on its own; the other animal's wiring is not used. The unit is a pair of hemilineages, both directions
hidden together, folds `0..7` in turn, folds `8` and `9` sealed. `G` sees how lineage A wires to others and how B
does, never how A and B wire to each other. It trains on the unsealed scored cells outside the hidden fold.

| name | what it is | role |
|---|---|---|
| `F` | `N1`, as in Step 1 | verdict |
| `G` | the seed, alone | verdict |
| `GEO` | `N1` + soma distance + transmitter pair, folded somas: `RICH` without the reciprocal edge, which is hidden here | verdict |
| `S` | `G` trained and scored on the same animal with edges rewired, degrees kept; `19` rewirings, one start each | verdict |
| `LIN` | `G` with hemilineage as its only input | label of the result, §7 |
| `N1+G` | logistic fusion, fitted on the inner fold | reported: is a missing degree what holds `G` back? |
| `CODE` | `G` with 8 learned numbers per **type** instead of the labels | reported: what this animal's visible wiring allows without a developmental rule. Not a seed; it does not reopen `ADR-007` |
| `RICH`, `RICH+G` | under the one-direction mask of Step 1 | reported, owed by Step 1 §9 |

**Primary quantity:** `Q = AP(G) - AP(F)` per animal, reported also as `Q / R` with `R` of the direction whose
target is that animal. Interval: 1,000 bootstrap draws of the 168 hemilineages, as in Step 1. Types: without the
48 dimorphic ones for the verdict, with them beside it.

## 6. Second test: carry the seed to the other animal (reported, no verdict)

`G` is trained on **all** dev cells of one animal and scored on the other, with the first animal's labels. This is
compression and inheritance, not regrowth: the seed has seen the source's version of every scored cell. It is
printed next to the following, all from the same source animal, with the size of each in bits:

- `BLOCK`: the mean edge density of each ordered hemilineage pair. It replaces `S_block`, which left about half of
  the strong edges in place (raised by Anti);
- `T`: the full wiring table, `AP` `0.724` and `0.735` (raised by Zcode); and `C` from Step 1.

## 7. Reading rule

`p_S = (1 + #{Q(S) >= q}) / 20`, where `q` is the lowest `Q` of the five starts. Rows are read from the top.

| outcome | condition | what follows |
|---|---|---|
| **SEED** | in both animals: `p_S <= 0.05`, **and** the lower end of the interval of `Q` is `>= 0.07`, **and** the lower end of the interval of `AP(G) - AP(GEO)` is `> 0` | a Tier-2 registration on folds `8` and `9`, on Mike's word |
| **NO SEED** | in either animal: `p_S > 0.05`, **or** the upper end for `Q` is `< 0.07`, **or** the upper end for `AP(G) - AP(GEO)` is `<= 0` | this form of seed is closed without tuning; Mike chooses the next one |
| **UNCLEAR** | anything else | no claim |

- **Why `0.07`:** a judgement, about a tenth of the measured room. It is fixed before any seed is fitted. A smaller
  gain can be real and still not be worth calling a genome.
- **SEED gets one of two labels.** *Type-level* if the lower end of `AP(G) - AP(LIN)` is above `0` in both animals;
  otherwise *lineage-level only*. The second is not a grammar of cell types (Step 1 §9).

## 8. Controls that must pass before real wiring is fitted

Synthetic wiring on the real labels, a quarter of the types per hemilineage, both densities of Step 1.

1. **Planted seed:** wiring drawn from a random network of the form of §4, with noise. SEED in 5 of 5 worlds.
2. **Degrees only:** wiring drawn from `N1`. NO SEED in 5 of 5.
3. **Distance and transmitter only:** wiring drawn from `GEO`. SEED in 0 of 5.
4. **Leakage:** emptying, filling or inverting the hidden fold leaves every learned number, the chosen decay and the
   stopping epoch bitwise unchanged; the same change in a visible fold does not.
5. **Seal and rewiring** tests of Step 1, on every new arm. At least 90 % of strong edges must move in `S`.

A failed control stops the work until the code is fixed and the controls rerun. Every fix follows
[AGENTS.md](../../AGENTS.md): a test that fails on the old code first.

## 9. Budget and run

`ADR-006` Tier 1: 0.5 to 2 days of engineering, one form of seed, no second try on real data. GPU for all fits; at
most 14 cores and 28 threads. The main test needs 544 fits of the network (two animals, eight folds; five
starts each of `G`, `LIN` and `CODE`, and 19 rewirings), before the choice of weight decay. Their time is unknown and is
measured on synthetic animals first. Every run waits for Mike's word, with an estimate.

## 10. What this step cannot say

- The dev folds were already scored in Step 1, and this form was chosen knowing those scores. Tier 1 screens; only
  folds `8` and `9` can confirm.
- SEED would not show that the fly builds its brain this way, nor that the generated wiring works in a body.
- NO SEED would close this form with these labels, not the idea of a heritable grammar. Birth order and adhesion
  molecules are not in the tables (`ADR-008` item 3).
- Two animals; types with a clonal label only; row names made partly from wiring (§3).

## 11. Open before the freeze

| question | for | author's proposal |
|---|---|---|
| Labels only, or also a short learned code per type? | Mike | labels only: a code per type is read off the wiring it has to explain |
| Is regrowing the main test and carrying over the second one? | Mike | yes: a rule should generate what it was not shown |
| Is a tenth of the room (`0.07`) the right bar? | Mike | yes |
| Does `CODE`, as a reported reference, stay inside `ADR-007` items 1 and 2? | reviewers | yes: it decides nothing and is not swept |
| Can bitwise repeatable training be had on the GPU for control 4? | code | try first; otherwise that control runs on the CPU |
| Noise level of the planted worlds and the training recipe | code, synthetic only | written into §4 and §8 before the freeze |
