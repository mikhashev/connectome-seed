import numpy as np
import pytest

import arms
import gpu
import metrics
import reading
import seed_run
import study
import worlds
from conftest import QUICK, TINY_DENSITY


def test_p_value_needs_19():
    assert reading.p_value(0.5, [0.1] * 19) == 0.05 <= reading.P_SEED
    one = reading.p_value(0.5, [0.1] * 18 + [0.5])
    assert one == 0.10 and not one > reading.P_NO_SEED
    assert reading.p_value(0.5, [0.1] * 17 + [0.6] * 2) > reading.P_NO_SEED
    for n in (18, 20, 99):
        with pytest.raises(ValueError):
            reading.p_value(0.5, [0.1] * n)


GOOD = {"p": 0.05, "Q": (0.07, 0.2), "G-GEO": (0.01, 0.1), "G-MEAN": (0.01, 0.1)}


@pytest.mark.parametrize("change, outcome, label", [
    ({}, "SEED", "with position inside lineages"),
    ({"G-MEAN": (0.0, 0.1)}, "SEED", "between lineages only"),
    ({"p": 0.15}, "NO SEED, no rule", None),
    ({"Q": (0.01, 0.0699)}, "NO SEED, no rule", None),
    ({"Q": (0.01, 0.0699), "G-GEO": (-0.2, -0.1)}, "NO SEED, no rule", None),
    ({"G-GEO": (-0.1, 0.0)}, "NO SEED, below degrees", None),
    ({"p": 0.10}, "UNCLEAR", None),
    ({"Q": (0.0699, 0.2)}, "UNCLEAR", None),
    ({"G-GEO": (0.0, 0.1)}, "UNCLEAR", None),
])
def test_reading_rule(change, outcome, label):
    for order in (1, -1):                                        # either animal may fail
        pair = [GOOD, {**GOOD, **change}][::order]
        got = reading.reading_rule(dict(zip(("flywire", "male"), pair)))
        assert (got[0], got[2]) == (outcome, label) and bool(got[1]) == (outcome != "SEED")


def test_rule_refuses_bad_numbers():
    for change in ({"p": np.nan}, {"Q": (0.2, 0.1)}, {"G-GEO": (np.nan, 1)}):
        with pytest.raises(ValueError):
            reading.reading_rule({"a": GOOD, "b": {**GOOD, **change}})
    with pytest.raises(ValueError):
        reading.reading_rule({"a": GOOD})


def test_draws_are_those_of_step_1_and_starts_are_not_averaged(tiny_labels, device):
    """One start each: the interval of Q is Step 1's. Two starts: the mean of two APs."""
    grid = tiny_labels[0]
    rng = np.random.default_rng(0)
    mult = metrics.bootstrap_draws(len(grid.lineages), 30, rng)
    folds, plain = [], []
    for f in range(8):
        cells = np.flatnonzero(grid.cell_fold == f)
        y = rng.random(len(cells)) < 0.2
        g, base = rng.standard_normal((2, len(cells))) + y, rng.standard_normal((1, len(cells)))
        folds.append({"scores": {"G": g, "F": base},
                      "both": {"cells": cells, "y": y, "keep": arms.keep_masks(grid, cells)}})
        rows, cols = np.divmod(cells, grid.n)
        plain.append([(y, base[0], s, grid.type_lin[rows], grid.type_lin[cols]) for s in g])
    out = reading.score_animal(grid, folds, mult)["all"]
    draws = np.mean([metrics.bootstrap_r([p[i] for p in plain], mult) for i in (0, 1)], axis=0)
    np.testing.assert_allclose(out["differences"]["Q"]["interval"], metrics.interval(draws)[:2],
                               atol=1e-9)
    per_start = [np.mean([metrics.average_precision(p[i][2], p[i][0]) for p in plain])
                 for i in (0, 1)]
    np.testing.assert_allclose(out["AP"]["G"]["starts"], per_start)
    assert out["AP"]["G"]["mean"] == pytest.approx(np.mean(per_start))


def test_whole_study_on_a_tiny_world(tiny_world):
    animals, _, true = tiny_world
    saved = []
    out = study.study(animals, QUICK, n_boot=20, starts=2, save=lambda r: saved.append(sorted(r)),
                      log=lambda _: None)
    assert out["reading"]["no_dimorphic"]["outcome"] in (
        "SEED", "NO SEED, no rule", "NO SEED, below degrees", "UNCLEAR")
    for v in out["animals"].values():
        t = v["tables"]["no_dimorphic"]
        assert set(t["differences"]) == set(reading.DIFFERENCES)
        assert len(t["Q(S)"]) == 19 and v["moved_above_min"] >= 0.9
        assert t["differences"]["Q"]["value"] == pytest.approx(
            t["AP"]["G"]["mean"] - t["AP"]["F"]["mean"])
    assert set(out["carry"]) == {"flywire_to_male", "male_to_flywire"}
    assert "reading" in saved[2] and "carry" not in saved[2]     # the outcome is saved first
    assert all(true[a.name]["Q*"] > 0 for a in animals)


@pytest.mark.parametrize("kind", worlds.KINDS)
def test_worlds_hold_the_seal_and_the_density(tiny_labels, device, kind, monkeypatch):
    monkeypatch.setattr(worlds.synth, "DENSITY", TINY_DENSITY)
    grid, centroids, _ = tiny_labels
    animals, truth, true = worlds.make_world(kind, grid, centroids, 0, divisor=1, noise=0.5)
    assert ("position_gain" in true["male"]) == (kind in worlds.PLANTED)
    for a in animals:
        assert a.grid.n == 140 and a.table.sealed.any()
        assert np.isfinite(truth[a.name]).all()
    a = animals[0]
    if kind == "lineages":                          # one density per ordered pair of lineages
        lin = a.grid.type_lin
        block = truth["flywire"][np.ix_(lin == 1, lin == 2)]
        assert np.ptp(block) < 1e-5


def test_noise_is_found_for_a_target(tiny_world):
    animals, truth, true = tiny_world
    a = animals[0]
    shake = np.random.default_rng(0).logistic(size=truth[a.name].shape)

    def wired(noise):
        w = worlds.synth._weights(truth[a.name] + noise * shake, TINY_DENSITY[a.name],
                                  np.random.default_rng(1))
        return a.with_table(type(a.table)(w, a.table.sealed))

    noise = worlds._find_noise(wired, truth[a.name], 0.2)
    assert abs(worlds.true_gain(wired(noise), truth[a.name])["Q*"] - 0.2) <= worlds.TOLERANCE
    with pytest.raises(worlds.NoWorld):
        worlds._find_noise(wired, truth[a.name], 1.0)


def test_a_refused_rule_is_drawn_anew_and_counted(tiny_labels, monkeypatch):
    grid, centroids, _ = tiny_labels
    answers = [worlds.NoWorld("no"), (["animals"], {}, {"flywire": 1})]

    def draw(*_):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(worlds, "_one_draw", draw)
    assert worlds.make_world("clear", grid, centroids, 0)[2] == {"flywire": 1, "refused": ["no"]}
    monkeypatch.setattr(worlds, "_one_draw", lambda *_: _refuse())
    with pytest.raises(worlds.NoWorld, match="30 rules refused"):
        worlds.make_world("clear", grid, centroids, 0)


def _refuse():
    raise worlds.NoWorld("no")


def record(outcome, label=None, geo=0.1, gap=(-0.1, 0.1), value=-0.05):
    t = {"AP": {"GEO": {"mean": geo}, "F": {"mean": 0.05}},
         "differences": {"Q": {"value": 0.1}, "G-GEO": {"value": value, "interval": list(gap)}}}
    return {"reading": {"no_dimorphic": {"outcome": outcome, "label": label}},
            "animals": {a: {"tables": {"no_dimorphic": t}} for a in ("flywire", "male")},
            "true": {a: {"Q*": 0.2, "position_gain": 0.06} for a in ("flywire", "male")}}


def test_pass_rules_of_the_controls():
    inside, between = "with position inside lineages", "between lineages only"
    good = {"clear": record("SEED", inside), "middle": record("SEED", between),
            "near": record("UNCLEAR"), "lineages": record("SEED", between),
            "degrees": record("NO SEED, below degrees"), "distance": record("UNCLEAR")}
    bad = {"clear": record("SEED", between), "middle": record("UNCLEAR"),
           "near": record("NO SEED, no rule"), "lineages": record("SEED", inside),
           "degrees": record("UNCLEAR"), "distance": record("UNCLEAR", gap=(0.01, 0.1))}
    for kind in worlds.KINDS:
        assert worlds.check_world(kind, [good[kind]] * 5)[0], kind
        assert not worlds.check_world(kind, [good[kind]] * 4 + [bad[kind]])[0], kind
        with pytest.raises(ValueError):
            worlds.check_world(kind, [good[kind]] * 4)
    above = record("UNCLEAR", value=0.01)                      # a small chance excess in one world
    assert worlds.check_world("distance", [good["distance"]] * 4 + [above])[0]
    assert not worlds.check_world("distance", [good["distance"]] * 3 + [above] * 2)[0]
    assert not worlds.check_world("distance", [good["distance"]] * 4 + [record("UNCLEAR", geo=0.01)])[0]


def test_real_data_and_controls_are_refused(monkeypatch, tmp_path):
    def touched(*_):
        raise AssertionError("data was touched")

    monkeypatch.setattr(seed_run, "labels", touched)
    monkeypatch.setattr(seed_run.step1, "pin", lambda: 0)
    monkeypatch.setattr(seed_run.step1, "limit_threads", lambda: None)
    monkeypatch.setattr(gpu, "DEVICE", "cpu")
    run = [*("--data-root", str(tmp_path)), "--device", "cpu"]
    monkeypatch.setattr(seed_run, "SETTLED", False)
    for argv in (["real", *run], ["real", "--allow-real-data", *run], ["controls", *run],
                 ["world", "--kind", "clear", "--noise", "1", "--seed", "4", *run]):
        with pytest.raises(SystemExit, match="REFUSED"):
            seed_run.main(argv)
    monkeypatch.setattr(seed_run, "SETTLED", True)
    with pytest.raises(SystemExit, match="REFUSED"):
        seed_run.main(["real", *run])                           # the flag is still needed
    with pytest.raises(AssertionError, match="touched"):
        seed_run.main(["real", "--allow-real-data", *run])


def test_a_world_must_pass_every_rewiring_of_the_study(tiny_world, monkeypatch):
    """A world was once accepted on a single rewiring, and one of the study's 19 then moved 89.8 %."""
    animals, _, _ = tiny_world
    asked = []

    def rewired(animal, seed, count):
        asked.append((animal.name, seed, count))
        return [], []

    monkeypatch.setattr(arms, "rewired_tables", rewired)
    monkeypatch.setattr(worlds, "_find_noise", lambda *_: 0.8)
    monkeypatch.setattr(worlds, "MIN_PLACE", -1.0)
    grid = animals[0].grid
    place = {a.name: a.positions["type"].nm for a in animals}
    worlds.make_world("clear", grid, place, 1, divisor=1)
    assert asked == [("flywire", 1, 19), ("male", 1, 19)]


def test_both_animals_are_rewired_before_anything_is_fitted(tiny_world, monkeypatch):
    animals, _, _ = tiny_world
    old = arms.rewired_tables

    def rewired(animal, *rest):
        if animal.name == "male":
            raise worlds.RewireError("male")
        return old(animal, *rest)

    def fitted(*_):
        raise AssertionError("an arm was fitted first")

    monkeypatch.setattr(arms, "rewired_tables", rewired)
    monkeypatch.setattr(arms, "fit_fold", fitted)
    with pytest.raises(worlds.RewireError, match="male"):
        study.study(animals, QUICK, n_boot=5, log=lambda _: None)


def test_recipe_is_the_one_the_fixed_rule_chose():
    """Highest mean Q / Q* on the six quarter-size worlds; the names still mean what was compared."""
    import json
    from pathlib import Path

    import seed as net
    import tuning
    found = {}
    for path in sorted((Path(__file__).parent / "tuning").glob("quarter_round_*.json")):
        found.update(json.loads(path.read_text())["variants"])
    assert set(found) == set(tuning.VARIANTS)
    for name, v in found.items():
        assert vars(net.Recipe(**tuning.VARIANTS[name])) == v["recipe"], name
        assert len(v["worlds"]) == len(tuning.WORLDS)
    best = max(found, key=lambda name: found[name]["mean_share"])
    assert vars(net.Recipe()) == found[best]["recipe"]


def test_a_stopped_world_keeps_the_animal_it_finished(monkeypatch, tmp_path):
    """A full-size world was stopped in its second animal, and the first, 53 minutes, was lost."""
    import json

    def stopped(animals, recipe, *, save=None, **_):
        if save:
            save({"animals": {"flywire": "finished"}})
        raise KeyboardInterrupt

    monkeypatch.setattr(seed_run, "labels", lambda _: (None, None, None, None))
    monkeypatch.setattr(seed_run.step1, "pin", lambda: 0)
    monkeypatch.setattr(seed_run.step1, "limit_threads", lambda: None)
    monkeypatch.setattr(seed_run.step1, "watch_memory", lambda _: None)
    monkeypatch.setattr(gpu, "DEVICE", "cpu")
    monkeypatch.setattr(worlds, "make_world", lambda *_: ([], None, {"flywire": "truth"}))
    monkeypatch.setattr(study, "study", stopped)
    with pytest.raises(KeyboardInterrupt):
        seed_run.main(["world", "--kind", "middle", "--device", "cpu", "--out", str(tmp_path)])
    kept = json.loads((tmp_path / "world.json").read_text())
    assert kept["animals"] == {"flywire": "finished"} and kept["true"] == {"flywire": "truth"}
