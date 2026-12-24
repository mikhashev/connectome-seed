"""Annotations -> type grid, hemilineage labels, scored set, sealed-fold assignment (plan sections 4-5).

Only annotation tables are read here; no connection data.

A "neuron table" is a dict of equal-length arrays: id (int64), type (str, "" if none),
lineage (str, "" if none), side ("L", "R" or ""), dimorphism (str), nt (str, "" if none),
soma (n x 3, nanometres, NaN if none). It holds central-brain neurons only.
"""
import hashlib
import re
from collections import Counter
from dataclasses import dataclass

import numpy as np

SALT = "pilot2-step1"
N_FOLDS = 10
DEV_FOLDS = tuple(range(8))
SEALED_FOLDS = (8, 9)
LABEL_SHARE = 0.8
UNSCORED_LABELS = frozenset({"", "putative_primary", "primary", "no_lineage"})
DIMORPHIC = frozenset({"sexually dimorphic", "potentially sexually dimorphic"})
# Clarification: "CB#### names" includes suffixed (CB0958a, CB1394_a) and comma-joined forms.
CB_NAME = re.compile(r"CB\d{4}_?[a-z]*(,\s*CB\d{4}_?[a-z]*)*")

# Voxel sizes in nm, to put soma positions of both banks into nanometres.
FLYWIRE_VOXEL = (4.0, 4.0, 40.0)
MALE_VOXEL = (8.0, 8.0, 8.0)

ANNOTATION_FILES = {
    "flywire": "FlyWire/Supplemental_file1_neuron_annotations.tsv",
    "male": "Janelia/body-annotations-male-cns-v1.0-minconf-0.5.feather",
}


def fold_of(a, b):
    """Fold of the unordered hemilineage pair."""
    a, b = sorted((a, b))
    return int(hashlib.sha256(f"{SALT}|{a}|{b}".encode("utf-8")).hexdigest(), 16) % N_FOLDS


@dataclass
class Grid:
    types: list                 # shared type names, code-point order
    lineages: list              # scored hemilineages, code-point order
    type_lin: np.ndarray        # lineage index per type, -1 = not scored
    unit_fold: np.ndarray       # L x L fold of each hemilineage pair
    dimorphic: np.ndarray       # bool per type
    is_cb: np.ndarray           # bool per type
    nt: np.ndarray              # neurotransmitter code per type (FlyWire majority)
    n_nt: int
    soma: dict                  # animal -> n x 3 type centroids (nm, NaN if none)

    @property
    def n(self):
        return len(self.types)

    @property
    def cell_fold(self):
        """n x n int8: fold of each cell; -1 for cells with an unscored type."""
        lin = self.type_lin
        scored = lin >= 0
        safe = np.where(scored, lin, 0)
        out = self.unit_fold[safe[:, None], safe[None, :]].astype(np.int8)
        out[~scored, :] = -1
        out[:, ~scored] = -1
        return out

    def counts(self):
        scored = self.type_lin >= 0
        L = len(self.lineages)
        return {"types": self.n, "scored_types": int(scored.sum()), "lineages": L,
                "units": L * (L + 1) // 2,
                "dimorphic_scored": int((scored & self.dimorphic).sum())}


def _unit_folds(lineages):
    out = np.zeros((len(lineages), len(lineages)), dtype=np.int8)
    for i, a in enumerate(lineages):
        for j in range(i, len(lineages)):
            out[i, j] = out[j, i] = fold_of(a, lineages[j])
    return out


def _by_type(neurons, types):
    index = {t: i for i, t in enumerate(types)}
    members = [[] for _ in types]
    for k, t in enumerate(neurons["type"]):
        i = index.get(t)
        if i is not None:
            members[i].append(k)
    return members


def build_grid(flywire, male):
    """Grid from the two central-brain neuron tables."""
    types = sorted((set(flywire["type"]) & set(male["type"])) - {""})
    fw_members = _by_type(flywire, types)
    male_members = _by_type(male, types)

    labels = []
    for members in fw_members:
        top, count = Counter(flywire["lineage"][k] for k in members).most_common(1)[0]
        ok = top not in UNSCORED_LABELS and count >= LABEL_SHARE * len(members)
        labels.append(top if ok else "")
    lineages = sorted(set(labels) - {""})
    lin_index = {name: i for i, name in enumerate(lineages)}
    type_lin = np.array([lin_index.get(x, -1) for x in labels], dtype=np.int64)

    dimorphic = np.array([
        any(flywire["dimorphism"][k] in DIMORPHIC for k in f)
        or any(male["dimorphism"][k] in DIMORPHIC for k in m)
        for f, m in zip(fw_members, male_members)])

    nt_names = []
    for members in fw_members:
        votes = Counter(flywire["nt"][k] for k in members if flywire["nt"][k])
        nt_names.append(min(votes, key=lambda x: (-votes[x], x)) if votes else "unknown")
    nt_values = sorted(set(nt_names))
    nt = np.array([nt_values.index(x) for x in nt_names], dtype=np.int64)

    soma = {}
    for animal, table, members in (("flywire", flywire, fw_members), ("male", male, male_members)):
        out = np.full((len(types), 3), np.nan)
        for i, ks in enumerate(members):
            xyz = table["soma"][ks]
            xyz = xyz[np.isfinite(xyz).all(axis=1)]
            if len(xyz):
                out[i] = xyz.mean(axis=0)
        soma[animal] = out

    return Grid(types=types, lineages=lineages, type_lin=type_lin, unit_fold=_unit_folds(lineages),
                dimorphic=dimorphic, is_cb=np.array([bool(CB_NAME.fullmatch(t)) for t in types]),
                nt=nt, n_nt=len(nt_values), soma=soma)


def _text(series):
    return np.array(series.fillna("").astype(str).tolist(), dtype=object)


def read_flywire(path):
    """Central-brain neuron table from the FlyWire annotation TSV (needs pandas)."""
    import pandas as pd
    d = pd.read_csv(path, sep="\t", low_memory=False)
    d = d[d["super_class"] == "central"]
    return {
        "id": d["root_id"].to_numpy(np.int64),
        "type": _text(d["cell_type"]),
        "lineage": _text(d["ito_lee_hemilineage"]),
        "side": _text(d["side"].map({"left": "L", "right": "R"})),
        "dimorphism": _text(d["dimorphism"]),
        "nt": _text(d["top_nt"]),
        "soma": d[["soma_x", "soma_y", "soma_z"]].to_numpy(float) * np.array(FLYWIRE_VOXEL),
    }


def read_male(path):
    """Central-brain neuron table from the male-cns annotation feather (needs pandas, pyarrow)."""
    import pandas as pd
    d = pd.read_feather(path)
    d = d[d["superclass"] == "cb_intrinsic"]
    soma = np.full((len(d), 3), np.nan)
    for i, v in enumerate(d["somaLocation"]):
        if v is not None and np.ndim(v) == 1 and len(v) == 3:
            soma[i] = v
    return {
        "id": d["bodyId"].to_numpy(np.int64),
        "type": _text(d["flywireType"]),
        "lineage": _text(d["itoleeHl"]),
        "side": _text(d["somaSide"].map({"L": "L", "R": "R"})),
        "dimorphism": _text(d["dimorphism"]),
        "nt": np.full(len(d), "", dtype=object),
        "soma": soma * np.array(MALE_VOXEL),
    }
