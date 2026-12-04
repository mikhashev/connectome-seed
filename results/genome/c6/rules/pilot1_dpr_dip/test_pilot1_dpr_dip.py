"""CPU verification tests for Tier-1 Pilot 1 (Dpr/DIP molecular adhesion solver)."""
import csv
from pathlib import Path
import sys

from hypothesis import given, settings, strategies as st
import numpy as np
import pytest

PILOT_DIR = Path(__file__).resolve().parent
REPO_ROOT = PILOT_DIR.parents[4]
if str(PILOT_DIR) not in sys.path:
    sys.path.insert(0, str(PILOT_DIR))

import dpr_dip_solver as M  # noqa: E402


def _load_bank_types_and_pairs():
    types_csv = REPO_ROOT / "results" / "genome" / "bank" / "types.csv"
    pairs_csv = REPO_ROOT / "results" / "genome" / "bank" / "type_pairs.csv"
    with open(types_csv, encoding="utf-8") as fh:
        types = {r["type_name"] for r in csv.DictReader(l for l in fh if not l.startswith("#"))}
    with open(pairs_csv, encoding="utf-8") as fh:
        pairs = {(r["src"], r["tar"]) for r in csv.DictReader(l for l in fh if not l.startswith("#"))}
    return types, pairs


def test_tier2_registry_matches_flyvis_bank_and_disjoint_pairs():
    types, present_pairs = _load_bank_types_and_pairs()
    reg = M.load_tier2_registry()
    dev = reg["tier1_dev_blocks_reclassified"]
    sealed = reg["tier2_sealed_blocks"]

    all_blocks = {**dev, **sealed}
    pair_sets = {}
    for name, b in all_blocks.items():
        assert set(b["sources"]).issubset(types), f"{name} unknown source type"
        assert set(b["targets"]).issubset(types), f"{name} unknown target type"
        grid = {(s, t) for s in b["sources"] for t in b["targets"]}
        assert len(grid) == b["n_cells"]
        n_pres = sum(1 for c in grid if c in present_pairs)
        assert n_pres == b["n_present_in_fib25_fib19"]
        assert len(grid) - n_pres == b["n_absent_in_fib25_fib19"]
        pair_sets[name] = grid

    assert len(pair_sets["T2-1"] & pair_sets["Block_A"]) == 0
    assert len(pair_sets["T2-1"] & pair_sets["Block_B"]) == 0
    assert len(pair_sets["T2-2"] & pair_sets["Block_A"]) == 0
    assert len(pair_sets["T2-2"] & pair_sets["Block_B"]) == 0
    assert len(pair_sets["T2-2"] & pair_sets["T2-1"]) == 0


def test_sealed_tier2_refusal():
    reg = M.load_tier2_registry()
    t2_1 = reg["tier2_sealed_blocks"]["T2-1"]
    t2_2 = reg["tier2_sealed_blocks"]["T2-2"]
    blk_a = reg["tier1_dev_blocks_reclassified"]["Block_A"]

    with pytest.raises(ValueError, match="REFUSED"):
        M.assert_not_sealed_tier2([(t2_1["sources"][0], t2_1["targets"][0])])
    with pytest.raises(ValueError, match="REFUSED"):
        M.assert_not_sealed_tier2([(t2_2["sources"][0], t2_2["targets"][0])])

    a_cells = [(s, t) for s in blk_a["sources"] for t in blk_a["targets"]]
    M.assert_not_sealed_tier2(a_cells)


def test_build_tier1_masks_excludes_all_sealed_tier2_on_real_65x65_grid():
    type_names, Y = M.load_flyvis_bank_grid()
    assert len(type_names) == 65
    assert Y.shape == (65, 65)
    assert int(Y.sum()) == 604
    idx = {n: i for i, n in enumerate(type_names)}
    assert Y[idx["Lawf1"], idx["Lawf1"]] == 0.0

    sealed = M.sealed_tier2_cell_set()
    assert len(sealed) == 72 + 56

    for dev_name, expected_dev in (("Block_A", 64), ("Block_B", 40)):
        bundle = M.build_tier1_masks(type_names, dev_name)
        mask_train = bundle["mask_train"]
        assert len(bundle["eval_cells"]) == expected_dev
        assert int(mask_train.sum()) == 65 * 65 - expected_dev - 72 - 56

        tr_s, tr_t = np.nonzero(mask_train)
        train_pairs = {(type_names[i], type_names[j]) for i, j in zip(tr_s, tr_t)}
        assert len(train_pairs & sealed) == 0
        assert len(set(bundle["eval_name_pairs"]) & sealed) == 0

    for bad_name in ("T2-1", "T2-2", "Unknown"):
        with pytest.raises(ValueError, match="REFUSED"):
            M.build_tier1_masks(type_names, bad_name)

    with pytest.raises(ValueError, match="REFUSED"):
        M.fit_dpr_dip(Y, np.ones((65, 65), dtype=bool), K=4, n_restarts=1, type_names=type_names)


_ALL_TYPES = M.load_flyvis_bank_grid()[0]
_SEALED_SET = M.sealed_tier2_cell_set()


@given(
    pairs=st.lists(
        st.tuples(st.sampled_from(_ALL_TYPES), st.sampled_from(_ALL_TYPES)),
        min_size=1,
        max_size=15,
    )
)
@settings(max_examples=80, derandomize=True)
def test_hypothesis_sealed_tier2_guard(pairs):
    intersects = any(p in _SEALED_SET for p in pairs)
    if intersects:
        with pytest.raises(ValueError, match="REFUSED"):
            M.assert_not_sealed_tier2(pairs)
    else:
        M.assert_not_sealed_tier2(pairs)


@pytest.mark.parametrize("K,seed", [(4, 11), (6, 29)])
def test_positive_synthetic_control(K, seed):
    Y, train_mask, block_cells = M.make_synthetic_dpr_dip_world(K=K, signal_w=4.5, seed=seed)
    params = M.fit_dpr_dip(Y, train_mask, K=K, max_tags=1, n_restarts=6, seed=seed)
    y_block = np.array([Y[s, t] for s, t in block_cells])
    auc_model = M.auc_mann_whitney(y_block, M.predict_proba(params, block_cells))
    auc_n1 = M.auc_mann_whitney(y_block, M.predict_n1_proba(params, block_cells))
    assert auc_model >= 0.90, f"Synthetic AUC too low: {auc_model:.4f}"
    assert auc_model - auc_n1 >= 0.15, f"Insufficient gain over N1: {auc_model:.4f} vs {auc_n1:.4f}"


def test_positive_synthetic_control_two_tags():
    Y, train_mask, block_cells = M.make_synthetic_dpr_dip_world(
        K=6, signal_w=4.5, seed=41, tags_per_type=2
    )
    params = M.fit_dpr_dip(Y, train_mask, K=6, max_tags=2, n_restarts=6, seed=41)
    y_block = np.array([Y[s, t] for s, t in block_cells])
    auc_model = M.auc_mann_whitney(y_block, M.predict_proba(params, block_cells))
    auc_n1 = M.auc_mann_whitney(y_block, M.predict_n1_proba(params, block_cells))
    assert auc_model >= 0.90, f"Two-tag synthetic AUC too low: {auc_model:.4f}"
    assert auc_model - auc_n1 >= 0.15, f"Two-tag gain over N1 too low: {auc_model:.4f} vs {auc_n1:.4f}"


def test_zero_leakage_and_bf_baseline():
    Y_true, train_mask, block_cells = M.make_synthetic_dpr_dip_world(K=4, signal_w=4.5, seed=7)

    Y_zero = Y_true.copy()
    Y_zero[~train_mask] = 0.0

    Y_inv = Y_true.copy()
    Y_inv[~train_mask] = 1.0 - Y_true[~train_mask]

    p_true = M.fit_dpr_dip(Y_true, train_mask, K=4, max_tags=1, n_restarts=4, seed=3)
    p_zero = M.fit_dpr_dip(Y_zero, train_mask, K=4, max_tags=1, n_restarts=4, seed=3)
    p_inv = M.fit_dpr_dip(Y_inv, train_mask, K=4, max_tags=1, n_restarts=4, seed=3)

    for other in (p_zero, p_inv):
        assert p_true["c"] == other["c"]
        assert np.array_equal(p_true["a"], other["a"])
        assert np.array_equal(p_true["b"], other["b"])
        assert np.array_equal(p_true["R"], other["R"])
        assert np.array_equal(p_true["L"], other["L"])
        assert np.array_equal(p_true["w"], other["w"])
        assert np.array_equal(M.predict_proba(p_true, block_cells), M.predict_proba(other, block_cells))

    bf_true = M.fit_bf_baseline(Y_true, train_mask, rank=4, n_restarts=2, seed=5)
    bf_inv = M.fit_bf_baseline(Y_inv, train_mask, rank=4, n_restarts=2, seed=5)
    assert np.array_equal(M.predict_bf_proba(bf_true, block_cells), M.predict_bf_proba(bf_inv, block_cells))
