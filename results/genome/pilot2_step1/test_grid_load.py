import hashlib

import numpy as np
import pytest

import grid as G
import load
from run import DEFAULT_DATA


def neurons(rows):
    """rows: (id, type, lineage, side)."""
    ids, types, lineages, sides = zip(*rows)
    n = len(rows)
    return {"id": np.array(ids), "type": np.array(types, object),
            "lineage": np.array(lineages, object), "side": np.array(sides, object),
            "dimorphism": np.array(["isomorphic"] * n, object),
            "nt": np.array(["gaba"] * n, object), "soma": np.zeros((n, 3))}


def lineage_pair(sealed):
    """Two lineage names whose mutual unit is / is not sealed, each with a dev self-unit."""
    names = [f"L{i}" for i in range(400)]
    dev = [n for n in names if G.fold_of(n, n) in G.DEV_FOLDS]
    for a in dev:
        for b in dev:
            if a != b and (G.fold_of(a, b) in G.SEALED_FOLDS) == sealed:
                return a, b
    raise AssertionError("no such pair")


def test_fold_rule():
    want = int(hashlib.sha256(b"pilot2-step1|A|B").hexdigest(), 16) % 10
    assert G.fold_of("A", "B") == G.fold_of("B", "A") == want


def test_label_share_and_baskets():
    rows = [(k, "t80", "X" if k < 4 else "Y", "L") for k in range(5)]
    rows += [(10 + k, "t75", "X" if k < 3 else "", "L") for k in range(4)]
    rows += [(20, "prim", "putative_primary", "L"), (21, "none", "", "R"),
             (22, "a,b", "Y", "R"), (23, "only_fw", "Y", "R")]
    fw = neurons(rows)
    male = neurons([r for r in rows if r[1] != "only_fw"])
    g = G.build_grid(fw, male)
    assert g.types == ["a,b", "none", "prim", "t75", "t80"]
    assert [g.lineages[i] if i >= 0 else None for i in g.type_lin] == ["Y", None, None, None, "X"]
    assert g.cell_fold[1].tolist() == [-1] * 5


@pytest.fixture
def sealed_world():
    a, b = lineage_pair(sealed=True)
    # type u is unscored (half and half), so its cells are never sealed as cells; its neuron of
    # lineage a still forms a sealed unit with lineage b.
    table = neurons([(1, "ta", a, "L"), (2, "tb", b, "R"), (3, "u", a, "L"), (4, "u", "", "R")])
    g = G.build_grid(table, table)
    pre = np.array([1, 2, 1, 3, 4, 1, 1, 99])
    post = np.array([2, 1, 1, 2, 2, 1, 3, 1])
    weight = np.array([50, 60, 7, 40, 9, 1, 8, 5])
    return g, table, (pre, post, weight)


def test_seal_drops_sealed_data_and_refuses_requests(sealed_world):
    g, table, batch = sealed_world
    ta, tb, u = (g.types.index(x) for x in ("ta", "tb", "u"))
    for animal in ("flywire", "male"):
        conn = load.aggregate(g, table, [batch])
        assert sorted(zip(conn.pre.tolist(), conn.post.tolist(), conn.weight.tolist())) == [
            (0, 0, 8), (0, 2, 8), (3, 1, 9)]          # 1->2, 2->1, 3->2 never kept; rows summed
        for side in (None, "L", "R"):
            t = conn.types(side)
            assert t.sealed[ta, tb] and t.sealed[tb, ta]
            assert t.dense(~t.sealed)[u, tb] == (0 if side == "L" else 9)
            bad = np.zeros_like(t.sealed)
            bad[ta, tb] = True
            for request in (t.dense, t.cells):
                with pytest.raises(load.SealError):
                    request(bad)
                with pytest.raises(load.SealError):
                    request(np.ones_like(t.sealed))
        edges, synapses, sizes = conn.lineage(5)
        assert sizes.tolist() == [2, 1]
        for t in (edges, synapses):
            assert t.sealed.sum() == 2 and t.dense(~t.sealed).sum() == (2 if t is edges else 16)
            with pytest.raises(load.SealError):
                t.cells(np.ones((2, 2), bool))


def test_unsealed_world_keeps_the_same_pairs():
    """The broken case of the test above: with an unsealed unit nothing may be dropped."""
    a, b = lineage_pair(sealed=False)
    table = neurons([(1, "ta", a, "L"), (2, "tb", b, "R")])
    g = G.build_grid(table, table)
    t = load.aggregate(g, table, [(np.array([1]), np.array([2]), np.array([50]))]).types()
    assert t.cells(np.ones((2, 2), bool)).sum() == 50 and not t.sealed.any()


def test_male_threshold_matches_density_and_ties_go_up():
    none = np.zeros((1, 10), bool)
    cells = ~none
    fw = load.Sealed(np.array([[5, 9, 0, 0, 0, 0, 0, 0, 1, 4]]), none)       # two edges
    male = load.Sealed(np.array([[12, 11, 8, 7, 3, 0, 0, 0, 0, 0]]), none)
    assert load.male_threshold(fw, male, cells) == 11        # 9, 10, 11 give two: the largest
    fw1 = load.Sealed(np.array([[5, 0, 0, 0, 0, 0, 0, 0, 0, 0]]), none)
    assert load.male_threshold(fw1, male, cells) == 12


@pytest.mark.skipif(not all((DEFAULT_DATA / p).is_file() for p in G.ANNOTATION_FILES.values()),
                    reason="annotation tables absent")
def test_annotation_counts_of_the_plan():
    pytest.importorskip("pandas")
    pytest.importorskip("pyarrow")
    fw = G.read_flywire(DEFAULT_DATA / G.ANNOTATION_FILES["flywire"])
    male = G.read_male(DEFAULT_DATA / G.ANNOTATION_FILES["male"])
    assert G.build_grid(fw, male).counts() == {
        "types": 5593, "scored_types": 4112, "lineages": 168, "units": 14196,
        "dimorphic_scored": 48}
