"""CLI of Pilot 2 Step 1. numpy is imported only after the process is pinned and limited.

  synth-pair          one synthetic pair through the whole pipeline (also the timing run)
  reference           R* of plan section 7 from reference.py, over 200 pairs
  controls            the 20 + 20 campaign of plan section 7; reads R* written by `reference`
  real                the two connectomes; refuses without --allow-real-data
  vnc                 secondary arm, not implemented

The pipeline runs on the GPU (gpu.py) unless --device cpu is given. The environment needs torch and
pyarrow: uv run --no-project --python tools/.venv/Scripts/python.exe --with pyarrow python ...

CPU budget (plan section 10): at most 28 workers, one BLAS thread each, the process and its
children pinned to logical CPUs 0-27 and run below normal priority, so other programs go first.
"""
import argparse
import ctypes
import hashlib
import json
import os
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REPO_ROOT = HERE.parents[2]
DEFAULT_DATA = REPO_ROOT.parent / "connectome-seed-data"
MAX_WORKERS = 28
N_CPUS = 28
DEFAULT_WORKERS = 14
REFERENCE_PAIRS = 200        # plan section 7
REFERENCE_CODE = ("reference.py", "synth.py")      # R* depends on nothing else
GPU_PAIRS = 4                # quarter-size pairs side by side on the one GPU
BELOW_NORMAL = 0x4000        # Windows priority class
THREAD_VARIABLES = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")


def limit_threads():
    for name in THREAD_VARIABLES:
        os.environ[name] = "1"


def pin(n_cpus=N_CPUS):
    """Pin this process to logical CPUs 0..n_cpus-1 below normal priority; children inherit both.

    Returns the mask in force.
    """
    wanted = (1 << n_cpus) - 1
    if os.name != "nt":
        allowed = os.sched_getaffinity(0)
        os.sched_setaffinity(0, {c for c in allowed if c < n_cpus})
        os.nice(5)
        return sum(1 << c for c in os.sched_getaffinity(0))
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.GetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_size_t),
                                           ctypes.POINTER(ctypes.c_size_t)]
    k32.SetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]
    handle = k32.GetCurrentProcess()
    process, system = ctypes.c_size_t(), ctypes.c_size_t()

    def read():
        if not k32.GetProcessAffinityMask(handle, ctypes.byref(process), ctypes.byref(system)):
            raise ctypes.WinError(ctypes.get_last_error())

    read()
    if not k32.SetProcessAffinityMask(handle, wanted & system.value):
        raise ctypes.WinError(ctypes.get_last_error())
    k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    if not k32.SetPriorityClass(handle, BELOW_NORMAL):
        raise ctypes.WinError(ctypes.get_last_error())
    read()
    return process.value


def workers_count(text):
    value = int(text)
    if not 1 <= value <= MAX_WORKERS:
        raise argparse.ArgumentTypeError(f"workers must be 1..{MAX_WORKERS}, got {value}")
    return value


def parser():
    top = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = top.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--workers", type=workers_count, default=DEFAULT_WORKERS)
    common.add_argument("--device", choices=("cpu", "cuda"), default="cuda",
                        help="cuda by default; `reference` always runs on the CPU")
    common.add_argument("--seed", type=int, default=0)
    common.add_argument("--data-root", type=Path, default=DEFAULT_DATA)
    common.add_argument("--out", type=Path, default=HERE / "output")
    one = sub.add_parser("synth-pair", parents=[common])
    one.add_argument("--absent", action="store_true")
    one.add_argument("--full-size", action="store_true")
    one.add_argument("--rewirings", type=int, default=99)
    one.add_argument("--draws", type=int, default=1000)
    ref = sub.add_parser("reference", parents=[common])
    ref.add_argument("--pairs", type=int, default=REFERENCE_PAIRS)
    sub.add_parser("controls", parents=[common])
    real = sub.add_parser("real", parents=[common])
    real.add_argument("--allow-real-data", action="store_true",
                      help="required: this reads connection weights; only on Mike's word")
    real.add_argument("--skip-left-right", action="store_true")
    sub.add_parser("vnc", parents=[common])
    return top


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 22), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _annotation_tables(data_root):
    import grid
    files = {a: data_root / p for a, p in grid.ANNOTATION_FILES.items()}
    return grid.read_flywire(files["flywire"]), grid.read_male(files["male"]), files


def _synthetic(sizes, planted, seed, *, workers, rewirings, draws, with_left_right,
               verdict_only=False, log=print, device="cpu", save=None):
    import numpy as np
    import grid
    import load
    import pipeline
    import synth
    pipeline.use_device(device)
    pair = synth.make_pair(*sizes, planted, np.random.default_rng([seed, int(planted)]))
    g = grid.build_grid(pair["flywire"][0], pair["male"][0])
    flywire, male = (load.aggregate(g, *pair[a]) for a in ("flywire", "male"))
    return pipeline.analyse(g, flywire, male, n_rewire=rewirings, n_boot=draws, seed=seed,
                            workers=workers, with_left_right=with_left_right,
                            verdict_only=verdict_only, log=log, save=save)


def _quiet(_):
    pass


def _control_task(task):
    """One control pair in one process: the arms that the verdict reads."""
    sizes, planted, seed, device = task
    return _synthetic(sizes, planted, seed, workers=1, rewirings=99, draws=1000,
                      with_left_right=False, verdict_only=True, log=_quiet, device=device)


def _checks_task(task):
    """Controls 3 to 5 on one pair of the campaign's size, with the threshold fixed beforehand."""
    sizes, seed, device = task
    import numpy as np
    import checks
    import grid
    import load
    import pipeline
    import synth
    pipeline.use_device(device)
    pair = synth.make_pair(*sizes, True, np.random.default_rng([seed, 1]))
    g = grid.build_grid(pair["flywire"][0], pair["male"][0])
    flywire, male = (load.aggregate(g, *pair[a]) for a in ("flywire", "male"))
    cells = (g.cell_fold >= 0) & ~np.isin(g.cell_fold, grid.SEALED_FOLDS)
    return checks.run_all(g, flywire, male, load.male_threshold(flywire.types(), male.types(), cells))


def _write(folder, name, record):
    folder.mkdir(parents=True, exist_ok=True)
    partial = folder / f"{name}.tmp"
    partial.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    partial.replace(folder / name)                # a stop in mid-write leaves no half file


def signature(sizes, seed, files=None):
    """What a saved part depends on: its code (all but the tests, or `files`), sizes and seed."""
    digest = hashlib.sha256(json.dumps([sizes, seed]).encode())
    for path in sorted(HERE.glob("*.py")):
        if path.name in files if files else not path.name.startswith(("test_", "conftest")):
            digest.update(path.name.encode() + path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def _part_task(job):
    """Run one task and save it at once; a part already saved with this signature is reused."""
    folder, name, sign, func, task = job
    path = folder / f"{name}.json"
    if path.exists():
        part = json.loads(path.read_text(encoding="utf-8"))
        if part["signature"] != sign:
            raise RuntimeError(f"{path.name} was made by other code, sizes or seed; "
                               "use an empty output folder")
        return part["result"]
    started = time.time()
    result = func(task)
    _write(folder, path.name, {"signature": sign, "seconds": time.time() - started,
                               "result": result})
    return json.loads(path.read_text(encoding="utf-8"))["result"]


def free_memory_gb():
    """Free physical memory (Windows; None elsewhere)."""
    if os.name != "nt":
        return None

    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong) for n in ("total", "free", "f1", "f2", "f3", "f4", "f5")]

    status = Status(length=ctypes.sizeof(Status))
    ctypes.WinDLL("kernel32").GlobalMemoryStatusEx(ctypes.byref(status))
    return status.free / 2**30


def watch_memory(machine, every=2.0):
    """Keep the machine's lowest free memory in the record; it includes other programs."""
    machine["free_memory_gb_start"] = machine["free_memory_gb_min"] = free_memory_gb()

    def loop():
        while True:
            time.sleep(every)
            machine["free_memory_gb_min"] = min(machine["free_memory_gb_min"], free_memory_gb())

    if machine["free_memory_gb_start"] is not None:
        threading.Thread(target=loop, daemon=True).start()


def read_r_star(folder, sign):
    """R* for the controls: only from the registered number of pairs, same code, sizes and seed."""
    record = json.loads((folder / "r_star.json").read_text(encoding="utf-8"))
    if len(record["pairs"]) != REFERENCE_PAIRS or record["signature"] != sign:
        raise SystemExit(f"REFUSED: r_star.json has {len(record['pairs'])} pairs "
                         f"({REFERENCE_PAIRS} required) or comes from other code, sizes or seed")
    return record["r_star"]


def _result_markdown(record):
    lines = ["# Pilot 2, Step 1: result", "",
             "Read by section 8 of `docs/plans/2026-12-24-pilot2-central-brain-grammar-tier1.md`.",
             "", "| types | direction | AP(F) | AP(C) | R | 95 % interval | p_S | 95th pct R(S) "
             "| draws dropped |",
             "|---|---|---|---|---|---|---|---|---|"]
    for table, label in (("no_dimorphic", "without dimorphic (verdict)"), ("all", "all")):
        for name, d in record["directions"].items():
            t = d["tables"][table]
            lines.append(f"| {label} | {name} | {t['AP']['F']:.4f} | {t['AP']['C']:.4f} "
                         f"| {t['R']:.4f} | {t['interval'][0]:.4f} .. {t['interval'][1]:.4f} "
                         f"| {t['S']['p']:.2f} | {t['S']['q95']:.4f} | {t['draws_dropped']} |")
    read = record["reading"]["no_dimorphic"]
    lines += ["", f"**Verdict: {read['verdict']}**", ""]
    lines += [f"- {c}" for c in read["conditions"]]
    lines += ["", "All other reported arms are in `record.json`."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    args = parser().parse_args(argv)
    if args.command == "vnc":
        raise NotImplementedError("the VNC secondary arm is not implemented")
    if args.command == "real" and not args.allow_real_data:
        raise SystemExit("REFUSED: real connection data needs --allow-real-data")

    limit_threads()
    mask = pin()
    machine = {"workers": args.workers, "affinity_mask": hex(mask), "blas_threads_per_worker": 1,
               "logical_cpus": os.cpu_count(), "command": args.command, "seed": args.seed,
               "device": "cpu" if args.command == "reference" else args.device}
    watch_memory(machine)
    print(f"machine: {machine}")
    started = time.time()

    if args.command == "synth-pair":
        import grid
        import synth
        fw, male, _ = _annotation_tables(args.data_root)
        sizes = synth.lineage_sizes(grid.build_grid(fw, male), 1 if args.full_size else 4)

        def save(record):                     # after the verdict and after each reported arm
            record["machine"] = dict(machine, seconds=time.time() - started)
            _write(args.out, "synth_pair.json", record)

        record = _synthetic(sizes, not args.absent, args.seed, workers=args.workers,
                            rewirings=args.rewirings, draws=args.draws, with_left_right=True,
                            device=args.device, save=save)
        save(record)
    elif args.command == "reference":
        import numpy as np
        import grid
        import pipeline
        import reference
        import synth
        fw, male, _ = _annotation_tables(args.data_root)
        sizes = synth.lineage_sizes(grid.build_grid(fw, male))
        sign = signature(sizes, args.seed, REFERENCE_CODE)
        found = pipeline.Runner(args.workers).map(_part_task, [
            (args.out / "parts", f"reference_{k:03d}", sign, reference.one_pair,
             (*sizes, args.seed, k)) for k in range(args.pairs)])
        r_star = {d: float(np.mean([r[d] for r in found])) for d in found[0]}
        machine["seconds"] = time.time() - started
        _write(args.out, "r_star.json", {"r_star": r_star, "signature": sign, "pairs": found,
                                         "machine": machine})
        print(f"R* {r_star}")
    elif args.command == "controls":
        import grid
        import pipeline
        import synth
        fw, male, _ = _annotation_tables(args.data_root)
        sizes = synth.lineage_sizes(grid.build_grid(fw, male))
        sign = signature(sizes, args.seed)
        r_star = read_r_star(args.out, signature(sizes, args.seed, REFERENCE_CODE))
        parts = args.out / f"parts_{args.device}"
        # controls 3 to 5 first: they raise on a failure, before the 40 pairs
        checked = _part_task((parts, "checks", sign, _checks_task, (sizes, args.seed, args.device)))
        if args.device == "cuda":
            import gpu
            gpu.release()
        side_by_side = min(args.workers, GPU_PAIRS) if args.device == "cuda" else args.workers
        found = pipeline.Runner(side_by_side).map(_part_task, [
            (parts, f"{'planted' if p else 'absent'}_{k:02d}", sign, _control_task,
             (sizes, p, args.seed + k, args.device)) for p in (True, False) for k in range(20)])
        runs = {True: found[:20], False: found[20:]}
        passed, counts = synth.check_controls(runs[True], runs[False], r_star)
        machine["seconds"] = time.time() - started
        _write(args.out, "controls.json", {"passed": passed, "counts": counts, "r_star": r_star,
                                           "checks_3_to_5": checked,
                                           "machine": machine, "planted": runs[True],
                                           "absent": runs[False]})
        if not passed:
            raise SystemExit(f"CONTROLS FAILED: {counts}")
    else:
        import numpy
        import scipy
        import grid
        import load
        import pipeline
        pipeline.use_device(args.device)
        fw, male, files = _annotation_tables(args.data_root)
        for animal, (path, _) in load.WEIGHT_FILES.items():
            files[f"{animal}_weights"] = args.data_root / path
        hashes = {p.name: _sha256(p) for p in files.values()}
        g = grid.build_grid(fw, male)
        neurons = {"flywire": fw, "male": male}
        connections = {a: load.aggregate(g, neurons[a],
                                         load.read_batches(args.data_root / path, columns))
                       for a, (path, columns) in load.WEIGHT_FILES.items()}

        def save(record):
            record["input_sha256"] = hashes
            record["machine"] = dict(machine, seconds=time.time() - started,
                                     python=sys.version.split()[0], numpy=numpy.__version__,
                                     scipy=scipy.__version__)
            _write(args.out, "record.json", record)
            (args.out / "RESULT.md").write_text(_result_markdown(record), encoding="utf-8")

        pipeline.analyse(g, connections["flywire"], connections["male"], seed=args.seed,
                         workers=args.workers, with_left_right=not args.skip_left_right, save=save)
    print(f"done in {time.time() - started:.0f} s; output folder: {args.out.name}")


if __name__ == "__main__":
    main()
