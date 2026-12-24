"""The `real` command end to end on fabricated tiny files laid out like the data folder."""
import json

import numpy as np
import pytest

import grid as G
import load
import run


def write_files(root, pair):
    pd = pytest.importorskip("pandas")
    pytest.importorskip("pyarrow")
    for folder in ("FlyWire", "Janelia"):
        (root / folder).mkdir()
    fw, male = pair["flywire"][0], pair["male"][0]
    voxel = fw["soma"] / np.array(G.FLYWIRE_VOXEL)
    pd.DataFrame({
        "root_id": fw["id"], "super_class": "central", "cell_type": fw["type"],
        "ito_lee_hemilineage": fw["lineage"],
        "side": [{"L": "left", "R": "right"}[s] for s in fw["side"]],
        "dimorphism": fw["dimorphism"], "top_nt": fw["nt"],
        "soma_x": voxel[:, 0], "soma_y": voxel[:, 1], "soma_z": voxel[:, 2],
    }).to_csv(root / G.ANNOTATION_FILES["flywire"], sep="\t", index=False)
    pd.DataFrame({
        "bodyId": male["id"], "superclass": "cb_intrinsic", "flywireType": male["type"],
        "itoleeHl": male["lineage"], "somaSide": male["side"], "dimorphism": male["dimorphism"],
        "somaLocation": [list(v) for v in (male["soma"] / 8).astype(np.int64)],
    }).to_feather(root / G.ANNOTATION_FILES["male"])
    for animal, (path, columns) in load.WEIGHT_FILES.items():
        (pre, post, weight), = pair[animal][1]
        pd.DataFrame(dict(zip(columns, (pre, post, weight)))).to_feather(root / path)


def test_real_command_on_fabricated_files(tiny, tmp_path, monkeypatch):
    grid, flywire, male, pair = tiny
    write_files(tmp_path, pair)
    monkeypatch.setattr(run, "pin", lambda: (1 << 28) - 1)
    monkeypatch.setattr(run, "limit_threads", lambda: None)
    out = tmp_path / "out"
    run.main(["real", "--allow-real-data", "--data-root", str(tmp_path), "--out", str(out),
              "--workers", "1", "--device", "cpu", "--skip-left-right"])
    text = (out / "record.json").read_text(encoding="utf-8")
    record = json.loads(text)
    assert record["grid"] == grid.counts() and "left_right" not in record
    assert record["machine"]["workers"] == 1
    assert record["machine"]["affinity_mask"] == "0xfffffff"
    assert len(record["input_sha256"]) == 4 and str(tmp_path.name) not in text
    verdict = record["reading"]["no_dimorphic"]["verdict"]
    assert f"**Verdict: {verdict}**" in (out / "RESULT.md").read_text(encoding="utf-8")
