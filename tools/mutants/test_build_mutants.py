"""CPU tests for mass-monotonic mutant generation and compiled flyvis extent=5 verification."""
import json
import os
from pathlib import Path
import subprocess
import sys

from hypothesis import given, settings, strategies as st

MUTANTS_DIR = Path(__file__).resolve().parent
if str(MUTANTS_DIR) not in sys.path:
    sys.path.insert(0, str(MUTANTS_DIR))

import build_mutants as B  # noqa: E402


def test_generates_18_mutants_plus_wt_with_raw_and_lf_hashes_and_gitattributes(tmp_path):
    wt_src = B.default_wt_json()
    wt_sha_before = B.sha256_raw_bytes(wt_src.read_bytes())
    wt_spec = json.loads(wt_src.read_text(encoding="utf-8"))
    wt_edge_map = {(e["src"], e["tar"]): e for e in wt_spec["edges"]}

    out = tmp_path / "mutants"
    manifest = B.build_all(out, wt_src)
    assert manifest["n_mutants"] == 18
    assert manifest["n_total_genotypes"] == 19
    assert manifest["runner_hash_field"] == "sha256_raw"
    assert manifest["target_extent"] == 5
    assert all(e["extent"] == 5 for e in manifest["entries"])
    assert B.verify_manifest_integrity(manifest) is True
    assert ":" not in manifest["source_wt_path"]
    assert "Users" not in manifest["source_wt_path"]
    assert B.sha256_raw_bytes(wt_src.read_bytes()) == wt_sha_before
    assert (out / ".gitattributes").read_bytes() == b"* -text\n"

    filenames = [e["filename"] for e in manifest["entries"]]
    assert len(set(filenames)) == 19

    wt_entry = next(e for e in manifest["entries"] if e["mutant_id"] == "WT")
    assert wt_entry["n_edges"] == len(wt_spec["edges"]) == 605
    assert wt_entry["sha256_raw"] == manifest["source_wt_sha256_raw"]
    assert wt_entry["sha256_lf"] == manifest["source_wt_sha256_lf"]

    by_fam = {fam: {} for fam in B.FAMILIES}
    for entry in manifest["entries"]:
        fpath = out / entry["filename"]
        assert fpath.is_file()
        disk_bytes = fpath.read_bytes()
        assert B.sha256_raw_bytes(disk_bytes) == entry["sha256_raw"]
        assert B.sha256_lf_bytes(disk_bytes) == entry["sha256_lf"]
        assert f"_{entry['sha256_raw'][:16]}.json" in entry["filename"]
        if entry["dose"] == 0:
            continue

        by_fam[entry["family"]][entry["dose"]] = entry
        mut_spec = json.loads(fpath.read_text(encoding="utf-8"))
        mut_map = {(e["src"], e["tar"]): e for e in mut_spec["edges"]}
        targets = {tuple(p) for p in entry["targeted_pairs"]}
        removed = {tuple(p) for p in entry["removed_pairs"]}

        for pair, wt_edge in wt_edge_map.items():
            if pair not in targets:
                assert mut_map[pair] == wt_edge

        for pair in removed:
            assert pair not in mut_map
        for pair in targets - removed:
            assert mut_map[pair] == wt_edge_map[pair]
        assert len(mut_spec["edges"]) == len(wt_spec["edges"]) - len(removed)

    for fam, doses in by_fam.items():
        d1, d2, d3 = doses[1], doses[2], doses[3]
        assert 0.0 < d1["removed_n_syn_mass"] < d2["removed_n_syn_mass"] < d3["removed_n_syn_mass"]
        assert d1["remaining_n_syn_mass"] > d2["remaining_n_syn_mass"] > d3["remaining_n_syn_mass"] == 0.0
        assert d3["n_edges_removed"] == len(B.FAMILIES[fam]["pairs"])


@given(
    fam=st.sampled_from(sorted(B.FAMILIES)),
    pair_doses=st.sampled_from([(0, 1), (1, 2), (2, 3), (0, 2), (0, 3), (1, 3)]),
)
@settings(max_examples=36, derandomize=True)
def test_hypothesis_strict_mass_ladder_and_non_target_invariance(fam, pair_doses):
    wt_spec = json.loads(B.default_wt_json().read_text(encoding="utf-8"))
    d_lo, d_hi = pair_doses
    m_lo, _, met_lo = B.apply_topological_dose(wt_spec, fam, d_lo)
    m_hi, _, met_hi = B.apply_topological_dose(wt_spec, fam, d_hi)
    assert met_lo["removed_n_syn_mass"] < met_hi["removed_n_syn_mass"]
    targets = set(B.FAMILIES[fam]["pairs"])
    map_lo = {(e["src"], e["tar"]): e for e in m_lo["edges"]}
    map_hi = {(e["src"], e["tar"]): e for e in m_hi["edges"]}
    for pair in set(map_lo) | set(map_hi):
        if pair not in targets:
            assert map_lo[pair] == map_hi[pair]


def _probe_script():
    return "\n".join([
        "import json, sys",
        "from pathlib import Path",
        "import h5py, torch",
        "from flyvis.connectome import ConnectomeFromAvgFilters",
        "from flyvis.network.initialization import SynapseCountScaling",
        "from flyvis.utils.config_utils import Namespace",
        "out_dir = Path(sys.argv[1])",
        "manifest = json.loads((out_dir / 'manifest.json').read_text(encoding='utf-8'))",
        "mids = ('WT', 'A1_pos_d1', 'A1_pos_d2', 'A1_pos_d3')",
        "wanted = {e['mutant_id']: e for e in manifest['entries'] if e['mutant_id'] in mids}",
        "targets = {tuple(p) for p in wanted['A1_pos_d3']['targeted_pairs']}",
        "cfg = Namespace(type='SynapseCountScaling', initial_dist='Value', requires_grad=True, scale=0.01, clamp='non_negative', groupby=['source_type', 'target_type'])",
        "stats, dirs = {}, []",
        "for mid in mids:",
        "    c = ConnectomeFromAvgFilters(file=str(out_dir / wanted[mid]['filename']), extent=5, n_syn_fill=1)",
        "    dirs.append(str(c.path))",
        "    with h5py.File(c.path / 'edges' / 'n_syn.h5', 'r') as hf: n_syn = hf['data'][:]",
        "    src = [x.decode() if isinstance(x, bytes) else str(x) for x in c.edges.source_type[:]]",
        "    tar = [x.decode() if isinstance(x, bytes) else str(x) for x in c.edges.target_type[:]]",
        "    tc, ts, ns = 0, 0.0, 0.0",
        "    for s, t, v in zip(src, tar, n_syn):",
        "        if (s, t) in targets: tc += 1; ts += float(v)",
        "        else: ns += float(v)",
        "    raw = SynapseCountScaling(cfg, c).parameter.raw_values",
        "    assert torch.isfinite(raw).all().item()",
        "    stats[mid] = {'n_nodes': len(c.nodes.type[:]), 'total_edges': len(n_syn), 'tgt_count': tc, 'tgt_sum': round(ts, 6), 'non_tgt_sum': round(ns, 6)}",
        "print(json.dumps({'dirs': dirs, 'stats': stats}))",
    ])


def test_compiled_flyvis_extent5_graph_monotonic_mass_no_nan_no_cache_collision(tmp_path):
    mut_dir = tmp_path / "mutants"
    B.build_all(mut_dir)

    fv_root = tmp_path / "fv_root"
    fv_root.mkdir()
    env = dict(os.environ)
    env["FLYVIS_ROOT_DIR"] = str(fv_root)
    env["PYTHONUTF8"] = "1"

    r = subprocess.run(
        [sys.executable, "-c", _probe_script(), str(mut_dir)],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert r.returncode == 0, r.stdout + "\n" + r.stderr
    res = json.loads(r.stdout.strip().splitlines()[-1])

    assert len(set(res["dirs"])) == 4

    wt, d1, d2, d3 = (res["stats"][k] for k in ("WT", "A1_pos_d1", "A1_pos_d2", "A1_pos_d3"))
    assert wt["n_nodes"] == d1["n_nodes"] == d2["n_nodes"] == d3["n_nodes"] == 5759
    assert wt["non_tgt_sum"] == d1["non_tgt_sum"] == d2["non_tgt_sum"] == d3["non_tgt_sum"]

    assert wt["tgt_count"] > d1["tgt_count"] > d2["tgt_count"] > d3["tgt_count"] == 0
    assert wt["tgt_sum"] > d1["tgt_sum"] > d2["tgt_sum"] > d3["tgt_sum"] == 0.0
    assert d3["total_edges"] == wt["total_edges"] - wt["tgt_count"]


def test_committed_manifest_integrity_and_portable_source_wt_path():
    repo_manifest = MUTANTS_DIR.parents[1] / "results" / "genome" / "mutants" / "manifest.json"
    assert repo_manifest.is_file(), f"Missing pinned mutant manifest: {repo_manifest}"
    manifest = json.loads(repo_manifest.read_text(encoding="utf-8"))
    assert manifest["n_mutants"] == 18
    assert manifest["n_total_genotypes"] == 19
    assert manifest["target_extent"] == 5
    assert all(e["extent"] == 5 for e in manifest["entries"])
    assert B.verify_manifest_integrity(manifest) is True
    assert ":" not in manifest["source_wt_path"]
    assert "Users" not in manifest["source_wt_path"]


def test_exact_tied_spearman_permutation_matches_naive_enumeration_and_wave_summary():
    import itertools
    import mutant_stats as ms
    from scipy.stats import spearmanr

    # Verify exact partition p against brute-force enumeration on N=6 (3 doses x 2 reps -> 90 partitions)
    doses6 = [0, 0, 1, 1, 2, 2]
    vals6 = [1.0, 2.5, 2.0, 4.0, 5.0, 6.0]
    res6 = ms.exact_tied_spearman_permutation_p(doses6, vals6)
    obs6 = float(spearmanr(doses6, vals6).statistic)
    distinct = set(itertools.permutations(doses6))
    n_ge_brute = sum(1 for p in distinct if float(spearmanr(p, vals6).statistic) >= obs6 - 1e-12)
    assert res6["exact"] is True
    assert res6["n_permutations"] == len(distinct) == 90
    assert res6["n_ge"] == n_ge_brute
    assert abs(res6["p_one_sided"] - n_ge_brute / 90.0) < 1e-12

    # Verify N=12 (4 tied doses x 3 replicates -> 369,600 exact distinct group partitions)
    d12 = [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3]
    v12 = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0]
    res12 = ms.exact_tied_spearman_permutation_p(d12, v12)
    assert res12["exact"] is True
    assert res12["n_permutations"] == 369_600
    assert res12["n_ge"] == 1
    assert abs(res12["p_one_sided"] - 1.0 / 369_600.0) < 1e-12

    # Verify mutant_wave_spearman_summary counts passing families & handles MC pooled fallback
    fam_doses = {f"F{i}": d12 for i in range(6)}
    fam_vals = {
        "F0": v12,
        "F1": v12,
        "F2": v12,
        "F3": v12,
        "F4": list(reversed(v12)),
        "F5": list(reversed(v12)),
    }
    wave = ms.mutant_wave_spearman_summary(fam_doses, fam_vals, p_thresh=0.03)
    assert wave["n_families_passed"] == 4
    assert wave["pooled"]["rho"] > 0.0 and wave["pooled"]["exact"] is False
