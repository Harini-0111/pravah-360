"""
PRAVAH360 Base Application Data Archive & Integrity Validator.

Verifies the mandatory boundary GeoJSONs, HydroRIVERS network, raw Copernicus DEM tiles,
and Git-tracked baseline WorldCover/WorldPop/OSM infrastructure files required to start
original FloodRiskAssessmentService and GeographicIdentificationService endpoints.

Usage:
    python scripts/validate_base_data.py
    python scripts/validate_base_data.py --root "C:/path/to/clone"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from typing import Dict, List, Tuple

import tifffile

ARCHIVE_DISTRIBUTED_FILES: List[Tuple[str, str]] = [
    ("geojson", "data/processed/boundaries/lower_godavari_mandals.geojson"),
    ("geojson", "data/processed/boundaries/andhra_pradesh_districts.geojson"),
    ("geojson", "data/processed/boundaries/lower_godavari_districts.geojson"),
    ("geojson", "data/processed/boundaries/lower_godavari_study_area.geojson"),
    ("geojson", "data/processed/rivers/lower_godavari_hydrorivers.geojson"),
    ("tif", "data/raw/dem/Copernicus_DSM_COG_10_N16_00_E081_00_DEM.tif"),
    ("tif", "data/raw/dem/Copernicus_DSM_COG_10_N16_00_E082_00_DEM.tif"),
    ("tif", "data/raw/dem/Copernicus_DSM_COG_10_N17_00_E081_00_DEM.tif"),
    ("tif", "data/raw/dem/Copernicus_DSM_COG_10_N17_00_E082_00_DEM.tif"),
]

GIT_TRACKED_BASE_FILES: List[Tuple[str, str]] = [
    ("tif", "data/processed/landcover/esa_worldcover_lower_godavari_50m.tif"),
    ("tif", "data/processed/population/worldpop_lower_godavari_2020.tif"),
    ("geojson", "data/processed/infrastructure/osm_healthcare.geojson"),
    ("geojson", "data/processed/infrastructure/osm_education.geojson"),
    ("geojson", "data/processed/infrastructure/osm_emergency_shelters.geojson"),
]


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_expected_checksums(root: str) -> Dict[str, str]:
    manifest_p = os.path.join(root, "data", "metadata", "base_app_data_manifest_v1.0.json")
    if not os.path.isfile(manifest_p):
        return {}
    with open(manifest_p, "r", encoding="utf-8") as f:
        m = json.load(f)
    return {item["path"]: item["sha256"] for item in m.get("files", []) if item.get("path") and item.get("sha256")}


def validate_base_data(root: str, check_sha256: bool = True) -> int:
    checksums = _load_expected_checksums(root) if check_sha256 else {}
    all_required = ARCHIVE_DISTRIBUTED_FILES + GIT_TRACKED_BASE_FILES
    missing = []
    corrupt = []
    verified = 0

    for kind, rel_path in all_required:
        full_path = os.path.join(root, rel_path.replace("/", os.sep))
        if not os.path.isfile(full_path) or os.path.getsize(full_path) == 0:
            missing.append(rel_path)
            print(f"[MISSING] {rel_path}")
            continue

        try:
            if kind == "tif":
                with tifffile.TiffFile(full_path) as tf:
                    shape = tf.series[0].shape if tf.series else tf.pages[0].shape
                if len(shape) < 2 or shape[0] <= 0 or shape[1] <= 0:
                    raise ValueError(f"Invalid raster shape: {shape}")
            elif kind == "geojson":
                with open(full_path, "r", encoding="utf-8") as f:
                    gj = json.load(f)
                feats = gj.get("features") or []
                if not feats:
                    raise ValueError("GeoJSON features list is empty")
                if rel_path.endswith("lower_godavari_mandals.geojson") and len(feats) != 21:
                    raise ValueError(f"Expected 21 mandals, got {len(feats)}")

            if check_sha256 and rel_path in checksums:
                actual_h = _sha256(full_path)
                if actual_h != checksums[rel_path]:
                    raise ValueError(f"SHA-256 mismatch ({actual_h[:12]} != {checksums[rel_path][:12]})")

            verified += 1
            print(f"[PASS]    {rel_path} ({os.path.getsize(full_path) / 1048576:.2f} MB)")
        except Exception as exc:
            corrupt.append((rel_path, str(exc)))
            print(f"[FAIL]    {rel_path} -> {exc}")

    print("\n--- SUMMARY ---")
    print(f"Verified : {verified}/{len(all_required)}")
    print(f"Missing  : {len(missing)}")
    print(f"Corrupt  : {len(corrupt)}")
    if missing or corrupt:
        print(
            "\nRemediation: Extract PRAVAH360_Base_App_Data_v1.0.zip at the repository root "
            "per README.md Section 9.1 so boundary, HydroRIVERS, and DEM files populate data/."
        )
        return 1
    return 0


def main() -> int:
    default_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    parser = argparse.ArgumentParser(description="Validate PRAVAH360 base application datasets.")
    parser.add_argument("--root", default=default_root, help="Repository root directory")
    parser.add_argument("--skip-sha256", action="store_true", help="Skip SHA-256 checksum verification")
    args = parser.parse_args()
    return validate_base_data(os.path.abspath(args.root), check_sha256=not args.skip_sha256)


if __name__ == "__main__":
    sys.exit(main())
