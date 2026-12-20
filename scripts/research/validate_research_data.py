"""
PRAVAH360 Research Data Archive & Integrity Validator.

Verifies that all 13 harmonized GeoTIFF rasters (1147 x 1187, EPSG:4326),
4 trained ML/Hybrid model artifacts (.joblib), 6 JSON metadata/experiment files,
SHAP sample array archive (.npz), and OSM roads/bridges GeoJSON are present at
their expected repository paths with valid formats and matching SHA-256 checksums.

Usage:
    python scripts/research/validate_research_data.py
    python scripts/research/validate_research_data.py --root "C:/path/to/clone"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from typing import Dict, List, Tuple

import joblib
import numpy as np
import tifffile

EXPECTED_GRID_HW = (1147, 1187)

REQUIRED_RESEARCH_FILES: List[Tuple[str, str]] = [
    ("json", "data/research/dataset_manifest.json"),
    ("json", "data/research/rasters/mandal_lookup.json"),
    ("json", "data/research/experiments/research_experiments_report.json"),
    ("json", "data/research/experiments/phase12_audit_diagnostics.json"),
    ("json", "data/research/experiments/reference_verification_crossref.json"),
    ("npz", "data/research/experiments/shap_sample_arrays.npz"),
    ("tif", "data/research/experiments/susceptibility_models_stack.tif"),
    ("tif", "data/research/rasters/terrain_hydro.tif"),
    ("tif", "data/research/rasters/landcover_soil_water.tif"),
    ("tif", "data/research/rasters/rainfall_chirps.tif"),
    ("tif", "data/research/rasters/sentinel2_optical.tif"),
    ("tif", "data/research/rasters/hydro_distance.tif"),
    ("tif", "data/research/rasters/population_aligned.tif"),
    ("tif", "data/research/rasters/mandal_mask.tif"),
    ("tif", "data/research/rasters/s1_events/s1_2020_aug.tif"),
    ("tif", "data/research/rasters/s1_events/s1_2022_jul.tif"),
    ("tif", "data/research/rasters/s1_events/s1_2023_jul.tif"),
    ("tif", "data/research/rasters/s1_events/s1_2024_jul.tif"),
    ("tif", "data/research/rasters/s1_events/s1_2024_sep.tif"),
    ("joblib", "data/research/models/xgboost_physical.joblib"),
    ("joblib", "data/research/models/hybrid_mcdm_xgb.joblib"),
    ("joblib", "data/research/models/lightgbm_physical.joblib"),
    ("joblib", "data/research/models/random_forest_physical.joblib"),
    ("json", "data/research/infrastructure/osm_roads_summary.json"),
    ("geojson", "data/research/infrastructure/osm_roads_and_bridges.geojson"),
]


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_expected_checksums(root: str) -> Dict[str, str]:
    checksums: Dict[str, str] = {}
    manifest_p = os.path.join(root, "data", "research", "dataset_manifest.json")
    if os.path.exists(manifest_p):
        with open(manifest_p, "r", encoding="utf-8") as f:
            m = json.load(f)
        for sec in ("static_layers", "derived_layers"):
            for info in (m.get(sec) or {}).values():
                if isinstance(info, dict) and info.get("path") and info.get("sha256"):
                    checksums[info["path"]] = info["sha256"]
        for ev in (m.get("sentinel1_events") or {}).values():
            r = ev.get("raster") or {}
            if r.get("path") and r.get("sha256"):
                checksums[r["path"]] = r["sha256"]

    rel_manifest_p = os.path.join(root, "data", "research", "release_manifest_v1.0.json")
    if os.path.exists(rel_manifest_p):
        with open(rel_manifest_p, "r", encoding="utf-8") as f:
            rm = json.load(f)
        for item in rm.get("files", []):
            checksums[item["path"]] = item["sha256"]
    return checksums


def validate_all(root: str, check_sha256: bool = True) -> int:
    expected_hashes = _load_expected_checksums(root) if check_sha256 else {}
    missing = []
    corrupt = []
    verified = 0

    for kind, rel_path in REQUIRED_RESEARCH_FILES:
        full_path = os.path.join(root, rel_path.replace("/", os.sep))
        if not os.path.isfile(full_path) or os.path.getsize(full_path) == 0:
            missing.append(rel_path)
            print(f"[MISSING] {rel_path}")
            continue

        try:
            if kind == "tif":
                with tifffile.TiffFile(full_path) as tf:
                    shape = tf.series[0].shape if tf.series else tf.pages[0].shape
                if tuple(shape[:2]) != EXPECTED_GRID_HW:
                    raise ValueError(f"Expected grid {EXPECTED_GRID_HW}, got {shape}")
            elif kind in ("json", "geojson"):
                with open(full_path, "r", encoding="utf-8") as f:
                    obj = json.load(f)
                if kind == "geojson" and not obj.get("features"):
                    raise ValueError("GeoJSON features list is empty")
            elif kind == "npz":
                with np.load(full_path) as z:
                    if not z.files:
                        raise ValueError("Empty NPZ archive")
            elif kind == "joblib":
                _ = joblib.load(full_path)

            if check_sha256 and rel_path in expected_hashes:
                actual_h = _sha256(full_path)
                if actual_h != expected_hashes[rel_path]:
                    raise ValueError(f"SHA-256 mismatch ({actual_h[:12]} != {expected_hashes[rel_path][:12]})")

            verified += 1
            print(f"[PASS]    {rel_path} ({os.path.getsize(full_path) / 1048576:.2f} MB)")
        except Exception as exc:
            corrupt.append((rel_path, str(exc)))
            print(f"[FAIL]    {rel_path} -> {exc}")

    print("\n--- SUMMARY ---")
    print(f"Verified : {verified}/{len(REQUIRED_RESEARCH_FILES)}")
    print(f"Missing  : {len(missing)}")
    print(f"Corrupt  : {len(corrupt)}")
    if missing or corrupt:
        print(
            "\nRemediation: Download PRAVAH360_Research_Data_v1.0.zip from GitHub Releases and "
            "extract at the repository root so files populate data/research/."
        )
        return 1
    return 0


def main() -> int:
    default_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    parser = argparse.ArgumentParser(description="Validate PRAVAH360 research data artifacts.")
    parser.add_argument("--root", default=default_root, help="Repository root containing data/research/")
    parser.add_argument("--skip-sha256", action="store_true", help="Skip SHA-256 verification for faster check")
    args = parser.parse_args()
    return validate_all(os.path.abspath(args.root), check_sha256=not args.skip_sha256)


if __name__ == "__main__":
    sys.exit(main())
