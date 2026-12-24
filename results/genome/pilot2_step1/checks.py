"""Controls 3, 4 and 5 of plan section 7 on one synthetic pair: leakage, seal, rewiring.

Run on a pair with all 168 hemilineages by `run.py controls`, and on a tiny pair by the tests.
Each function raises AssertionError on a failure and returns what it measured.
"""
import numpy as np

import load
import pipeline as P
from grid import SEALED_FOLDS
from rewire import rewire


def _bytes(fit):
    """lambda and every parameter of one fit."""
    parts = [[fit["floor"]["lambda"]], fit["beta"]]
    for c, a, b in fit["floor"]["params_all"].values():
        parts += [[c], a, b]
    return b"".join(np.asarray(p, float).tobytes() for p in parts)


def _altered(target, mask, kind, threshold):
    values = target.dense(~target.sealed)
    new = {"emptied": 0, "filled": 1000, "inverted": np.where(values >= threshold, 0, 1000)}[kind]
    return load.Sealed(np.where(mask, new, values).astype(values.dtype), target.sealed)


def leakage(grid, target, threshold, source, centroids, fold):
    """Control 3, at a fixed threshold. RICH is tested on its own hidden set (one direction)."""
    cell_fold = grid.cell_fold
    arms = {
        "F and C": (P.hidden_mask(cell_fold, fold),
                    lambda t: _bytes(P.fit_fold(t, threshold, source, cell_fold, fold))),
        "RICH": (P.hidden_mask(cell_fold, fold, upper=True),
                 lambda t: _bytes(P.fit_rich(t, threshold, cell_fold, fold, centroids, grid.nt,
                                             grid.n_nt))),
    }
    visible = P.hidden_mask(cell_fold, (fold + 3) % 8)
    for name, (hidden, fit) in arms.items():
        y = target.cells(hidden) >= threshold
        assert y.any() and not y.all(), f"{name}: the hidden fold cannot show a leak"
        base = fit(target)
        for kind in ("emptied", "filled", "inverted"):
            assert fit(_altered(target, hidden, kind, threshold)) == base, f"{name}: {kind} leaks"
        # the check itself must be able to fail
        assert fit(_altered(target, visible, "inverted", threshold)) != base, f"{name}: blind"
    return {"fold": fold, "arms": list(arms)}


def seal(grid, connections):
    """Control 4: every table of one animal refuses its sealed cells."""
    edges, synapses, _ = connections.lineage(1)
    tables = {"types": connections.types(), "left": connections.types("L"),
              "right": connections.types("R"), "lineage edges": edges, "lineage synapses": synapses}
    sealed_types = np.isin(grid.cell_fold, SEALED_FOLDS)
    for name, table in tables.items():
        expected = sealed_types if table.sealed.shape == sealed_types.shape else np.isin(
            grid.unit_fold, SEALED_FOLDS)
        assert expected.any() and table.sealed[expected].all(), f"{name}: a sealed cell is open"
        for read in (table.dense, table.cells):
            try:
                read(expected)
            except load.SealError:
                continue
            raise AssertionError(f"{name}: a sealed request was served")
    return {"tables": list(tables)}


def rewiring(grid, source, threshold, seed):
    """Control 5: exact degrees in both weight classes; `rewire` itself enforces the 90 %."""
    allowed = (grid.cell_fold >= 0) & ~source.sealed
    before = source.dense(allowed)
    after, moved = rewire(before, allowed, threshold, np.random.default_rng(seed))
    assert not after[~allowed].any(), "an edge landed outside the unsealed scored cells"
    for name, members in (("above", lambda w: w >= threshold),
                          ("below", lambda w: (w > 0) & (w < threshold))):
        for axis in (0, 1):
            assert (members(before).sum(axis) == members(after).sum(axis)).all(), f"{name} degrees"
    return moved


def run_all(grid, flywire, male, male_threshold):
    """All three, both directions; `flywire` and `male` are load.Connections."""
    animals = {"flywire": (flywire, P.FLYWIRE_THRESHOLD), "male": (male, male_threshold)}
    tables = {a: c.types() for a, (c, _) in animals.items()}
    out = {}
    for s, t in (("flywire", "male"), ("male", "flywire")):
        out[f"{s}_to_{t}"] = {
            "leakage": leakage(grid, tables[t], animals[t][1], tables[s], grid.soma[t], 0),
            "seal": seal(grid, animals[t][0]),
            "rewiring": rewiring(grid, tables[s], animals[s][1], 0)}
    return out
