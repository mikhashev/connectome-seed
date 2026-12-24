import numpy as np
import pytest
from scipy.optimize import minimize
from scipy.special import expit

import model as N
from rewire import RewireError, rewire


def n1_gradient(x, y, mask, lam):
    n = mask.shape[0]
    c, a, b = x[0], x[1:1 + n], x[1 + n:]
    r = (expit(c + a[:, None] + b[None, :]) - y) * mask
    return np.concatenate([[r.sum()], r.sum(1) + lam * a, r.sum(0) + lam * b])


@pytest.mark.parametrize("lam", N.LAMBDAS)
def test_n1_is_the_optimum(lam):
    rng = np.random.default_rng(1)
    mask = rng.random((5, 7)) < 0.8
    y = (rng.random((5, 7)) < 0.3).astype(float)
    c, a, b = N.fit_n1(y, mask, lam)
    x = np.concatenate([[c], a, b])
    assert np.abs(n1_gradient(x, y, mask, lam)).max() <= N.GRAD_TOL
    assert np.abs(n1_gradient(x + 0.01, y, mask, lam)).max() > 1e-3   # the check can fail

    def loss(v):
        eta = v[0] + v[1:6][:, None] + v[6:][None, :]
        return (((np.logaddexp(0, eta) - y * eta) * mask).sum()
                + 0.5 * lam * (v[1:] ** 2).sum())

    generic = minimize(loss, np.zeros(13), jac=lambda v: n1_gradient(v, y, mask, lam),
                       method="BFGS", options={"gtol": 1e-8}).x
    np.testing.assert_allclose(x, generic, atol=1e-5)
    np.testing.assert_array_equal(N.fit_n1(np.where(mask, y, 1.0), mask, lam)[1], a)


def test_n1_reports_non_convergence(monkeypatch):
    y = (np.random.default_rng(0).random((6, 6)) < 0.4).astype(float)
    monkeypatch.setattr(N, "MAX_NEWTON", 1)
    with pytest.raises(N.NotConverged):
        N.fit_n1(y, np.ones((6, 6), bool), 0.1)


def test_logistic_with_category_matches_generic_optimum():
    rng = np.random.default_rng(2)
    x = np.column_stack([np.ones(300), rng.standard_normal((300, 2))])
    cat = rng.integers(0, 4, 300)
    y = (rng.random(300) < expit(x[:, 1] - 0.5 * (cat == 1) - 1)).astype(float)
    w = N.fit_logistic(x, y, cat=cat, n_cat=5, ridge=0.7)

    def loss(v):
        eta = x @ v[5:] + v[:5][cat]
        return (np.logaddexp(0, eta) - y * eta).sum() + 0.35 * (v[:5] ** 2).sum()

    generic = minimize(loss, np.zeros(8), method="BFGS", options={"gtol": 1e-7}).x
    np.testing.assert_allclose(w, generic, atol=1e-4)
    assert w[4] == 0                                       # a category with no cell stays at 0
    np.testing.assert_allclose(N.logistic_logit(w, x, cat), x @ w[5:] + w[:5][cat])


def table(seed=0, n=120):
    rng = np.random.default_rng(seed)
    allowed = rng.random((n, n)) < 0.8
    w = np.where((rng.random((n, n)) < 0.04) & allowed, rng.integers(1, 20, (n, n)), 0)
    return w, allowed, rng


def degrees(w, members):
    return members(w).sum(0).tolist(), members(w).sum(1).tolist()


def test_rewire_keeps_degrees_per_class_and_stays_in_bounds():
    w, allowed, rng = table()
    out, moved = rewire(w, allowed, 5, rng)
    for members in (lambda t: t >= 5, lambda t: (t > 0) & (t < 5)):
        assert degrees(out, members) == degrees(w, members)
    assert not out[~allowed].any()
    np.testing.assert_array_equal(np.sort(out, axis=1), np.sort(w, axis=1))  # weights stay
    assert moved["moved_above"] >= 0.9 and moved["moved_below"] >= 0.9
    assert np.mean((out >= 5)[w >= 5]) < 0.4                 # it really is a different table


def test_rewire_block_keeps_lineage_pair_counts():
    w, allowed, rng = table(1)
    lin = np.repeat(np.arange(3), 40)
    out, moved = rewire(w, allowed, 5, rng, type_lin=lin)
    onehot = np.eye(3, dtype=int)[lin]
    for members in (lambda t: t >= 5, lambda t: (t > 0) & (t < 5)):
        np.testing.assert_array_equal(onehot.T @ members(out) @ onehot,
                                      onehot.T @ members(w) @ onehot)
        assert degrees(out, members) == degrees(w, members)
    assert moved["moved_above"] > 0.5 and (out != w).any()
    free, _ = rewire(w, allowed, 5, rng)
    assert (onehot.T @ (free >= 5) @ onehot != onehot.T @ (w >= 5) @ onehot).any()


def test_rewire_gates():
    full = np.full((10, 10), 7)                              # every cell occupied: nothing moves
    with pytest.raises(RewireError, match="moved"):
        rewire(full, np.ones((10, 10), bool), 5, np.random.default_rng(0))
    w, allowed, rng = table()
    with pytest.raises(RewireError, match="outside"):
        rewire(w, np.zeros_like(allowed), 5, rng)
    with pytest.raises(RewireError, match="above"):
        rewire(w, allowed, 100, rng)
