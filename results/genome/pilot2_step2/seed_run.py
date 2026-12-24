"""CLI of Pilot 2 Step 2.

  tune        recipes compared on synthetic worlds: mean Q / Q* of G alone (tuning.py)
  world       one synthetic world: tuning of the recipe and the noise, and timing
  controls    section 8: leakage, seal, and five worlds of each of the six kinds
  real        sections 5 to 7 on the two connectomes; refuses without --allow-real-data

`controls` and `real` refuse until SETTLED is set, which happens in the same commit as the dated
note of section 11 of the plan. Environment and CPU limits as in Step 1 (`../pilot2_step1/run.py`).
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEP1 = HERE.parent / "pilot2_step1"
for folder in (STEP1, HERE):
    sys.path.insert(0, str(folder))

import run as step1  # noqa: E402

SETTLED = False                        # recipe and worlds settled by a dated note in the plan
TUNING_SEEDS = 100                     # `world` uses seeds from here on, `controls` 0 to 4


def parser():
    top = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = top.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--data-root", type=Path, default=step1.DEFAULT_DATA)
    common.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    common.add_argument("--out", type=Path, default=HERE / "output")
    one = sub.add_parser("world", parents=[common])
    one.add_argument("--kind", required=True)
    one.add_argument("--noise", type=float, help="default: found so that Q* hits its target")
    one.add_argument("--seed", type=int, default=TUNING_SEEDS)
    one.add_argument("--divisor", type=int, default=4)
    one.add_argument("--recipe", type=json.loads, default={}, help="JSON, fields of seed.Recipe")
    one.add_argument("--only-true", action="store_true", help="Q* alone: no network is trained")
    one.add_argument("--full", action="store_true", help="every arm, not only those of the verdict")
    one.add_argument("--starts", type=int, default=5)
    one.add_argument("--rewirings", type=int, default=19)
    one.add_argument("--draws", type=int, default=1000)
    tune = sub.add_parser("tune", parents=[common])
    tune.add_argument("--variants", nargs="+", required=True, help="names in tuning.VARIANTS")
    tune.add_argument("--worlds", nargs="+", help="kind:seed; default: all of tuning.WORLDS")
    tune.add_argument("--divisor", type=int, default=4)
    sub.add_parser("controls", parents=[common])
    real = sub.add_parser("real", parents=[common])
    real.add_argument("--allow-real-data", action="store_true",
                      help="required: this reads connection weights; only on Mike's word")
    return top


def signature(*parts):
    digest = hashlib.sha256(json.dumps(parts).encode())
    for folder in (STEP1, HERE):
        for path in sorted(folder.glob("*.py")):
            if not path.name.startswith(("test_", "conftest")):
                digest.update(path.name.encode() + path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def labels(data_root):
    """Grid and folded soma positions; only annotation tables are read."""
    import grid
    import soma
    flywire, male, files = step1._annotation_tables(data_root)
    g = grid.build_grid(flywire, male)
    neurons = {"flywire": flywire, "male": male}
    return g, {a: soma.folded(g, t) for a, t in neurons.items()}, neurons, files


def one_world(g, centroids, kind, seed, recipe, divisor=4, noise=None, only_true=False, save=None,
              **options):
    import study
    import worlds
    animals, _, true = worlds.make_world(kind, g, centroids, seed, divisor, noise)
    if only_true:
        return {"true": true}
    keep = save and (lambda r: save(dict(r, true=true)))         # after each animal, not only at the end
    return dict(study.study(animals, recipe, seed=seed, save=keep, **options), true=true)


def _device(name):
    import gpu
    gpu.DEVICE = name


def _controls(args, save):
    import seed as net
    import seed_checks
    import worlds
    recipe = net.Recipe()
    g, centroids, _, _ = labels(args.data_root)
    sign = signature(vars(recipe), args.device)
    parts = args.out / f"parts_{args.device}"

    def checks(_):
        (animal, other), _, _ = worlds.make_world("clear", g, centroids, 0)
        return {a.name: {"leakage": seed_checks.leakage(a, 0, recipe),
                         "rewiring": seed_checks.sealed_cells_refused(a)} for a in (animal, other)}

    record = {"checks": step1._part_task((parts, "checks", sign, checks, None)), "worlds": {}}
    for kind in worlds.KINDS:
        found = [step1._part_task((
            parts, f"{kind}_{k}", sign,
            lambda k: one_world(g, centroids, kind, k, recipe, full=False), k))
            for k in range(5)]
        passed, counts = worlds.check_world(kind, found)
        record["worlds"][kind] = {"passed": bool(passed), "counts": counts}
        print(kind, passed, counts)
        save(record)
    record["passed"] = all(w["passed"] for w in record["worlds"].values())
    save(record)
    if not record["passed"]:
        raise SystemExit("CONTROLS FAILED")


def _real(args, save):
    import numpy as np
    import arms
    import load
    import pipeline
    import seed as net
    import study
    from grid import SEALED_FOLDS
    g, centroids, neurons, files = labels(args.data_root)
    paths = {a: args.data_root / p for a, (p, _) in load.WEIGHT_FILES.items()}
    hashes = {p.name: step1._sha256(p) for p in (*files.values(), *paths.values())}
    tables = {a: load.aggregate(g, neurons[a], load.read_batches(paths[a], columns)).types()
              for a, (_, columns) in load.WEIGHT_FILES.items()}
    cells = (g.cell_fold >= 0) & ~np.isin(g.cell_fold, SEALED_FOLDS)
    threshold = {"flywire": pipeline.FLYWIRE_THRESHOLD}
    threshold["male"] = load.male_threshold(tables["flywire"], tables["male"], cells,
                                            threshold["flywire"])
    animals = [arms.Animal(a, g, centroids[a], tables[a], threshold[a])
               for a in ("flywire", "male")]
    study.study(animals, net.Recipe(), save=lambda r: save(dict(r, input_sha256=hashes)))


def main(argv=None):
    args = parser().parse_args(argv)
    if args.command == "real" and not args.allow_real_data:
        raise SystemExit("REFUSED: real connection data needs --allow-real-data")
    if args.command in ("controls", "real") and not SETTLED:
        raise SystemExit("REFUSED: the size of the control worlds is not settled in the plan yet")
    if args.command == "world" and args.seed < TUNING_SEEDS:
        raise SystemExit(f"REFUSED: seeds below {TUNING_SEEDS} belong to the controls")
    step1.limit_threads()
    machine = {"affinity_mask": hex(step1.pin()), "command": args.command, "device": args.device}
    step1.watch_memory(machine)
    _device(args.device)
    started = time.time()

    def save(record):
        import torch
        machine["seconds"] = time.time() - started
        if args.device == "cuda":
            machine.update(torch=torch.__version__, gpu=torch.cuda.get_device_name(),
                           peak_reserved_gb=torch.cuda.max_memory_reserved() / 2**30)
        step1._write(args.out, f"{args.command}.json", dict(record, machine=machine))

    if args.command == "world":
        import seed as net
        g, centroids, _, _ = labels(args.data_root)
        save(one_world(g, centroids, args.kind, args.seed, net.Recipe(**args.recipe),
                       args.divisor, args.noise, args.only_true, save, full=args.full,
                       starts=args.starts, rewirings=args.rewirings, n_boot=args.draws))
    elif args.command == "tune":
        import tuning
        g, centroids, _, _ = labels(args.data_root)
        chosen = [(k, int(s)) for k, s in (w.split(":") for w in args.worlds or [])]
        if any(s < TUNING_SEEDS for _, s in chosen):
            raise SystemExit(f"REFUSED: seeds below {TUNING_SEEDS} belong to the controls")
        save(tuning.compare(g, centroids, args.variants, chosen, args.divisor))
    elif args.command == "controls":
        _controls(args, save)
    else:
        _real(args, save)
    print(f"done in {time.time() - started:.0f} s")


if __name__ == "__main__":
    main()
