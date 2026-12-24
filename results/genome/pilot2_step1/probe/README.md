# Measuring run, 2026-12-24

Two quarter-size synthetic pairs and three reference pairs, code `a3d51e6`, seed 1000. It measured time
and checked that the pipeline answers; it does not count towards the controls of plan section 7.

| job | workers | seconds |
|---|---|---|
| `reference`, 3 pairs | 3 | 320 |
| `synth-pair`, planted, all arms | 24 | 391 |
| `synth-pair`, absent, all arms | 24 | 332 |

The reference ran beside the planted pair, and priority was lowered part-way through. Peak memory was not
recorded.

# GPU measuring run, 2026-12-24

The same two pairs (seed 1000) and one planted pair of full size, code `70a7111`, one GPU process.

| job | seconds | outcome |
|---|---|---|
| planted, quarter size, all arms | 245 | ROOM |
| absent, quarter size, all arms | 242 | NO ROOM |
| planted, full size | stopped at the agreed 30-minute limit | first direction complete, no verdict |

- `AP(F)`, `R` and the chosen `lambda` equal the CPU records exactly; intervals differ by less than `1e-15`.
- 50 mixing rounds against 20 changed little: at least `0.931` of strong edges moved, before `0.928`.
- Full size, first direction: `S` moved at least `0.941`, `S_block` at least `0.694` (`0.13` to `0.15` at
  quarter size).
- GPU memory: peak `0.68` GB at quarter size; `5.2` GB seen once at full size, peak not recorded.

# Why the GPU was slow, 2026-12-24

A profile of one quarter-size pair: 86 % of the device time went to double-precision BLAS products of a
table with about 0.75 million rows and 3 columns. Elementwise products and sums do the same in a
fraction of the time. The rewiring now also avoids sorting and shape changes in every round.

| what | before | after |
|---|---|---|
| one rewiring with its 8 fusion fits, quarter size | 0.61 s | 0.13 s |
| one quarter-size pair, all arms | 245 s alone | 123 s with another pair beside it |

Both pairs were rerun on the new code: every number equals the earlier GPU record to `5e-16`.
