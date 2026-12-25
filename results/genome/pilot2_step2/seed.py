"""The seed G and its variants: one small network for every pair of types (Step 2 plan, section 4).

Many fits are trained side by side as one batched network: the parameters of fit k never meet those
of another fit. Within a job (one random start, or one rewiring) all weight decays share the start
and the drawn cells. All random numbers are drawn on the host with numpy.

Bit-for-bit repeatability needs torch's deterministic mode, switched on only inside `train`.
The device is `gpu.DEVICE` of Step 1.
"""
import os
from contextlib import contextmanager
from dataclasses import dataclass

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import numpy as np
import torch
from torch.nn.functional import softplus

import gpu
from soma import DISTANCE_UNIT

CODE_SIZE, HIDDEN = 8, 32
DECAYS = (1e-5, 1e-4, 1e-3)
EVAL_CELLS = 6_000_000                 # fits x cells held at once while scoring

# name: (what owns the learned codes, transmitter read, whose position is read)
ARMS = {
    "G": ("lineage", True, "type"),
    "MEAN": ("lineage", True, "lineage"),
    "LIN+NT": ("lineage", True, None),
    "LIN": ("lineage", False, None),
    "POS+NT": (None, True, "type"),
    "CODE": ("type", False, None),
}


@dataclass(frozen=True)
class Recipe:
    """Chosen on synthetic worlds (tuning.py, section 11 of the plan). An epoch is a fixed number of
    steps set by the number of training cells, never by the wiring; its cells are drawn anew, with
    replacement."""
    lr: float = 1e-2
    edges_per_step: int = 2048
    absent_per_step: int = 16384
    absent_weight: float = 1.0         # weight of one drawn absent cell against one drawn edge
    cells_per_step: int = 100_000
    max_epochs: int = 150
    patience: int = 25                 # a fit stops after this many epochs without a better inner AP
    code_sd: float = 0.1               # spread of the lineage (or type) codes at the start

    def steps(self, n_cells):
        return -(-n_cells // self.cells_per_step)


@dataclass
class Inputs:
    """What one arm may read, per type, on the device."""
    n: int
    unit: object                       # index of the learned code, or None
    n_units: int
    static: object                     # n x columns: transmitter, position
    nm: object                         # positions for the distance, or None

    @property
    def width(self):
        return 2 * (CODE_SIZE * (self.unit is not None) + self.static.shape[1]) + (
            self.nm is not None)


def inputs(grid, arm, positions):
    """`positions`: {"type": Positions, "lineage": Positions}. Unscored types read as zeros; no
    cell of theirs is ever asked for."""
    owner, reads_nt, place = ARMS[arm]
    scored = grid.type_lin >= 0
    columns = []
    if reads_nt:
        columns.append(np.eye(grid.n_nt)[grid.nt])
    if place:
        columns.append(np.nan_to_num(positions[place].scaled))
    static = np.concatenate(columns, axis=1) if columns else np.zeros((grid.n, 0))
    unit, n_units = None, 0
    if owner == "lineage":
        unit, n_units = np.where(scored, grid.type_lin, 0), len(grid.lineages)
    elif owner == "type":
        unit, n_units = np.where(scored, np.cumsum(scored) - 1, 0), int(scored.sum())
    return Inputs(
        grid.n, None if unit is None else gpu._to(unit, torch.int64), n_units,
        gpu._to(static, torch.float32),
        gpu._to(np.nan_to_num(positions[place].nm) / DISTANCE_UNIT, torch.float32)
        if place else None)


def size(inp):
    """Learned numbers of one network."""
    codes = 2 * CODE_SIZE * inp.n_units
    return codes + (inp.width + 1) * HIDDEN + (HIDDEN + 1) * HIDDEN + HIDDEN + 1


def _start(inp, recipe, rng):
    def layer(a, b):
        return rng.normal(0, np.sqrt(2 / a), (a, b))

    out = {"w1": layer(inp.width, HIDDEN), "b1": np.zeros((1, HIDDEN)),
           "w2": layer(HIDDEN, HIDDEN), "b2": np.zeros((1, HIDDEN)),
           "w3": layer(HIDDEN, 1), "b3": np.zeros((1, 1))}
    if inp.unit is not None:
        for name in ("source", "target"):
            out[name] = rng.normal(0, recipe.code_sd, (inp.n_units, CODE_SIZE))
    return {k: v.astype(np.float32) for k, v in out.items()}


def _forward(w, inp, cells):
    """`cells`: fits x cells, flat indices. Returns the log-odds, same shape."""
    k, m = cells.shape
    a, b = cells // inp.n, cells % inp.n
    parts = []
    if inp.unit is not None:
        shift = torch.arange(k, device=cells.device)[:, None] * inp.n_units
        for name, t in (("source", a), ("target", b)):
            flat = (inp.unit[t] + shift).ravel()
            parts.append(w[name].reshape(-1, CODE_SIZE).index_select(0, flat)
                         .view(k, m, CODE_SIZE))
    parts += [inp.static[a], inp.static[b]]
    if inp.nm is not None:
        parts.append((inp.nm[a] - inp.nm[b]).square().sum(-1, keepdim=True).sqrt())
    x = torch.cat(parts, -1)
    x = torch.relu(torch.baddbmm(w["b1"], x, w["w1"]))
    x = torch.relu(torch.baddbmm(w["b2"], x, w["w2"]))
    return torch.baddbmm(w["b3"], x, w["w3"])[..., 0]


def _loss(w, inp, cells, y, weight):
    eta = _forward(w, inp, cells)
    return (weight * (softplus(eta) - y * eta)).sum(-1) / weight.sum(-1)


def _score(w, inp, cells):
    """fits x cells log-odds, in pieces."""
    k = len(w["b3"])
    size = max(1, EVAL_CELLS // k)
    with torch.no_grad():
        return torch.cat([_forward(w, inp, part.expand(k, -1)) for part in
                          torch.split(cells, size)], 1)


@contextmanager
def _deterministic():
    before = torch.are_deterministic_algorithms_enabled()
    torch.use_deterministic_algorithms(True)
    try:
        yield
    finally:
        torch.use_deterministic_algorithms(before)


@dataclass
class Job:
    """One random start on one table. `edges`, `absent`: training cells as flat indices."""
    edges: np.ndarray
    absent: np.ndarray
    seed: tuple
    y_inner: np.ndarray = None


@dataclass
class Fit:
    weights: dict                      # numpy float32
    decay: float
    epoch: int
    inner_ap: float

    def bytes(self):
        return np.array([self.decay, self.epoch]).tobytes() + b"".join(
            self.weights[k].tobytes() for k in sorted(self.weights))


def train(inp, jobs, recipe, inner=None, decays=DECAYS, epochs=None):
    """Fit every job at every decay; keep, per job, the decay and epoch with the highest AP on the
    `inner` cells (ties: the larger decay, then the earlier epoch). Without `inner`, train for
    `epochs` epochs at the single given decay (section 6).

    A fit that has stopped leaves the batch: it costs no time and can no longer fail the others."""
    if (inner is None) == (epochs is None) or (inner is None and len(decays) != 1):
        raise ValueError("give either inner cells or a fixed decay and number of epochs")
    n_cells = {len(j.edges) + len(j.absent) for j in jobs}
    if len(n_cells) != 1:
        raise ValueError("jobs trained together must have the same training cells")
    steps = recipe.steps(n_cells.pop())
    k, d = len(jobs), len(decays)

    pools = {}
    def pool(cells):                   # starts of one table share their cells on the device
        return pools.setdefault(id(cells), gpu._to(cells, torch.int32))

    pairs = [(pool(j.edges), pool(j.absent)) for j in jobs]
    rngs = [np.random.default_rng(j.seed) for j in jobs]
    starts = [_start(inp, recipe, r) for r in rngs]
    w = {name: gpu._to(np.stack([s[name] for s in starts])).repeat_interleave(d, 0)
         for name in starts[0]}
    moments = {name: (torch.zeros_like(v), torch.zeros_like(v)) for name, v in w.items()}
    decay = gpu._to(np.tile(decays, k), torch.float32)[:, None, None]
    drawn = (recipe.edges_per_step, recipe.absent_per_step)
    y = torch.zeros(sum(drawn), device=gpu.DEVICE)
    y[:drawn[0]] = 1.0
    weight = torch.where(y > 0, 1.0, recipe.absent_weight)
    if inner is not None:
        inner = gpu._to(inner, torch.int64)
        truth = [gpu._to(np.asarray(j.y_inner, bool)) for j in jobs]
    best = [None] * k
    last = np.zeros((k, d), int)       # epoch of the highest inner AP of each fit
    top = np.full((k, d), -1.0)
    live = [(j, e) for j in range(k) for e in range(d)]            # the fit in each row of `w`
    beta1, beta2, t = 0.9, 0.999, 0

    with _deterministic():
        for epoch in range(1, (epochs or recipe.max_epochs) + 1):
            jobs_left = sorted({j for j, _ in live})
            batch = torch.stack([torch.cat([
                cells[gpu._to(rngs[j].integers(0, len(cells), (steps, m)))]
                for cells, m in zip(pairs[j], drawn)], 1) for j in jobs_left])
            batch = batch.long()[[jobs_left.index(j) for j, _ in live]]
            for step in range(steps):
                t += 1
                for v in w.values():
                    v.requires_grad_(True)
                # the sum over fits: each fit's gradient is that of its own loss
                loss = _loss(w, inp, batch[:, step], y, weight).sum()
                grads = torch.autograd.grad(loss, list(w.values()))
                with torch.no_grad():
                    for (name, v), g in zip(w.items(), grads):
                        g = g + decay * v
                        first, second = moments[name]
                        first.mul_(beta1).add_(g, alpha=1 - beta1)
                        second.mul_(beta2).addcmul_(g, g, value=1 - beta2)
                        v = v.detach()
                        v -= recipe.lr * (first / (1 - beta1 ** t)) / (
                            (second / (1 - beta2 ** t)).sqrt() + 1e-8)
                        w[name] = v
            if not all(bool(torch.isfinite(v).all()) for v in w.values()):
                raise FloatingPointError(f"a fit diverged in epoch {epoch}")
            if inner is None:
                continue
            score = _score(w, inp, inner)
            for row, (j, e) in enumerate(live):
                ap = float(gpu.Ranked(score[row].double(), truth[j]).ap())
                if ap > top[j, e]:
                    top[j, e], last[j, e] = ap, epoch
                if best[j] is None or (ap, decays[e]) > (best[j].inner_ap, best[j].decay):
                    # a copy: on the CPU .numpy() shares memory that the next step overwrites
                    best[j] = Fit({n: v[row].cpu().numpy().copy() for n, v in w.items()},
                                  decays[e], epoch, ap)
            stay = [row for row, fit in enumerate(live) if epoch - last[fit] < recipe.patience]
            if not stay:
                break
            if len(stay) < len(live):
                live = [live[row] for row in stay]
                w = {name: v[stay] for name, v in w.items()}
                moments = {name: (m[stay], v[stay]) for name, (m, v) in moments.items()}
                decay = decay[stay]
    if inner is None:
        return [Fit({n: v[j].cpu().numpy().copy() for n, v in w.items()}, decays[0], epochs, None)
                for j in range(k)]
    return best


def predict(inp, fits, cells):
    """fits x cells log-odds as numpy float32."""
    w = {name: gpu._to(np.stack([f.weights[name] for f in fits])) for name in fits[0].weights}
    return _score(w, inp, gpu._to(cells, torch.int64)).cpu().numpy()
