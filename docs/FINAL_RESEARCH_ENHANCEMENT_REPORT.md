# PRAVAH360 Final Research Enhancement & Validation Report

**Branch:** `research-enhancement` (cleanly branched from `master` @ `155e854`)
**Scope:** Phases 1–12 End-to-End Scientific Audit, Literature Matrix, Multi-Source Earth Observation & OSM Curation, Comparative MCDM/ML/Hybrid Modeling, TreeExplainer SHAP XAI, Full-Stack Integration, Regression Testing, Phase 12 Independent Audit Corrections, and Research Manuscript.

---

## 1. Original System Status (Stage 1 Audit Baseline)

- **Preserved Core Platform:** FastAPI backend (`backend/app/main.py`, `backend/app/api/endpoints.py`), `FloodRiskAssessmentService` (21 GADM mandals, approved `0.25/0.20/0.25/0.15/0.15` AHP weights, $CR=0.000134$, WorldPop `9,126,355` legacy baseline, `1,542` OSM facilities), SQLite PBKDF2 RBAC auth (`auth_db_service.py`), APSDMA SACHET poller, bilingual English/Telugu SPA & TTS, and AidConnect SOS workflows.
- **Original Gaps Identified (`docs/STAGE_1_AUDIT_AND_IMPROVEMENT_PLAN.md`):** Synthetic validation dataset across mismatched mandal names; `0`-feature OSM road/bridge GeoJSON; `1.88%` western DEM gap in Chintalapudi/Eluru; `0` pre-flood scenes for S1 Ascending Track 129; missing TOPSIS/VIKOR/SAW/XGBoost/LightGBM/NB/DT/SHAP/Spatial Block CV/Calibration; stale `0.3125` AHP weights in documentation; missing `/health`, `/api/data-status`, `/api/raster-analysis` root aliases; hardcoded `OPEN_METEO_AP_STREAM` health status.

---

## 2. Modifications Implemented (Including Phase 12 Audit Refinements)

- **Literature Matrix:** `scripts/research/generate_literature_matrix.py` -> `docs/research/literature_review_matrix.{md,csv,xlsx}`.
- **Authentic Geospatial & Infrastructure Acquisition:**
  - `scripts/research/acquire_osm_roads.py` -> `8,749` major road & bridge LineStrings (`7,752.53 km`, `3,691` bridges) inside the 21 mandals (`data/research/infrastructure/osm_roads_and_bridges.geojson`).
  - `scripts/research/acquire_gee_research_layers.py` -> `1147 × 1187` `EPSG:4326` ($0.0015^\circ \approx 165\text{ m}$) GEE stack with `0.0%` NaN across topography/MERIT Hydro, WorldCover/SoilGrids/JRC, CHIRPS, Sentinel-2, and 5 same-track Sentinel-1 Descending (`Trk19+Trk92`) mosaics (`2020_aug`–`2024_sep`).
  - `scripts/research/build_hydro_distance_and_qc.py` -> `mandal_mask.tif`, aligned `population_aligned.tif` (`9,316,770`), HydroRIVERS/OSM distance stack `hydro_distance.tif`, Laplacian curvature, and `docs/research/DATA_QUALITY_AND_PROVENANCE_REPORT.md`.
- **Comparative Modeling, Audit Corrections & XAI (`scripts/research/mcdm_methods.py`, `run_flood_experiments.py`, `audit_phase12_diagnostics.py`):**
  - Enforced **symmetric `JRC Occurrence < 15%`** water masking across both positive (`ever_flooded`) and negative (`never_flooded`) pools during Phase 12 audit to eliminate asymmetric `15–50%` seasonal-water bias.
  - Fixed `Hybrid_MCDM_Ensemble` Random-CV & calibration-blend calculation bugs discovered during Phase 12.
  - Added **Chronological Forward Temporal Validation (`2020+2022 -> 2023+2024`)**, **Cross-Basin Spatio-Temporal Validation (`East<=2022 -> West>=2023`)**, **5-Fold Mean ± SD**, **1,000-resample Bootstrap 95% CIs**, and **exact McNemar significance tests**.
  - Generated 10 300-DPI figures (`docs/research/figures/fig01..fig10*.png`), 8 Leaflet overlays (`frontend/overlays/research/*.png`), and 6 CSV tables (`docs/research/tables/table1..table6.csv`).
- **Backend & Frontend Integration:** Added `backend/app/services/research_intelligence_service.py`, root compatibility & `/api/v1/research/*` routes, live Open-Meteo probe in `live_monitoring_service.py`, `frontend/research_panel.js`, GIS Explorer research layers, and live click-to-explain SHAP inspection drawer. Aligned AHP weights in `README.md` and `docs/methodology/analysis_methodology.md`.

---

## 3. Verified Experimental Results (`table1..table4.csv` Post-Phase-12 Symmetric Fix)

- **Spatial Block 5-Fold CV ($N=8,000$, `495 m` buffer, symmetric `JRC < 15%`):**
  - `Hybrid_MCDM_Ensemble`: **Spatial AUC `0.9865`** (`95% CI: 0.9846–0.9883`; Fold `0.9815 ± 0.0112`; Random `0.9933`), PR-AUC `0.9854`, F1 `0.9386`, MCC `0.8768`, `Brier = 0.0442`, **lowest `ECE = 0.0085`**
  - `Random_Forest`: **Spatial AUC `0.9864`** (`95% CI: 0.9843–0.9883`; Fold `0.9811 ± 0.0125`; Random `0.9921`), PR-AUC `0.9851`, **F1 `0.9414`**, **MCC `0.8828`**, **`Brier = 0.0439`**, `ECE = 0.0245`
  - `XGBoost`: **Spatial AUC `0.9856`** (`95% CI: 0.9835–0.9875`; Fold `0.9810 ± 0.0106`; Random `0.9934`), PR-AUC `0.9844`, F1 `0.9384`, MCC `0.8763`, `Brier = 0.0473`, `ECE = 0.0230`
  - `LightGBM`: **Spatial AUC `0.9854`** (`95% CI: 0.9830–0.9874`; Fold `0.9803 ± 0.0110`; Random `0.9933`), PR-AUC `0.9841`, F1 `0.9400`, MCC `0.8798`, `Brier = 0.0472`, `ECE = 0.0260`
  - `Hybrid_MCDM_XGB`: Spatial AUC `0.9848` (`95% CI: 0.9827–0.9867`), F1 `0.9357`, MCC `0.8710`
  - `Logistic_Regression`: `0.9769` | `Decision_Tree_NBTree`: `0.9759` | `Naive_Bayes`: `0.9611` (`PR-AUC = 0.9397`)
  - `AHP_5Factor`: `0.9583` (`ECE=0.2719`) | `SAW`: `0.9469` | `AHP` (8-factor): `0.8857` | `TOPSIS`: `0.8627` | `VIKOR`: `0.7713`
- **McNemar Hypothesis Tests:** `XGBoost` vs. `AHP`/`SAW`: $p < 10^{-6}$ (significant); `XGBoost` vs. `Random_Forest` ($p = 0.0520$), `LightGBM` ($p = 0.2232$), `Hybrid_MCDM_Ensemble` ($p = 0.9122$) — top tree learners show comparable discrimination while consensus blending achieves `~63%` lower calibration error (`ECE`).
- **Feature Ablation (`table2`):** Terrain (`0.9600`) $\rightarrow$ +Hydro/LULC (`0.9836`) $\rightarrow$ Full Physical (`0.9856`) $\rightarrow$ +MCDM feature concatenation (`0.9848`).
- **Temporal & Spatio-Temporal Validation (`table3`):**
  - Chronological Forward (`2020+2022 -> 2023+2024`): `Hybrid_MCDM_XGB = 0.9869`, `XGBoost = 0.9868` (`MCC = 0.8943`), `LightGBM = 0.9863`, `Random_Forest = 0.9861`.
  - Cross-Basin Spatio-Temporal (`East<=2022 -> West>=2023`): `Random_Forest = 0.9797`, `XGBoost = 0.9796`, `Hybrid_MCDM_XGB = 0.9793`, `LightGBM = 0.9784`.
  - Retrospective Held-Out-Event (`2020+2023+2024 -> 2022_jul`): `XGBoost = 0.9663`, `Hybrid_MCDM_XGB = 0.9656`, `LightGBM = 0.9651`, `Random_Forest = 0.9623`.
- **Leakage Stress-Test (`phase12_audit_diagnostics.json`):** Restricting `slope < 5°` symmetrically on both classes yields `XGBoost` pooled AUC `0.9768` (fold `0.9741 ± 0.0096`); further removing optical/crop predictors retains `0.9586` (fold `0.9463 ± 0.0179`).
- **SHAP Global Ranking (`table4`):** `elevation` ($21.96\%$), `crop_frac` ($20.10\%$), `mndwi_dry` ($10.67\%$), `hand` ($10.51\%$), `ndvi_dry` ($10.20\%$), `slope` ($5.17\%$), `rain_monsoon_mean_mm` ($4.56\%$), `clay_pct` ($2.98\%$).

---

## 4. Software Test Verification & Remaining Limitations

- **`tests/test_research_enhancement.py` (`pytest`) & `unittest`:** Verified cleanly under unproxied loopback (`115/115` `unittest` PASS including `9/9` live-server emergency tests and `106/106` offline unit/EO data tests; `6/6` `pytest` PASS; `node --check` `0` errors). Removing `HTTP_PROXY`/`HTTPS_PROXY` prevents the corporate proxy HTTP `502` on offline mock URL tests.
- **Remaining Limitations:** CHIRPS native $5.5\text{ km}$ resolution; SoilGrids `9.18%` urban/water NoData; C-band SAR omission vs. Sentinel-2 July 2022 clear-sky optical water (`IoU = 0.3597`, `Precision = 82.81%`, `Recall = 38.88%`, `61.12%` SAR omission driven `89.65%` by emergent flooded paddy cropland at median $\Delta\text{VH} = -1.93\text{ dB}$, paired with `37.74%` monsoon cloud omission on S2); stored CWC benchmark records (not live telemetry); dormant Google Weather key; prospective GloFAS integration.
