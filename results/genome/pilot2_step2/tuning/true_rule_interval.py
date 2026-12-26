"""Interval of Q when the true rule itself stands in for G, on trial worlds. No network is trained.

    python tuning/true_rule_interval.py <out.json> middle:103:1 near:103:1 ...      (kind:seed:divisor)
"""
import json
import sys
import time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "pilot2_step1")]
import gpu  # noqa: E402
import linear as lin  # noqa: E402
import metrics  # noqa: E402
import reading  # noqa: E402
import seed_run as r  # noqa: E402
import study  # noqa: E402
import worlds  # noqa: E402
from grid import DEV_FOLDS  # noqa: E402
r.step1.limit_threads(); r.step1.pin()
g, c, _, _ = r.labels(r.step1.DEFAULT_DATA)
out = {}
for spec in sys.argv[2:]:
    kind, seed, div = spec.split(":")
    if int(seed) < r.TUNING_SEEDS:
        raise SystemExit("REFUSED: these seeds belong to the controls")
    t = time.time()
    animals, truth, true = worlds.make_world(kind, g, c, int(seed), int(div))
    gpu.release()
    grid = animals[0].grid
    mult = metrics.bootstrap_draws(len(grid.lineages), 1000, np.random.default_rng([int(seed), 4]))
    for a in animals:
        folds = []
        for f in DEV_FOLDS:
            side = study._sides(a, f, False)
            cells = side["both"]["cells"]
            s = lin.split(a.table, a.cell_fold, f)
            F = lin.fit_f(a.table, a.threshold, s).logit(cells, grid.n)
            folds.append(dict(side, scores={"G": truth[a.name].ravel()[cells][None], "F": F[None]}))
        d = reading.score_animal(grid, folds, mult)["no_dimorphic"]["differences"]["Q"]
        out[f"{spec}:{a.name}"] = d
        print(spec, a.name, "Q* %.3f [%.3f, %.3f] r %.2f" % (d["value"], *d["interval"], 1 - d["interval"][0] / d["value"]), "check %.3f" % true[a.name]["Q*"], round(time.time() - t), "s", flush=True)
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
