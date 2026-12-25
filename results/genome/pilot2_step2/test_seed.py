import numpy as np
import pytest
import torch

import arms
import gpu
import linear as lin
import seed as net
from conftest import QUICK


def fold_jobs(animal, seeds, fold=0):
    s = lin.split(animal.table, animal.cell_fold, fold)
    return s, arms._jobs(animal, s, seeds)


def test_inputs_and_sizes_of_the_plan(tiny_labels, device):
    grid, centroids, _ = tiny_labels
    a = arms.Animal("male", grid, centroids["male"], None, 5)
    width = {arm: net.inputs(grid, arm, a.positions).width for arm in net.ARMS}
    nt = grid.n_nt
    assert width == {"G": 16 + 2 * nt + 7, "MEAN": 16 + 2 * nt + 7, "LIN+NT": 16 + 2 * nt,
                     "LIN": 16, "POS+NT": 2 * nt + 7, "CODE": 16}
    # the plan's sizes: 168 lineages, 4,112 types, 6 transmitters
    empty = torch.zeros((1, 9)), torch.zeros((1, 0))
    g = net.Inputs(1, True, 168, empty[0], True)
    code = net.Inputs(1, True, 4112, empty[1], None)
    assert g.width == 35 and net.size(g) == 4929 and net.size(code) == 67425


def test_each_arm_reads_only_what_the_plan_gives_it(tiny_world):
    """Changing an input an arm must not read leaves its scores alone; one it reads moves them."""
    (animal, _), _, _ = tiny_world
    grid = animal.grid
    cells = lin.flat(animal.cell_fold == 0)
    rng = np.random.default_rng(0)
    order = rng.permutation(grid.n)
    from dataclasses import replace
    moved = {k: type(p)(-p.scaled, p.nm[:, ::-1] * [1, 2, 3]) for k, p in animal.positions.items()}
    for arm, (owner, reads_nt, place) in net.ARMS.items():
        inp = net.inputs(grid, arm, animal.positions)
        fit = net.Fit(net._start(inp, QUICK, np.random.default_rng(1)), 0, 0, 0)

        def score(g, positions):
            return net.predict(net.inputs(g, arm, positions), [fit], cells)

        base = score(grid, animal.positions)
        assert (score(replace(grid, nt=grid.nt[order]), animal.positions) != base).any() == reads_nt
        assert (score(grid, dict(animal.positions, type=moved["type"])) != base).any() == (
            place == "type")
        assert (score(grid, dict(animal.positions, lineage=moved["lineage"])) != base).any() == (
            place == "lineage")


def test_two_equal_runs_agree_bitwise(tiny_world):
    (animal, _), _, _ = tiny_world
    s, jobs = fold_jobs(animal, [(1,), (2,)])
    inp = net.inputs(animal.grid, "G", animal.positions)
    one, two = (net.train(inp, jobs, QUICK, inner=lin.flat(s.inner)) for _ in range(2))
    assert [f.bytes() for f in one] == [f.bytes() for f in two]
    assert one[0].bytes() != one[1].bytes()                       # different starts


def test_cpu_and_gpu_agree_on_output_loss_and_one_step(tiny_world, device, monkeypatch):
    if device == "cpu":
        pytest.skip("compared from the CUDA side")
    (animal, _), _, _ = tiny_world
    s, jobs = fold_jobs(animal, [(1,)])
    one_step = net.Recipe(edges_per_step=64, absent_per_step=192, cells_per_step=10**9, max_epochs=1)
    cells = lin.flat(s.hidden)
    out = {}
    for name in ("cpu", "cuda"):
        monkeypatch.setattr(gpu, "DEVICE", name)
        inp = net.inputs(animal.grid, "G", animal.positions)
        start = net.Fit(net._start(inp, one_step, np.random.default_rng(1)), 0, 0, 0)
        w = {k: gpu._to(v[None]) for k, v in start.weights.items()}
        batch = gpu._to(cells[None, :500], torch.int64)
        y = gpu._to((np.arange(500) % 3 == 0).astype(np.float32))
        fit, = net.train(inp, jobs, one_step, decays=(1e-3,), epochs=1)
        out[name] = {"output": net.predict(inp, [start], cells),
                     "loss": net._loss(w, inp, batch, y, torch.ones_like(y)).cpu().numpy(),
                     **fit.weights}
        assert any((fit.weights[k] != start.weights[k]).any() for k in fit.weights)
    for k, v in out["cpu"].items():
        np.testing.assert_allclose(v, out["cuda"][k], atol=2e-5, err_msg=k)


def test_fits_trained_together_do_not_meet(tiny_world):
    """A fit is the same, to rounding, alone and in a batch with a different table."""
    (animal, other), _, _ = tiny_world
    s, (job,) = fold_jobs(animal, [(1,)])
    _, (stranger,) = fold_jobs(animal.with_table(other.table), [(2,)])
    inp = net.inputs(animal.grid, "G", animal.positions)
    alone, = net.train(inp, [job], QUICK, decays=(1e-3,), epochs=1)
    together = net.train(inp, [stranger, job], QUICK, decays=(1e-3,), epochs=1)[1]
    for k, v in alone.weights.items():
        np.testing.assert_allclose(v, together.weights[k], atol=1e-4, err_msg=k)


def test_choice_is_the_best_inner_ap(tiny_world):
    """The kept weights reproduce the recorded AP, and longer training can only raise it."""
    (animal, _), _, _ = tiny_world
    s, jobs = fold_jobs(animal, [(1,)])
    inner = lin.flat(s.inner)
    inp = net.inputs(animal.grid, "G", animal.positions)
    short, = net.train(inp, jobs, QUICK, inner=inner)
    long, = net.train(inp, jobs, net.Recipe(**dict(vars(QUICK), max_epochs=12)), inner=inner)
    assert long.inner_ap >= short.inner_ap and long.decay in net.DECAYS and 1 <= long.epoch <= 12
    import metrics
    again = metrics.average_precision(net.predict(inp, [long], inner)[0], jobs[0].y_inner)
    assert again == pytest.approx(long.inner_ap, abs=1e-6)
    assert long.inner_ap > 2 * jobs[0].y_inner.mean()             # it does learn the planted rule


def test_epoch_length_ignores_the_wiring(tiny_world):
    (animal, _), _, _ = tiny_world
    s, (job,) = fold_jobs(animal, [(1,)])
    half = len(job.edges) // 2
    fewer = net.Job(job.edges[:half], np.sort(np.append(job.absent, job.edges[half:])), (1,))
    assert QUICK.steps(len(job.edges) + len(job.absent)) == QUICK.steps(
        len(fewer.edges) + len(fewer.absent))
    with pytest.raises(ValueError, match="same training cells"):
        inp = net.inputs(animal.grid, "G", animal.positions)
        net.train(inp, [job, net.Job(job.edges[:half], job.absent, (1,))], QUICK,
                  decays=(1e-3,), epochs=1)


def test_patience_stops_each_fit_by_itself(tiny_world, monkeypatch):
    """Scripted inner APs: a late record of a stopped fit does not count, although its neighbour
    keeps the batch running; without patience it does."""
    from dataclasses import replace
    (animal, _), _, _ = tiny_world
    s, (job,) = fold_jobs(animal, [(1,)])
    script = [[.5, .4, .4, .9, .9, .9, .9], [.1, .2, .3, .35, .36, .3, .3]]
    calls = []

    def score(w, inp, cells):
        calls.append(0)
        left = script[-len(w["b3"]):]                             # the first fit stops first
        return torch.tensor([[row[len(calls) - 1]] for row in left])

    class Ranked:
        def __init__(self, score, y):
            self.value = score[0]

        def ap(self):
            return self.value

    monkeypatch.setattr(net, "_score", score)
    monkeypatch.setattr(gpu, "Ranked", Ranked)
    inp = net.inputs(animal.grid, "G", animal.positions)
    got = {}
    for patience in (2, 100):
        calls.clear()
        fit, = net.train(inp, [job], replace(QUICK, max_epochs=7, patience=patience),
                         inner=lin.flat(s.inner), decays=(1e-4, 1e-3))
        got[patience] = (fit.epoch, fit.decay, len(calls))
    assert got == {2: (1, 1e-4, 7), 100: (4, 1e-4, 7)}


def test_a_stopped_fit_cannot_fail_the_others(tiny_world, monkeypatch):
    """The first fit stops after epoch 3 and would diverge after that; its neighbour trains on."""
    from dataclasses import replace
    (animal, _), _, _ = tiny_world
    s, (job,) = fold_jobs(animal, [(1,)])
    seen, loss = [], net._loss

    def score(w, inp, cells):
        seen.append(len(w["b3"]))
        rows = torch.arange(len(cells), device=cells.device, dtype=torch.float32)
        flat, better = torch.zeros_like(rows), rows * (len(seen) + 1)
        return torch.stack([flat, better][-len(w["b3"]):])

    def diverging(w, *rest):
        out = loss(w, *rest)
        return out * torch.tensor([float("nan"), 1.0], device=out.device) if (
            len(seen) >= 3 and len(out) == 2) else out

    class Ranked:
        def __init__(self, score, y):
            self.value = float(score[-1])

        def ap(self):
            return self.value

    monkeypatch.setattr(net, "_score", score)
    monkeypatch.setattr(net, "_loss", diverging)
    monkeypatch.setattr(gpu, "Ranked", Ranked)
    inp = net.inputs(animal.grid, "G", animal.positions)
    fit, = net.train(inp, [job], replace(QUICK, max_epochs=6, patience=2), inner=lin.flat(s.inner),
                     decays=(1e-4, 1e-3))
    assert fit.epoch == 6 and fit.decay == 1e-3 and seen == [2, 2, 2, 1, 1, 1]


def test_fits_keep_their_own_numbers_when_others_stop(tiny_world):
    """Every kept fit is, to rounding, the one it is when nobody leaves the batch."""
    from dataclasses import replace
    (animal, other), _, _ = tiny_world
    s, jobs = fold_jobs(animal, [(1,), (2,), (3,)])
    jobs += fold_jobs(animal.with_table(other.table), [(4,), (5,)])[1]
    inp, inner = net.inputs(animal.grid, "G", animal.positions), lin.flat(s.inner)
    recipe = replace(QUICK, max_epochs=10, patience=1)
    got = net.train(inp, jobs, recipe, inner=inner, decays=(1e-3,))
    assert len({f.epoch for f in got}) > 1                        # they do stop at different times
    for j, fit in enumerate(got):
        whole = net.train(inp, jobs, replace(recipe, patience=100, max_epochs=fit.epoch),
                          inner=inner, decays=(1e-3,))[j]
        assert whole.epoch == fit.epoch
        for name, v in fit.weights.items():
            np.testing.assert_allclose(v, whole.weights[name], atol=1e-3, err_msg=name)
