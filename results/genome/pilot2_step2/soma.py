"""Soma positions of cell types, folded over the midline and quantised (Step 2 plan, sections 3, 4).

Step 1 (`grid.build_grid`) averages a type over both hemispheres, which puts most types near the
midline. Here the left-right coordinate (x in both banks) is first replaced by the distance from
the midline. Nothing but annotation tables is read.
"""
from dataclasses import dataclass

import numpy as np

LEVELS = 256
DISTANCE_UNIT = 1e5                    # nm, i.e. 100 um


@dataclass
class Positions:
    scaled: np.ndarray                 # n x 3 in [-1, 1], quantised; NaN for unscored types
    nm: np.ndarray                     # the same quantised positions in nanometres


def folded(grid, neurons):
    """n x 3 type means in nm: x is the distance from the midline, taken per neuron."""
    xyz = np.array(neurons["soma"], dtype=float)
    located = np.isfinite(xyz).all(axis=1)
    side = neurons["side"]
    left, right = (np.median(xyz[located & (side == s), 0]) for s in ("L", "R"))
    xyz[:, 0] = np.abs(xyz[:, 0] - (left + right) / 2)
    index = {t: i for i, t in enumerate(grid.types)}
    kind = np.array([index.get(t, -1) for t in neurons["type"]], dtype=np.int64)
    keep = located & (kind >= 0)
    count = np.bincount(kind[keep], minlength=grid.n)
    total = np.stack([np.bincount(kind[keep], xyz[keep, k], grid.n) for k in range(3)], axis=1)
    out = np.full((grid.n, 3), np.nan)
    out[count > 0] = total[count > 0] / count[count > 0, None]
    return out


def lineage_means(grid, centroids):
    """Every scored type at the mean position of the scored types of its hemilineage."""
    out = np.full_like(centroids, np.nan)
    for k in range(len(grid.lineages)):
        out[grid.type_lin == k] = centroids[grid.type_lin == k].mean(axis=0)
    return out


def quantise(grid, centroids, values=None):
    """Each axis in LEVELS equal steps between the lowest and highest scored type of `centroids`.

    `values` (default: `centroids`) are what is quantised, so that lineage means use the same steps.
    """
    scored = grid.type_lin >= 0
    values = centroids if values is None else values
    if not (np.isfinite(centroids[scored]).all() and np.isfinite(values[scored]).all()):
        raise ValueError("a scored type has no soma position")
    low, high = centroids[scored].min(axis=0), centroids[scored].max(axis=0)
    level = np.clip(np.floor((values[scored] - low) / (high - low) * LEVELS), 0, LEVELS - 1) + 0.5
    scaled, nm = np.full_like(values, np.nan), np.full_like(values, np.nan)
    scaled[scored] = level * 2 / LEVELS - 1
    nm[scored] = low + level * (high - low) / LEVELS
    return Positions(scaled, nm)


def distance(nm, rows, cols):
    delta = nm[rows] - nm[cols]
    return np.sqrt((delta ** 2).sum(axis=1)) / DISTANCE_UNIT
