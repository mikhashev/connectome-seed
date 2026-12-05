"""Build 18 mass-monotonic edge-deletion mutants + raw-identical WT of fib25-fib19_v2.2.json.

All mutants carry content-hashed filenames (<stem>_mut_<id>_<sha16>.json) so
flyvis ConnectomeFromAvgFilters caches cannot collide, plus both sha256_raw and
sha256_lf (with .gitattributes * -text) because SynapseCountScaling/run_individual
hashes raw bytes and scalar n_syn scaling cancels at iteration 0.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

FAMILIES = {
    "A1_pos": {
        "alpha": 1,
        "pathway": "ON_excitatory_to_T4",
        "pairs": [(s, t) for s in ("Mi1", "Tm3") for t in ("T4a", "T4b", "T4c", "T4d")],
        "dose1_remove": [("Tm3", t) for t in ("T4a", "T4b", "T4c", "T4d")],
        "dose2_remove": [("Tm3", t) for t in ("T4a", "T4b", "T4c", "T4d")]
        + [("Mi1", "T4a"), ("Mi1", "T4b")],
    },
    "A2_neg": {
        "alpha": -1,
        "pathway": "ON_inhibitory_to_T4",
        "pairs": [(s, t) for s in ("Mi4", "Mi9") for t in ("T4a", "T4b", "T4c", "T4d")],
        "dose1_remove": [("Mi4", t) for t in ("T4a", "T4b", "T4c", "T4d")],
        "dose2_remove": [("Mi4", t) for t in ("T4a", "T4b", "T4c", "T4d")]
        + [("Mi9", "T4a"), ("Mi9", "T4b")],
    },
    "B1_pos": {
        "alpha": 1,
        "pathway": "OFF_primary_to_T5",
        "pairs": [(s, t) for s in ("Tm1", "Tm2") for t in ("T5a", "T5b", "T5c", "T5d")],
        "dose1_remove": [("Tm1", "T5a"), ("Tm1", "T5b")],
        "dose2_remove": [("Tm1", t) for t in ("T5a", "T5b", "T5c", "T5d")]
        + [("Tm2", "T5a")],
    },
    "B2_pos": {
        "alpha": 1,
        "pathway": "OFF_secondary_to_T5",
        "pairs": [(s, t) for s in ("Tm4", "Tm9") for t in ("T5a", "T5b", "T5c", "T5d")],
        "dose1_remove": [("Tm4", t) for t in ("T5a", "T5b", "T5c", "T5d")],
        "dose2_remove": [("Tm4", t) for t in ("T5a", "T5b", "T5c", "T5d")]
        + [("Tm9", "T5a"), ("Tm9", "T5b")],
    },
    # C1_neg has only 2 instantiated pairs (L1->Mi1, L1->Tm3), so 3 nested non-empty subsets
    # cannot exist; d1/d2 remove disjoint sets while keeping strict removed_n_syn_mass order (62.59 < 136.29 < 198.87).
    "C1_neg": {
        "alpha": -1,
        "pathway": "Lamina_ON_relay",
        "pairs": [("L1", "Mi1"), ("L1", "Tm3")],
        "dose1_remove": [("L1", "Tm3")],
        "dose2_remove": [("L1", "Mi1")],
    },
    "C2_pos": {
        "alpha": 1,
        "pathway": "Lamina_OFF_relay",
        "pairs": [("L2", "Tm1"), ("L2", "Tm2"), ("L2", "Tm4")],
        "dose1_remove": [("L2", "Tm4")],
        "dose2_remove": [("L2", "Tm4"), ("L2", "Tm2")],
    },
}


def default_wt_json():
    import flyvis

    return Path(flyvis.__file__).resolve().parent / "connectome" / "fib25-fib19_v2.2.json"


def sha256_raw_bytes(raw_bytes):
    return hashlib.sha256(raw_bytes).hexdigest()


def sha256_lf_bytes(raw_bytes):
    return hashlib.sha256(raw_bytes.replace(b"\r\n", b"\n")).hexdigest()


def edge_n_syn_mass(edge):
    return float(sum(float(off[1]) for off in edge["offsets"]))


def total_n_syn_mass(spec):
    return float(sum(edge_n_syn_mass(e) for e in spec["edges"]))


def verify_family_signs(spec):
    edge_map = {(e["src"], e["tar"]): e for e in spec["edges"]}
    for fam, cfg in FAMILIES.items():
        expected = int(cfg["alpha"])
        for pair in cfg["pairs"]:
            if pair not in edge_map:
                raise ValueError(f"Missing expected pair {pair} in family {fam}")
            got = int(edge_map[pair]["alpha"])
            if got != expected:
                raise ValueError(f"Family {fam} pair {pair}: expected alpha={expected}, got {got}")


def apply_topological_dose(wt_spec, fam_name, dose):
    """Return (mut_spec, removed_pairs, mass_metrics) for dose in {0, 1, 2, 3}."""
    total_bank_mass = total_n_syn_mass(wt_spec)
    if dose == 0:
        mut = copy.deepcopy(wt_spec)
        return mut, [], {
            "removed_n_syn_mass": 0.0,
            "remaining_n_syn_mass": 0.0,
            "family_total_n_syn_mass": 0.0,
            "removed_n_syn_frac_family": 0.0,
            "removed_n_syn_frac_bank": 0.0,
            "n_edges_removed": 0,
            "n_offsets_removed": 0,
        }

    cfg = FAMILIES[fam_name]
    targets = set(cfg["pairs"])
    if dose == 1:
        remove_set = set(cfg["dose1_remove"])
    elif dose == 2:
        remove_set = set(cfg["dose2_remove"])
    elif dose == 3:
        remove_set = set(cfg["pairs"])
    else:
        raise ValueError(f"Unsupported dose {dose!r}")

    if not remove_set.issubset(targets):
        raise ValueError(f"{fam_name} dose {dose} remove_set leaves family pairs: {remove_set - targets}")

    mut = copy.deepcopy(wt_spec)
    new_edges = []
    removed_pairs = []
    removed_mass = 0.0
    remaining_mass = 0.0
    n_offsets_removed = 0

    for e in mut["edges"]:
        pair = (e["src"], e["tar"])
        if pair in remove_set:
            removed_pairs.append(list(pair))
            removed_mass += edge_n_syn_mass(e)
            n_offsets_removed += len(e["offsets"])
            continue
        if pair in targets:
            remaining_mass += edge_n_syn_mass(e)
        new_edges.append(e)

    mut["edges"] = new_edges
    family_mass = removed_mass + remaining_mass
    metrics = {
        "removed_n_syn_mass": round(removed_mass, 6),
        "remaining_n_syn_mass": round(remaining_mass, 6),
        "family_total_n_syn_mass": round(family_mass, 6),
        "removed_n_syn_frac_family": round(removed_mass / family_mass, 6) if family_mass else 0.0,
        "removed_n_syn_frac_bank": round(removed_mass / total_bank_mass, 6) if total_bank_mass else 0.0,
        "n_edges_removed": len(removed_pairs),
        "n_offsets_removed": int(n_offsets_removed),
    }
    return mut, removed_pairs, metrics


def compute_manifest_content_sha256(manifest):
    """Return canonical sha256 over the manifest payload excluding manifest_content_sha256."""
    body = {k: v for k, v in manifest.items() if k != "manifest_content_sha256"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def verify_manifest_integrity(manifest):
    """Return True iff manifest carries a matching manifest_content_sha256."""
    expected = manifest.get("manifest_content_sha256")
    return isinstance(expected, str) and expected == compute_manifest_content_sha256(manifest)


def build_all(out_dir, wt_path=None):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / ".gitattributes").write_bytes(b"* -text\n")

    src = Path(wt_path) if wt_path is not None else default_wt_json()
    wt_raw = src.read_bytes()
    wt_sha_raw_before = sha256_raw_bytes(wt_raw)
    wt_sha_lf_before = sha256_lf_bytes(wt_raw)
    wt_spec = json.loads(wt_raw.decode("utf-8"))
    verify_family_signs(wt_spec)
    total_bank_mass = round(total_n_syn_mass(wt_spec), 6)

    entries = []
    wt_name = f"fib25-fib19_v2.2_mut_WT_{wt_sha_raw_before[:16]}.json"
    (out / wt_name).write_bytes(wt_raw)
    entries.append({
        "mutant_id": "WT",
        "family": "WT",
        "pathway": "wild_type",
        "alpha": None,
        "dose": 0,
        "extent": 5,
        "filename": wt_name,
        "sha256_raw": wt_sha_raw_before,
        "sha256_lf": wt_sha_lf_before,
        "targeted_pairs": [],
        "removed_pairs": [],
        "removed_n_syn_mass": 0.0,
        "remaining_n_syn_mass": 0.0,
        "family_total_n_syn_mass": 0.0,
        "removed_n_syn_frac_family": 0.0,
        "removed_n_syn_frac_bank": 0.0,
        "n_edges_removed": 0,
        "n_offsets_removed": 0,
        "n_edges": len(wt_spec["edges"]),
    })

    for fam_name, cfg in FAMILIES.items():
        dose_masses = {}
        for dose in (1, 2, 3):
            mut_id = f"{fam_name}_d{dose}"
            spec, removed, metrics = apply_topological_dose(wt_spec, fam_name, dose)
            raw = (json.dumps(spec, indent=2) + "\n").encode("utf-8")
            sha_raw = sha256_raw_bytes(raw)
            sha_lf = sha256_lf_bytes(raw)
            fname = f"fib25-fib19_v2.2_mut_{mut_id}_{sha_raw[:16]}.json"
            (out / fname).write_bytes(raw)
            dose_masses[dose] = metrics["removed_n_syn_mass"]
            entries.append({
                "mutant_id": mut_id,
                "family": fam_name,
                "pathway": cfg["pathway"],
                "alpha": int(cfg["alpha"]),
                "dose": dose,
                "extent": 5,
                "filename": fname,
                "sha256_raw": sha_raw,
                "sha256_lf": sha_lf,
                "targeted_pairs": [list(p) for p in cfg["pairs"]],
                "removed_pairs": removed,
                **metrics,
                "n_edges": len(spec["edges"]),
            })
        if not (0.0 < dose_masses[1] < dose_masses[2] < dose_masses[3]):
            raise RuntimeError(f"Non-monotonic removed_n_syn_mass for {fam_name}: {dose_masses}")

    wt_raw_after = src.read_bytes()
    if sha256_raw_bytes(wt_raw_after) != wt_sha_raw_before:
        raise RuntimeError("Source WT JSON was modified during mutant generation")

    portable_wt_path = "flyvis/connectome/fib25-fib19_v2.2.json" if wt_path is None else src.name
    manifest = {
        "source_wt_path": portable_wt_path,
        "source_wt_sha256_raw": wt_sha_raw_before,
        "source_wt_sha256_lf": wt_sha_lf_before,
        "runner_hash_field": "sha256_raw",
        "target_extent": 5,
        "total_bank_n_syn_mass": total_bank_mass,
        "n_mutants": len(entries) - 1,
        "n_total_genotypes": len(entries),
        "entries": entries,
    }
    manifest["manifest_content_sha256"] = compute_manifest_content_sha256(manifest)
    (out / "manifest.json").write_bytes((json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    return manifest


def main():
    p = argparse.ArgumentParser(description="Build 18 topological flyvis-65 mutants + WT")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--wt-json", default=None)
    args = p.parse_args()
    m = build_all(args.out_dir, args.wt_json)
    print(f"Generated {m['n_mutants']} mutants + WT ({m['n_total_genotypes']} files) in {args.out_dir}")


if __name__ == "__main__":
    main()
