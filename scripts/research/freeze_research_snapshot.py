"""
Create a dated, read-only-intended reproducible snapshot of all frozen Phase 12
research outputs under data/research/snapshots/2026-12-17_phase12_frozen/ without
overwriting pre-audit diagnostic records.
"""
import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
from datetime import datetime, timezone

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SNAP_DIR = os.path.join(BASE_DIR, "data", "research", "snapshots", "2026-12-17_phase12_frozen")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_with_hash(src: str, dst: str) -> dict:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    return {
        "source_rel": os.path.relpath(src, BASE_DIR).replace("\\", "/"),
        "snapshot_rel": os.path.relpath(dst, BASE_DIR).replace("\\", "/"),
        "size_bytes": os.path.getsize(dst),
        "sha256": sha256_file(dst),
    }


def main():
    os.makedirs(SNAP_DIR, exist_ok=True)
    files_recorded = []

    # 1. Preserve pre-audit diagnostics separately
    pre_src = os.path.join(BASE_DIR, "data", "research", "experiments", "phase12_audit_diagnostics.json")
    if os.path.exists(pre_src):
        files_recorded.append(
            copy_with_hash(pre_src, os.path.join(SNAP_DIR, "pre_audit_preserved", "phase12_audit_diagnostics.json"))
        )

    # 2. Freeze corrected Phase 12 experiment reports & manifests
    for rel in [
        "data/research/experiments/research_experiments_report.json",
        "data/research/experiments/reference_verification_crossref.json",
        "data/research/dataset_manifest.json",
        "data/research/infrastructure/osm_roads_summary.json",
        "docs/research/literature_review_matrix.csv",
        "docs/research/literature_review_matrix.md",
        "docs/research/literature_review_matrix.xlsx",
    ]:
        src = os.path.join(BASE_DIR, rel.replace("/", os.sep))
        if os.path.exists(src):
            files_recorded.append(copy_with_hash(src, os.path.join(SNAP_DIR, "corrected_outputs", os.path.basename(rel))))

    # 3. Freeze CSV tables, figures, scripts & model hashes
    for sub, dest_sub in [
        ("docs/research/tables", "tables"),
        ("docs/research/figures", "figures"),
        ("scripts/research", "scripts"),
    ]:
        sdir = os.path.join(BASE_DIR, sub.replace("/", os.sep))
        for fname in sorted(os.listdir(sdir)):
            fpath = os.path.join(sdir, fname)
            if os.path.isfile(fpath):
                files_recorded.append(copy_with_hash(fpath, os.path.join(SNAP_DIR, dest_sub, fname)))

    # Hash large binaries in place without duplicating 200+ MB of TIFF/joblib unnecessarily, except tiny joblib models & manifest
    model_hashes = {}
    mdir = os.path.join(BASE_DIR, "data", "research", "models")
    for fname in sorted(os.listdir(mdir)):
        fpath = os.path.join(mdir, fname)
        if os.path.isfile(fpath):
            model_hashes[fname] = {"size_bytes": os.path.getsize(fpath), "sha256": sha256_file(fpath)}

    raster_hashes = {}
    rdir = os.path.join(BASE_DIR, "data", "research", "rasters")
    for root, _, fnames in os.walk(rdir):
        for fname in sorted(fnames):
            fpath = os.path.join(root, fname)
            rel_p = os.path.relpath(fpath, BASE_DIR).replace("\\", "/")
            raster_hashes[rel_p] = {"size_bytes": os.path.getsize(fpath), "sha256": sha256_file(fpath)}

    pkg_versions = {}
    for pkg in ["numpy", "pandas", "scipy", "scikit-learn", "xgboost", "lightgbm", "shap", "tifffile", "shapely", "fastapi", "uvicorn", "matplotlib", "pytest"]:
        try:
            pkg_versions[pkg] = importlib.metadata.version(pkg)
        except Exception:
            pkg_versions[pkg] = "unknown"

    git_branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=BASE_DIR).decode().strip()
    git_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=BASE_DIR).decode().strip()
    git_master = subprocess.check_output(["git", "rev-parse", "master"], cwd=BASE_DIR).decode().strip()

    manifest = {
        "snapshot_id": "2026-12-17_phase12_frozen",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "git": {
            "active_branch": git_branch,
            "base_commit_head": git_head,
            "master_branch_commit": git_master,
            "master_untouched": git_head == git_master,
        },
        "reproducibility_seeds": {
            "primary_seed": 42,
            "bootstrap_rng_seed": 123,
            "spatial_cv_folds": 5,
            "spatial_kmeans_clusters": 5,
            "negative_buffer_pixels": 3,
            "negative_buffer_m": 495,
            "jrc_symmetric_threshold_pct": 15.0,
        },
        "runtime_environment": {
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "packages": pkg_versions,
        },
        "model_artifacts": model_hashes,
        "input_rasters": raster_hashes,
        "copied_snapshot_files": files_recorded,
    }

    manifest_path = os.path.join(SNAP_DIR, "SNAPSHOT_MANIFEST.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"Frozen snapshot written: {len(files_recorded)} files copied, {len(raster_hashes)} rasters hashed -> {manifest_path}")


if __name__ == "__main__":
    main()
