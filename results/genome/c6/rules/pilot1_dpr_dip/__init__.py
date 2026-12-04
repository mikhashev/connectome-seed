"""Tier-1 Pilot 1: discrete Dpr/DIP-like molecular adhesion grammar over N1."""
from .dpr_dip_solver import (
    assert_not_sealed_tier2,
    auc_mann_whitney,
    build_tier1_masks,
    fit_bf_baseline,
    fit_dpr_dip,
    fit_n1,
    load_flyvis_bank_grid,
    load_tier2_registry,
    make_synthetic_dpr_dip_world,
    predict_bf_proba,
    predict_n1_proba,
    predict_proba,
    sealed_tier2_cell_set,
)

__all__ = [
    "assert_not_sealed_tier2",
    "auc_mann_whitney",
    "build_tier1_masks",
    "fit_bf_baseline",
    "fit_dpr_dip",
    "fit_n1",
    "load_flyvis_bank_grid",
    "load_tier2_registry",
    "make_synthetic_dpr_dip_world",
    "predict_bf_proba",
    "predict_n1_proba",
    "predict_proba",
    "sealed_tier2_cell_set",
]
