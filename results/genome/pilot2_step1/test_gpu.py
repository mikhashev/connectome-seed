"""gpu.py against the CPU instrument, on tiny tables. Skipped without CUDA."""
import numpy as np
import pytest

torch = pytest.importorskip("torch")
if not torch.cuda.is_available():
    pytest.skip("no CUDA device", allow_module_level=True)

import checks
import gpu
import metrics
import model
import pipeline as P
import rewire


@pytest.fixture
def cuda():
    P.use_device("cuda")
    yield
    P.use_device("cpu")


@pytest.mark.parametrize("lam", model.LAMBDAS)
def test_n1_agrees(lam):
    rng = np.random.default_rng(0)
    mask = rng.random((60, 80)) < 0.8
    y = rng.random((60, 80)) < 0.1
    for a, b in zip(model.fit_n1(y, mask, lam), gpu.fit_n1(y, mask, lam)):
        np.testing.assert_allclose(a, b, atol=1e-6)


def test_logistic_agrees_and_repeats():
    rng = np.random.default_rng(1)
    x = np.column_stack([np.ones(5000), rng.standard_normal((5000, 2))])
    cat = rng.integers(0, 6, 5000)
    y = rng.random(5000) < 0.2
    for kwargs in ({}, {"cat": cat, "n_cat": 7, "ridge": 1.0}):
        w = gpu.fit_logistic(x, y, **kwargs)
        np.testing.assert_allclose(w, model.fit_logistic(x, y, **kwargs), atol=1e-7)
        assert w.tobytes() == gpu.fit_logistic(x, y, **kwargs).tobytes()


@pytest.mark.parametrize("block", [False, True])
def test_rewire_is_the_same_table(block):
    rng = np.random.default_rng(2)
    allowed = rng.random((120, 120)) < 0.8
    w = np.where((rng.random((120, 120)) < 0.04) & allowed, rng.integers(1, 20, (120, 120)), 0)
    lin = np.repeat(np.arange(3), 40) if block else None
    one, moved_one = rewire.rewire(w, allowed, 5, np.random.default_rng(9), type_lin=lin)
    two, moved_two = gpu.rewire(w, allowed, 5, np.random.default_rng(9), type_lin=lin)
    np.testing.assert_array_equal(one, two)
    assert moved_one == moved_two and (one != w).any()


def test_rewire_gates():
    full = np.full((10, 10), 7)
    with pytest.raises(rewire.RewireError, match="moved"):
        gpu.rewire(full, np.ones((10, 10), bool), 5, np.random.default_rng(0))
    with pytest.raises(rewire.RewireError, match="outside"):
        gpu.rewire(full, np.zeros((10, 10), bool), 5, np.random.default_rng(0))


def test_bootstrap_agrees_with_ties_and_dropped_draws(monkeypatch):
    rng = np.random.default_rng(3)
    folds = [(rng.random(300) < 0.1, rng.integers(0, 20, 300) / 7, rng.standard_normal(300),
              rng.integers(0, 6, 300), rng.integers(0, 6, 300)) for _ in range(3)]
    mult = metrics.bootstrap_draws(6, 50, rng)
    mult[4] = 0                                             # no weight at all: dropped
    monkeypatch.setattr(gpu, "BATCH_CELLS", 2000)
    ours = gpu.bootstrap_r(folds, mult)
    np.testing.assert_allclose(ours, metrics.bootstrap_r(folds, mult), atol=1e-12)
    assert np.isnan(ours[4]) and np.isfinite(ours).sum() > 40


def test_controls_3_to_5_on_the_device(tiny, cuda):
    grid, flywire, male, _ = tiny
    assert set(checks.run_all(grid, flywire, male, 5)) == {"flywire_to_male", "male_to_flywire"}


def test_whole_pipeline_agrees(tiny):
    grid, flywire, male, _ = tiny
    out = {}
    try:
        for device in ("cpu", "cuda"):
            P.use_device(device)
            out[device] = P.analyse(grid, flywire, male, n_rewire=3, n_boot=20,
                                    with_left_right=False, log=lambda _: None)
    finally:
        P.use_device("cpu")
    assert out["cuda"]["device"] == "cuda"
    for name, one in out["cpu"]["directions"].items():
        two = out["cuda"]["directions"][name]
        assert one["lambda"] == two["lambda"]
        for t in P.TABLES:
            a, b = one["tables"][t], two["tables"][t]
            assert a["R"] == pytest.approx(b["R"], abs=1e-7)
            assert a["interval"] == pytest.approx(b["interval"], abs=1e-7)
            for arm in ("S", "S_block"):
                assert a[arm]["R_null"] == pytest.approx(b[arm]["R_null"], abs=1e-7)
                assert a[arm]["moved_above_min"] == b[arm]["moved_above_min"]
    for animal, one in out["cpu"]["RICH"].items():
        assert one["all"] == pytest.approx(out["cuda"]["RICH"][animal]["all"], abs=1e-7)
