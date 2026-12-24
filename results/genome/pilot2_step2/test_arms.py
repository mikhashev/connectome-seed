import numpy as np
import pytest

import arms
import gpu
import linear as lin
import metrics
import model
import pipeline as P
import seed_checks
from conftest import QUICK


@pytest.fixture
def animal(tiny_world):
    return tiny_world[0][1]


def test_f_is_n1_of_step_1(animal):
    mine = lin.fit_f(animal.table, animal.threshold,
                     lin.split(animal.table, animal.cell_fold, 2))
    old = P.fit_floor(animal.table, animal.threshold, animal.cell_fold, 2)
    assert mine.lam == old["lambda"]
    for a, b in zip(mine.params, old["params"]):
        np.testing.assert_allclose(a, b, atol=1e-6)


def test_rich_is_rich_of_step_1_on_other_positions(animal):
    grid, nm = animal.grid, animal.positions["type"].nm
    s = lin.split(animal.table, animal.cell_fold, 2, one_way=True)
    f = lin.fit_f(animal.table, animal.threshold, s)
    mine = lin.fit_on_top(f, False, animal.table, animal.threshold, s, grid, nm, reciprocal=True)
    old = P.fit_rich(animal.table, animal.threshold, animal.cell_fold, 2, nm, grid.nt, grid.n_nt)
    np.testing.assert_allclose(mine.beta, old["beta"], atol=1e-5)


def test_n1_per_lineage_is_n1_on_whole_blocks():
    rng = np.random.default_rng(0)
    sizes = [3, 5, 4]
    lin_of = np.repeat(np.arange(3), sizes)
    y = rng.random((12, 12)) < 0.3
    k = np.array([[y[np.ix_(lin_of == a, lin_of == b)].sum() for b in range(3)] for a in range(3)])
    c, a, b = lin._additive_counts(k, np.outer(sizes, sizes), 1.0)
    p = 1 / (1 + np.exp(-(c + a[lin_of][:, None] + b[lin_of])))
    # stationary point of the cell-by-cell loss, with the ridge on lineage terms
    r = p - y
    assert abs(r.sum()) < 1e-6
    for terms, axis in ((a, 1), (b, 0)):
        np.testing.assert_allclose(np.bincount(lin_of, r.sum(axis)) + terms, 0, atol=1e-6)


def test_a_fusion_base_never_sees_the_inner_fold(animal):
    """For the fusion fits: wiring of the inner fold must not move the base they start from."""
    s = lin.split(animal.table, animal.cell_fold, 0)
    grid, nm = animal.grid, animal.positions["type"].nm
    out = []
    for table in (animal.table, seed_checks.altered(animal.table, s.inner, "filled", 5)):
        params = gpu.fit_n1(table.dense(s.visible & ~s.inner) >= 5, s.visible & ~s.inner, 1.0)
        base = lin.Additive(1.0, params, params)
        top = lin.fit_on_top(base, True, table, 5, s, grid, nm)
        out.append(lin.as_bytes(*params) + top.bytes())
    assert out[0] == out[1]


def test_every_arm_is_scored(animal):
    out = arms.fit_fold(animal, 0, QUICK, 0, True, 2)
    cells = {False: (animal.cell_fold == 0).sum(),
             True: P.hidden_mask(animal.cell_fold, 0, True).sum()}
    want = {**{a: 2 for a in arms.net.ARMS}, "N1+G": 2, "F": 1, "GEO": 1, "GEO-LIN": 1,
            "N1 one-way": 1, "RICH": 1, "RICH+G": 1}
    assert {a: v.shape for a, v in out["scores"].items()} == {
        a: (k, cells[a in arms.ONE_WAY]) for a, k in want.items()}
    assert set(out["fitted"]) == set(want)
    assert set(arms.fit_fold(animal, 0, QUICK, 0, False, 1)["scores"]) == {"F", "GEO", "G", "MEAN"}


def test_leakage_control(animal):
    found = seed_checks.leakage(animal, 0, QUICK)
    assert len(found["arms"]) == 14      # the 13 of section 5, S included, and N1 one-way


@pytest.mark.parametrize("arm", ["network", "linear"])
def test_leakage_control_can_fail(animal, monkeypatch, arm):
    """With training cells that include the hidden fold the control must fire."""
    if arm == "network":
        monkeypatch.setattr(lin.Split, "fit_on",
                            property(lambda s: (s.visible | s.hidden) & s.scored & ~s.inner))
    else:
        old = lin.split

        def broken(*args, **kwargs):
            s = old(*args, **kwargs)
            s.visible = s.visible | s.hidden
            return s
        monkeypatch.setattr(lin, "split", broken)
    with pytest.raises(AssertionError, match="leaks"):
        seed_checks.leakage(animal, 0, QUICK)


def test_seal_and_degrees(animal, monkeypatch):
    assert seed_checks.sealed_cells_refused(animal)["moved_above"] >= 0.9
    monkeypatch.setattr(type(animal.table), "_check", lambda *_: None)
    with pytest.raises(AssertionError, match="served"):
        seed_checks.sealed_cells_refused(animal)


def test_rewired_fold(animal):
    tables, _ = arms.rewired_tables(animal, 0, 2)
    fits = arms.fit_rewired_fold(animal, tables, 0, QUICK, 0)
    q = arms.score_rewired_fold(animal, tables, 0, fits)["all"]
    # both arms of a rewired world are fitted on that world and scored against its own edges
    s = lin.split(tables[1], animal.cell_fold, 0)
    f, cells = lin.fit_f(tables[1], 5, s), lin.flat(s.hidden)
    y = lin.edges(tables[1], s.hidden, 5)
    assert fits[2][1].bytes() == f.bytes() and len(q) == 2
    assert (y != lin.edges(animal.table, s.hidden, 5)).any()
    assert q[1] == pytest.approx(
        metrics.average_precision(arms.net.predict(fits[0], fits[1], cells)[1], y)
        - metrics.average_precision(f.logit(cells, animal.grid.n), y))


def test_carry_uses_the_source_positions_only(tiny_world):
    (a, b), _, _ = tiny_world
    choices = [{"decay": 1e-4, "epoch": 2}, {"decay": 1e-3, "epoch": 2}, {"decay": 1e-3, "epoch": 1},
               {"decay": 1e-4, "epoch": 2}]
    one = arms.carry(a, b, choices, QUICK, 0, 2)
    assert one["decay"] == 1e-3 and one["epoch"] == 2             # a tie: the larger decay
    b.positions = None
    assert arms.carry(a, b, choices, QUICK, 0, 2) == one
    same = arms.carry(a, a, choices, QUICK, 0, 1)
    assert same["AP"]["all"]["T"]["mean"] == pytest.approx(1.0)   # its own table, its own edges
