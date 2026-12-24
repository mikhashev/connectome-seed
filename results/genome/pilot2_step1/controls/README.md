# Controls of plan section 7, 2026-12-24: passed

Synthetic pairs only; no real connection weight was read. Code `a6e1f61`, seed 0, one computer. Started
on Mike's word (Connectome seed chat #75). Each step started only after the one before it had exited 0.

| step | command | seconds |
|---|---|---|
| reference for `R*`, 200 pairs, CPU | `run.py reference --workers 28 --seed 0` | 3657 |
| 20 planted and 20 absent pairs, GPU | `run.py controls --device cuda --seed 0` | 1031 |
| one planted pair of full size, GPU | `run.py synth-pair --full-size --device cuda --seed 0` | 797 |

`R*` is `0.3351` (FlyWire to male) and `0.3493` (male to FlyWire); at least `0.15` was required.

| control | result | required |
|---|---|---|
| planted: interval contains `R*` | 20 of 20 in both directions | at least 17 |
| planted: ROOM | 20 of 20 | at least 19 |
| absent: NO ROOM with upper end below `0.05` | 20 of 20 | at least 19 |
| absent: `p_S <= 0.05` | 2 of 20 and 0 of 20 | at most 3 |
| leakage and seal tests | passed | pass |
| strong edges moved by `S`, lowest over all 40 pairs | `0.922` | at least `0.90` |

- Absent pairs: `R` lies between `-0.0005` and `0.0002`; the highest upper end is `0.0005`.
- Weak edges have no gate (post-freeze note in the plan). At least `0.912` of them moved in the rewiring
  test; the lowest share over all 40 pairs is `0.8995` (planted, seed 15, male to FlyWire).

Full-size pair: ROOM. It measures time and memory and is not one of the controls.

| direction | `R` | interval | strong edges moved, at least |
|---|---|---|---|
| FlyWire to male | `0.3401` | `0.3352` to `0.3442` | `0.940` |
| male to FlyWire | `0.3526` | `0.3484` to `0.3572` | `0.936` |

GPU memory reserved at the peak: `5.05` GB. `R*` was computed for quarter-size pairs, so it is not a
target for this pair. For the record: it lies inside the second interval and `0.0001` below the first.

Limits: hub types may be stronger in the real animals than here, so the `0.90` gate can still stop the
real run. The size of `R` here follows from the chosen noise and predicts nothing about
the real animals.

Files: `controls.json` (all 40 records), `r_star.json` (200 pairs), `full_size_pair.json`, and the logs.
