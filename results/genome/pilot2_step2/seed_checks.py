"""Leakage, repeatability and seal controls of section 8, on every fitted arm of section 5."""
import numpy as np

import arms
import linear as lin
import load

KINDS = ("emptied", "filled", "inverted")


def altered(table, mask, kind, threshold):
    values = table.dense(~table.sealed)
    new = {"emptied": 0, "filled": 1000, "inverted": np.where(values >= threshold, 0, 1000)}[kind]
    return load.Sealed(np.where(mask, new, values).astype(values.dtype), table.sealed)


def _learned(animal, fold, recipe, seed, starts):
    fit = arms.fit_fold(animal, fold, recipe, seed, True, starts)["fitted"]
    _, nets, floors = arms.fit_rewired_fold(animal, [animal.table], fold, recipe, seed)
    return dict(fit, S=nets[0].bytes() + floors[0].bytes())


def leakage(animal, fold, recipe, seed=0, starts=1):
    """Raises AssertionError if two equal runs differ, if a change of the hidden fold reaches any
    learned or chosen number, or if a change of a visible fold does not.

    The arms under the one-direction mask are tested on their own hidden set, the others on the
    whole fold. `S` is the fit of one rewiring on the table as given: what matters is that it does
    not read its own hidden cells.
    """
    both = lin.split(animal.table, animal.cell_fold, fold).hidden
    one_way = lin.split(animal.table, animal.cell_fold, fold, one_way=True).hidden
    visible = animal.cell_fold == (fold + 3) % 8
    for hidden in (both, one_way):
        y = lin.edges(animal.table, hidden, animal.threshold)
        assert y.any() and not y.all(), "the hidden fold cannot show a leak"

    def learned(mask=None, kind=None):
        table = animal.table if mask is None else altered(animal.table, mask, kind, animal.threshold)
        return _learned(animal.with_table(table), fold, recipe, seed, starts)

    base, again = learned(), learned()
    for arm in base:
        assert base[arm] == again[arm], f"{arm}: two equal runs differ"
    for mask, tested in ((both, set(base) - set(arms.ONE_WAY)), (one_way, set(arms.ONE_WAY))):
        for kind in KINDS:
            new = learned(mask, kind)
            for arm in sorted(tested):
                assert new[arm] == base[arm], f"{arm}: {kind} leaks"
    new = learned(visible, "inverted")
    for arm in base:
        assert new[arm] != base[arm], f"{arm}: blind to a visible fold"
    return {"fold": fold, "arms": sorted(base)}


def sealed_cells_refused(animal):
    """Every table an arm is given, the rewired ones included, refuses its sealed cells."""
    sealed = np.isin(animal.cell_fold, arms.SEALED_FOLDS)
    tables, moved = arms.rewired_tables(animal, 0, 1)
    before = animal.table.dense((animal.cell_fold >= 0) & ~animal.table.sealed)
    for table in (animal.table, *tables):
        assert sealed.any() and table.sealed[sealed].all(), "a sealed cell is open"
        for read in (table.dense, table.cells):
            try:
                read(sealed)
            except load.SealError:
                continue
            raise AssertionError("a sealed request was served")
    after = tables[0].dense((animal.cell_fold >= 0) & ~animal.table.sealed)
    for w in (lambda x: x >= animal.threshold, lambda x: (x > 0) & (x < animal.threshold)):
        for axis in (0, 1):
            assert (w(before).sum(axis) == w(after).sum(axis)).all(), "a degree changed"
    return moved[0]
