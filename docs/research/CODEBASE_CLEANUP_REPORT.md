# PRAVAH360 | Final Codebase Cleanup & Dependency Report

**Date:** 2026-12-20
**Branch Preserved:** `research-enhancement` (`master` untouched at `155e854`)
**Total Clutter Removed:** `93` untracked items freeing **`833.31 MB`** (plus `__pycache__` / `.pytest_cache` bytecode caches).

---

## 1. Dependency Audit Methodology

Before deleting or modifying any file in `c:\major project`, an AST import scan and tracked-status verification were performed across `backend/`, `frontend/`, `scripts/`, `tests/`, `.github/workflows/ci.yml`, and `data/`:
- **Active Script Dependencies Retained:**
  - `scripts/validate_flood_data.py` — imported directly by `tests/test_flood_data_validation.py`.
  - `scripts/research/*.py` (11 modules: `acquire_gee_research_layers.py`, `acquire_osm_roads.py`, `audit_phase12_diagnostics.py`, `build_hydro_distance_and_qc.py`, `export_manuscript_pdf.py`, `freeze_research_snapshot.py`, `generate_literature_matrix.py`, `generate_research_figures.py`, `mcdm_methods.py`, `run_flood_experiments.py`, `verify_references_crossref.py`) — required to reproduce Phase 1–12 tables, figures, manuscript PDF, CrossRef audit, and frozen snapshot.
- **Git-Tracked Files Policy:** Zero Git-tracked files were removed so `git status` and repository history remain completely intact.

---

## 2. Removed Untracked Temporary & Obsolete Items (`93` Items, `833.31 MB`)

| Category | Items Removed | Count | Reason for Removal |
|---|---|---:|---|
| Temporary Chromium Profiles | `.chrome_capture9_profile/` … `.chrome_verify_profile/` (`29` directories, `~14,500` cache files) | 29 dirs | Residual browser automation cache profiles; untracked, zero code references. |
| Source/Test `.bak` Backups | `backend/app/schemas/monitoring.py.bak`, `backend/app/services/continuous_alert_service.py.bak`, `backend/app/services/live_alert_ingestion_service.py.bak`, `tests/test_alert_freshness_lifecycle.py.bak` | 4 files | Pre-patch backup copies superseded by tested Git-tracked modules. |
| Root Untracked Clutter & PPTX Drafts | `Network - Shortcut.lnk`, `build_large_font_ppt.py`, `build_polished_ppt.py`, `create_presentation.py`, `generate_reference_style_ppt.py`, `Internship_Presentation.html`, `template.pptx` | 7 files | Ad-hoc presentation scripts/templates unrelated to application or research pipeline. |
| Scratch, Extracted & Test Doc Folders | `scratch/` (`76` slide renders/helpers), `extracted_images/` (`8` duplicate report images), `docs/archive/test_artifacts/` (`6` test DOCX/PDF artifacts), `notebooks/` (empty) | 4 dirs | Non-production temporary scratch/rendering artifacts (`tracked=0`). |
| Untracked Legacy Patch Scripts | `scripts/legacy_patches/` (`35` files) and `48` untracked one-off `scripts/*.py`, `scripts/*.js`, and `scripts/doc_content_dump.txt` (e.g., `assemble_*.py`, `generate_chapters*.py`, `patch_*.py`, `inspect_*.py`, `test_*.py/*.js`) | 1 dir + 48 files | Confirmed zero imports in `backend/`, `tests/`, `.github/`, or `scripts/research/`. |
| Python Caches | `__pycache__/` & `.pytest_cache/` (outside `.venv/`) | — | Automatically regenerated Python bytecode & pytest metadata caches. |

---

## 3. Retained Assets & Rationale

| Asset / Directory | Retained Reason |
|---|---|
| `backend/`, `frontend/`, `tests/`, `.github/` | Core FastAPI backend, bilingual ES6/Leaflet/Globe.gl SPA + `research_panel.js`, all `11` test suites (`115` `unittest` + `6` `pytest`). |
| `scripts/validate_flood_data.py` & `scripts/research/` | Phase 3 EO validation test target and full Phase 1–12 research pipeline. |
| `data/research/` | Harmonized `1147 × 1187` EO GeoTIFF stack, OSM `8,749` road segments, `4` trained `.joblib` models, `research_experiments_report.json`, `dataset_manifest.json`, and frozen `2026-12-17_phase12_frozen/` snapshot. |
| `docs/research/` & `docs/` | Authoritative manuscript (`RESEARCH_MANUSCRIPT.md`, `PRAVAH360_Research_Manuscript.pdf`), `PHASE_12_SCIENTIFIC_AUDIT.md`, `REFERENCE_VERIFICATION_REPORT.md`, `APPLICATION_REGRESSION_REPORT.md`, `fig01`–`fig10`, `table1`–`table6`, `literature_review_matrix.{csv,md,xlsx}`. |
| `report_screenshots_final/`, `backups/`, `data/raw/`, `track129_20220716/` | Preserved locally per explicit user instructions (gitignored; excluded from `PRAVAH360_Handover/`). |
| `.env` | Preserved locally for developer usage (gitignored; excluded from `PRAVAH360_Handover/`). |

---

## 4. Configuration & Dependency Stabilization

- **`requirements.txt`:** Updated to pin all verified runtime, geospatial, ML (`scikit-learn==1.9.1`, `xgboost==3.4.1`, `lightgbm==4.7.0`, `shap==0.54.1`, `joblib==1.6.0`), plotting (`matplotlib`, `pillow`, `pypdf`), and test (`pytest`, `httpx2`) dependencies actually imported across `backend/`, `scripts/`, and `tests/`.
- **`.env.example`:** Updated with all backend-read variables (`GOOGLE_WEATHER_API_KEY`, `GOOGLE_TTS_API_KEY`, `GOOGLE_CLOUD_API_KEY`, `EARTHENGINE_PROJECT`, `CDSE_*`, `NASA_EARTHDATA_*`, `SMTP_*`, `SMS_API_KEY`) with safe placeholder defaults and explicit offline-readiness notes.
- **`.gitignore`:** Added `PRAVAH360_Handover/` so the self-contained reviewer handover directory never dirties Git status.
