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
