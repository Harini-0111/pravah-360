<div align="center">

# PRAVAH 360
### *Explainable Geospatial AI for Flood Risk & Impact Assessment with Emergency Decision Support*

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.14-blue.svg?style=flat&logo=python)](https://www.python.org/)
[![Leaflet](https://img.shields.io/badge/2D%20GIS-Leaflet%201.9.4-199900.svg?style=flat&logo=leaflet)](https://leafletjs.com/)
[![Three.js](https://img.shields.io/badge/3D%20Globe-Three.js%20r128-000000.svg?style=flat&logo=three.js)](https://threejs.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

*Phase 12 Scientifically Audited Multi-Source Geospatial Flood Intelligence Platform*
**Study Region:** Lower Godavari Basin & Delta (21 GADM Mandals), Andhra Pradesh, India (`16.30°–18.02° N`, `80.84°–82.62° E`)

</div>

---

## 1. Project Overview

**PRAVAH 360** is a geospatial flood susceptibility modeling, satellite flood-extent analysis, and emergency decision-support platform built for **21 GADM v4.1 mandals** across Dr. B.R. Ambedkar Konaseema, East Godavari, and West Godavari / Eluru districts in the **Lower Godavari Basin, Andhra Pradesh, India**.

The platform couples a FastAPI backend and bilingual (English / Telugu) Leaflet + Globe.gl SPA with a reproducible, Phase 12 audited Earth Observation (EO) research pipeline that compares **5 Multi-Criteria Decision-Making (MCDM)** baselines, **6 Machine Learning (ML)** classifiers, **2 Hybrid MCDM+ML** architectures, and **TreeExplainer SHAP** interpretability over a harmonized $0.0015^\circ$ ($\approx 165\text{ m}$, `1147 × 1187`) multi-source data cube.

---

## 2. Research Problem & Objectives

Building upon comparative foundations from Khosravi et al. (2019) (*Journal of Hydrology*, `10.1016/j.jhydrol.2019.03.073`) and 18 additional CrossRef-verified studies (`2022–2026`), monsoonal delta flood assessment commonly suffers from five methodological defects addressed here:

1. **Spatial Autocorrelation Leakage:** Random 70:30 pixel splitting inflates ML accuracy due to neighboring pixel correlation.
2. **Asymmetric Water & Slope Masking Bias:** Permitting uneven permanent/seasonal water cutoffs or failing to stress-test `slope < 5°` gates distorts separability.
3. **Single-Track & Missing-Baseline SAR Errors:** Evaluating single-date Ascending Track 129 lacks same-track pre-flood baselines (`31.41%` Track 92 coverage in legacy audits).
4. **Heuristic Linear MCDM Bias:** Adding positive weights to local rainfall causes linear MCDM (`AHP`/`TOPSIS`) to over-predict flood susceptibility on steep Eastern Ghats uplands (`Addatigala`, `RampaChodavaram`) that receive heavier orographic monsoon rain than delta lowlands.
5. **Uncalibrated Scores & Disconnected Infrastructure:** Raw classifier probabilities require calibration checking (`Brier`, `ECE`), statistical testing (McNemar, Bootstrap 95% CIs), and spatial overlay against real OSM roads, bridges, facilities, and demographics.

---

## 3. Main Contributions

- **Harmonized `165 m` Multi-Source Data Cube (`0.0%` NaN):** Replaced earlier missing `1.88%` western DEM gaps and `0`-feature road vectors with full Copernicus DEM GLO-30 + MERIT Hydro + WorldCover + SoilGrids + CHIRPS + Sentinel-2 + HydroRIVERS layers and **`8,749` OpenStreetMap road/bridge segments (`7,752.53 km`, `3,691` bridges)**.
- **Same-Track Multi-Event Sentinel-1 SAR Inventory (`2020–2024`):** Uses exclusively same-track Descending **Tracks 19 and 92** across `5` monsoon events (`2020_aug`, `2022_jul`, `2023_jul`, `2024_jul`, `2024_sep`) with **symmetric `JRC Occurrence < 15%`** water masking and a `495 m` non-flood sampling buffer.
- **Fair Comparative Evaluation & Statistical Rigor:** Benchmarks all **13 models** under Random 5-Fold CV, 5-Fold Spatial Block `GroupKFold`, Retrospective Held-Out (`2022_jul`), Chronological Forward (`2020+2022 -> 2023+2024`), and Cross-Basin Spatio-Temporal (`East -> West`) splits with Bootstrap 95% CIs and exact McNemar tests.
- **Operational SHAP XAI & Emergency Workspace:** Integrates live pixel-level and custom What-If **TreeExplainer SHAP** attributions directly into the FastAPI API, Leaflet Inspection Drawer, and 21-mandal emergency prioritization dashboard alongside bilingual English/Telugu workflows and AidConnect SOS triage.

---

## 4. Architecture

```mermaid
graph TD
    subgraph SG_DATA["Multi-Source EO & Vector Cube (1147x1187, ~165m)"]
        A1["Copernicus GLO-30 & MERIT Hydro"] --> B1["Harmonized Data Cube"]
        A2["ESA WorldCover 2021 & SoilGrids v2.0"] --> B1
        A3["CHIRPS Rainfall & Sentinel-2 Optical"] --> B1
        A4["HydroRIVERS, WorldPop & OSM 8,749 Roads"] --> B1
        A5["Sentinel-1 DESC Trk19+92 (2020-2024)"] --> B2["Symmetric JRC<15% Flood Inventory"]
    end

    subgraph SG_MODELS["Comparative Modeling & Explainability"]
        B1 --> C1["MCDM Baselines: AHP-5, AHP-8, SAW, TOPSIS, VIKOR"]
        B1 --> C2["ML & Hybrids: NB, LR, DT, RF, XGB, LGBM, Hybrid"]
        B2 --> C2
        C2 --> C3["TreeExplainer SHAP & Calibration (ECE / Brier)"]
    end

    subgraph SG_APP["FastAPI Backend & Bilingual SPA"]
        C1 --> D1["ResearchIntelligenceService (/api/v1/research/*)"]
        C3 --> D1
        D1 --> D2["FastAPI Router (/api/v1/* & Legacy Routes)"]
        E1["FloodRisk, Auth RBAC, Monitoring, AidConnect & Voice TTS"] --> D2
        D2 <--> F1["Leaflet GIS Explorer, Research Workspace, Globe.gl & Telugu UI"]
    end
```

Detailed architectural documentation is available in [`docs/architecture/system_architecture.md`](docs/architecture/system_architecture.md), [`docs/research/RESEARCH_MANUSCRIPT.md`](docs/research/RESEARCH_MANUSCRIPT.md), and [`report_diagrams/`](report_diagrams/).

---

## 5. Technology Stack

- **Backend & API:** FastAPI (`0.162.0`), Uvicorn (`0.54.0`), Pydantic (`2.14.2`), SQLite PBKDF2 Auth RBAC (`data/users.db`).
- **Geospatial & Raster Processing:** NumPy (`2.5.4`), Pandas (`3.1.0`), SciPy (`1.18.1`), Shapely (`2.2.0`), Tifffile (`2026.10.15`), Imagecodecs, h5py, PyShp, Google Earth Engine API (`earthengine-api`, optional for re-export).
- **Machine Learning & XAI:** Scikit-learn (`1.9.1`), XGBoost (`3.4.1`), LightGBM (`4.7.0`), SHAP (`0.54.1`), Joblib (`1.6.0`).
- **Frontend:** Vanilla HTML5 / ES6+ JavaScript / CSS3 (no Node bundler required), Leaflet `1.9.4`, Globe.gl / Three.js WebGL, W3C Web Speech API (`en-IN` & `te-IN`).
- **Testing & Publication:** `unittest`, `pytest` (`9.2.0`), `httpx2`, Matplotlib (`3.11.2`), Pillow (`13.0.0`), PyPDF (`6.21.4`).

---

## 6. Repository Structure

```text
pravah-360/
├── .github/workflows/ci.yml              # CI test workflow
├── backend/app/
│   ├── main.py                           # FastAPI entrypoint & static SPA mount
│   ├── api/endpoints.py                  # Core, Auth, Monitoring, Emergency & Research routes
│   ├── schemas/                          # Pydantic v2 schemas
│   └── services/                         # Auth DB, FloodRisk (AHP), ResearchIntelligence (ML+SHAP), Ops, TTS
├── data/
│   ├── metadata/                         # Phase 3 validation JSON/summaries
│   ├── processed/                        # Processed vectors, DEMs, WorldCover 50m, WorldPop clipped, T129 GeoJSON
│   ├── raw/                              # Raw downloaded archives (gitignored)
│   ├── reference/                        # Dowleswaram/historical event references
│   └── research/
│       ├── dataset_manifest.json         # Complete EO provenance & SHA/QC manifest
│       ├── release_manifest_v1.0.json    # GitHub Release checksum manifest for binary assets
│       ├── experiments/                  # JSON reports (+ stack TIF & SHAP arrays in release archive)
│       ├── infrastructure/               # osm_roads_summary.json (+ osm_roads_and_bridges.geojson in release archive)
│       ├── models/                       # 4 trained .joblib models (distributed in release archive)
│       ├── rasters/                      # mandal_lookup.json (+ 12 harmonized COGs in release archive)
│       └── snapshots/2026-12-17_phase12_frozen/  # SNAPSHOT_MANIFEST.json (full 36-file bundle in handover ZIP)
├── docs/
│   ├── api/api_reference.md              # REST API reference
│   ├── architecture/system_architecture.md
│   ├── datasets/dataset_inventory.md     # Raw EO source acquisition guide
│   ├── methodology/analysis_methodology.md
│   └── research/
│       ├── RESEARCH_MANUSCRIPT.md        # Final research paper source
│       ├── PRAVAH360_Research_Manuscript.pdf  # Typeset 13-page manuscript PDF
│       ├── RESEARCH_METHODOLOGY.md       # Technical methodology note
│       ├── PHASE_12_SCIENTIFIC_AUDIT.md  # Independent Phase 12 audit findings
│       ├── REFERENCE_VERIFICATION_REPORT.md  # 19/19 CrossRef DOI verification
│       ├── APPLICATION_REGRESSION_REPORT.md  # Full API & feature audit
│       ├── CODEBASE_CLEANUP_REPORT.md    # Phase 4 dependency & file cleanup log
│       ├── figures/                      # 10 publication 300-DPI PNGs (fig01..fig10)
│       ├── tables/                       # Reproducible CSV outputs (table1..table6)
│       └── literature_review_matrix.{csv,md,xlsx}
├── frontend/
│   ├── index.html, styles.css, app.js    # Bilingual SPA, Leaflet GIS, Globe.gl, AidConnect
│   ├── research_panel.js                 # Live benchmarks modal, click SHAP drawer & What-If simulator
│   ├── translations.js, voice_assistant.js
│   └── overlays/research/                # 8 georeferenced RGBA map overlays + metadata.json
├── scripts/
│   ├── validate_base_data.py             # Mandatory base boundaries/HydroRIVERS/DEM verifier (14 assets)
│   ├── validate_flood_data.py            # Phase 3 EO raster/vector integrity verifier (used by tests)
│   └── research/                         # 12 reproducible acquisition, modeling, audit, figure & data validation scripts
├── tests/                                # 10 automated test modules (115 unittest total; 6 also runnable via pytest)
├── .env.example                          # Secret-free environment template
├── requirements.txt                      # Exact pinned dependencies
└── README.md
```

---

## 7. Installation Instructions (Windows PowerShell / Cross-Platform)

Prerequisites: **Python 3.10–3.14 (64-bit)** and **Git**. No Node.js build step is required.

```powershell
# 1. Clone the repository and check out the research-enhancement branch
git clone <repository-url> pravah-360
cd pravah-360
git checkout research-enhancement

# 2. Create and activate a clean virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install exact pinned dependencies
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt

# 4. Copy environment template (external keys are optional)
Copy-Item .env.example .env
```

*(On Linux/macOS, substitute `.venv/bin/python` and `cp .env.example .env`.)*

---

## 8. Environment Configuration

All variables reside in `.env` (gitignored). See [`.env.example`](.env.example):

| Variable | Required? | Purpose & Default Behavior When Unset |
|---|---|---|
| `GOOGLE_WEATHER_API_KEY` | Optional | Enables Google Weather API live queries; defaults to `API_KEY_NOT_CONFIGURED (dormant)` with regional Open-Meteo/benchmark fallback. |
| `GOOGLE_TTS_API_KEY` / `GOOGLE_CLOUD_API_KEY` | Optional | Enables cloud TTS; defaults cleanly to `browser_synth_fallback` (W3C Web Speech API). |
| `EARTHENGINE_PROJECT`, `CDSE_*`, `NASA_EARTHDATA_*` | Optional | Required **only** when re-running raw GEE/CDSE/NASA acquisition scripts; pre-harmonized COGs and models run offline. |
| `SMTP_*`, `SMS_API_KEY` | Optional | Enables external email/SMS dispatch; simulation workflows log locally without external keys. |

**Corporate Proxy Troubleshooting (Loopback Testing):**
If `HTTP_PROXY` / `HTTPS_PROXY` is set in your shell, HTTP loopback checks to `127.0.0.1` or mock-offline DNS tests (`test_live_monitoring_schemas_repair.py`) can fail with HTTP `502`. Clear proxies before starting the local server or tests:
```powershell
Remove-Item Env:HTTP_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:HTTPS_PROXY -ErrorAction SilentlyContinue
$env:NO_PROXY = "127.0.0.1,localhost"
```

---

## 9. Dataset Provenance & Acquisition Guide

Complete provenance metadata and SHA-256 checksums are stored in [`data/research/dataset_manifest.json`](data/research/dataset_manifest.json) and [`docs/research/DATA_QUALITY_AND_PROVENANCE_REPORT.md`](docs/research/DATA_QUALITY_AND_PROVENANCE_REPORT.md):

| Dataset | Provider | Native Res | Harmonized Role (`165 m` Grid) | License & Availability |
|---|---|---|---|---|
| **Copernicus DEM GLO-30** | ESA | $30\text{ m}$ | Elevation, Slope, Laplacian Curvature (`0.0%` NaN) | Open Access (Copernicus) |
| **MERIT Hydro v1.0.1** | Yamazaki / Univ. Tokyo | $90\text{ m}$ | `HAND`, $\ln(1+\text{UPA})$, `TWI`, `SPI` | Open Research (`ODbL` / academic) |
| **ESA WorldCover v200 (2021)** | European Space Agency | $10\text{ m}$ | `crop_frac`, `built_frac`, `tree_frac`, `water_frac` | CC-BY 4.0 |
| **JRC Global Surface Water v1.4** | EC JRC | $30\text{ m}$ | `jrc_occurrence` (`< 15%` symmetric water mask) | Open Access |
| **ISRIC SoilGrids v2.0** | ISRIC | $250\text{ m}$ | `clay_pct`, `bulk_density` (`9.18%` urban/water mask) | CC-BY 4.0 |
| **Sentinel-1 SAR GRD (Trk19+92)** | ESA Copernicus (GEE) | $10\text{–}30\text{ m}$ | 5 DESC monsoon inundation events (`2020–2024`) | Open Access |
| **Sentinel-2 SR Harmonized** | ESA Copernicus | $10\text{–}20\text{ m}$ | Dry-season `ndvi_dry`/`mndwi_dry` + Jul 2022 optical check | Open Access |
| **UCSB CHIRPS Daily/Pentad** | UCSB | $\approx 5.5\text{ km}$ | 2015–2024 JJAS monsoon precipitation climatology | Public Domain |
| **HydroRIVERS v10** | HydroSHEDS / WWF | Vector | `dist_river_m` & $5\text{ km}$ `drainage_density` | Academic/Research (raw ZIP excluded from handover; acquire from [hydrosheds.org](https://www.hydrosheds.org/)) |
| **WorldPop 2020 UN-Adj** | WorldPop | $1\text{ km}$ | Mass-conserved cell population (`9,316,770` research grid; `9,126,355` legacy baseline) | CC-BY 4.0 |
| **OpenStreetMap** | OSM Contributors | Vector | `1,542` facilities + `8,749` roads (`7,752.53 km`, `3,691` bridges) | ODbL 1.0 |
| **GADM v4.1 Boundaries** | GADM | Vector | 21 Lower Godavari mandal polygons | Non-commercial academic use only (obtain at [gadm.org](https://gadm.org/) for external public redistribution) |

### 9.1 Installing External Data Packages (Required After Fresh `git clone`)

Because large Copernicus GeoTIFFs and third-party boundary/HydroSHEDS vectors are excluded from ordinary Git history, two separate versioned archives supply the complete runtime datasets (while small infrastructure GeoJSONs, `50 m` WorldCover, `1 km` WorldPop, and lightweight JSON manifests are already tracked in Git):

| Archive Package | Contents & Size | Purpose | Target Paths After Extraction | Validation Script |
|---|---|---|---|---|
| **1. `PRAVAH360_Base_App_Data_v1.0.zip`** | `9` files (`123.26 MB` compressed): `4` GADM boundary GeoJSONs (`lower_godavari_mandals.geojson`, `andhra_pradesh_districts.geojson`, `lower_godavari_districts.geojson`, `lower_godavari_study_area.geojson`), `lower_godavari_hydrorivers.geojson`, and `4` raw `30 m` Copernicus DEM tiles | Powers original FastAPI GIS/AHP core (`FloodRiskAssessmentService`, `GeographicIdentificationService`, `/api/v1/boundaries/mandals-geojson`, AidConnect operations) | `data/processed/boundaries/*.geojson`, `data/processed/rivers/*.geojson`, `data/raw/dem/*.tif` | `scripts/validate_base_data.py` (`14/14` total incl. Git-tracked files) |
| **2. `PRAVAH360_Research_Data_v1.0.zip`** | `25` files (`226.76 MB` compressed): `13` harmonized `165 m` GeoTIFF stacks (terrain, LULC/SoilGrids, CHIRPS, S2, hydro distance, WorldPop, mask, `5` S1 flood events, multi-model stack), `4` `.joblib` models, JSONs, `shap_sample_arrays.npz`, `osm_roads_and_bridges.geojson` | Powers Stage 1–12 ML/Hybrid/SHAP XAI endpoints (`/api/data-status`, `/api/raster-analysis`, `/api/v1/research/*`, What-If simulator) | `data/research/{rasters,models,experiments,infrastructure}/` | `scripts/research/validate_research_data.py` (`25/25`) |

*Graceful Missing-Data Behavior:* FastAPI starts cleanly (`GET /health` -> `200`, `GET /` -> `200`) even when either archive is absent. `/api/data-status` accurately reports `"BASE_AND_RESEARCH_DATA_MISSING"`, `"BASE_DATA_MISSING"`, or `"RESEARCH_DATA_MISSING"`, and dependent GIS/research endpoints return structured HTTP `503` diagnostics rather than silent fallbacks or unhandled `500` errors.

*Publication Status Notice:* Both archives (`PRAVAH360_Base_App_Data_v1.0.zip` and `PRAVAH360_Research_Data_v1.0.zip`) and their `.sha256` sidecars have been built, verified, and packaged locally alongside `PRAVAH360_Final_Handover.zip`, **but have not yet been uploaded/published to GitHub Releases**. Place both `.zip` files in your repository root (or download them once the `base-app-data-v1.0` and `research-data-v1.0` GitHub Releases are published) and run:

```powershell
# 1. Verify SHA-256 checksums of the local (or downloaded) archives
(Get-FileHash PRAVAH360_Base_App_Data_v1.0.zip -Algorithm SHA256).Hash
# Expected: 66899501B5AC681E0A29082664FCBC09328E02CEFFB32AC2B73669B9193EB886

(Get-FileHash PRAVAH360_Research_Data_v1.0.zip -Algorithm SHA256).Hash
# Expected: EB9F0176E2D5B6BB0757913EA8105EC6BDE0B2CC65B8A1DF32E0C392C215A32D

# 2. Extract both archives into the repository root (preserves exact data/ subdirectories)
Expand-Archive -Path PRAVAH360_Base_App_Data_v1.0.zip -DestinationPath . -Force
Expand-Archive -Path PRAVAH360_Research_Data_v1.0.zip -DestinationPath . -Force
# Cross-platform alternative:
#   .\.venv\Scripts\python.exe -m zipfile -e PRAVAH360_Base_App_Data_v1.0.zip .
#   .\.venv\Scripts\python.exe -m zipfile -e PRAVAH360_Research_Data_v1.0.zip .

# 3. Validate both installed datasets (checksums checked against Git-tracked manifests)
.\.venv\Scripts\python.exe scripts/validate_base_data.py
.\.venv\Scripts\python.exe scripts/research/validate_research_data.py
```

*(Note: Once uploaded to `github.com/Harini-0111/pravah-360/releases`, the prospective release URLs correspond to tags `base-app-data-v1.0` and `research-data-v1.0`. Additionally, running the full offline `tests/test_flood_data_validation.py` Phase 3 raw-file check requires `data/raw/{landcover,population,rainfall}/` and `data/processed/dem/` included in `PRAVAH360_Final_Handover.zip` or acquired per [`docs/datasets/dataset_inventory.md`](docs/datasets/dataset_inventory.md).)*

---

## 10. Model Methodology

Implemented in [`scripts/research/mcdm_methods.py`](scripts/research/mcdm_methods.py) and [`scripts/research/run_flood_experiments.py`](scripts/research/run_flood_experiments.py) (details in [`docs/research/RESEARCH_METHODOLOGY.md`](docs/research/RESEARCH_METHODOLOGY.md)):

- **16 VIF-Screened Physical Features (`VIF <= 5.796`):** `elevation`, `slope`, `curvature`, `hand`, `upa_log`, `twi`, `spi`, `dist_river_m`, `drainage_density`, `crop_frac`, `built_frac`, `clay_pct`, `bulk_density`, `ndvi_dry`, `mndwi_dry`, `rain_monsoon_mean_mm`. Zero SAR bands enter predictors.
- **MCDM Baselines:** Legacy approved 5-factor `AHP_5Factor` (`Elevation 25%, River Proximity 25%, Slope 20%, Land Cover 15%, Historical Hazard 15%`, $\text{CR}=0.000134$), 8-factor Saaty `AHP` ($\text{CR}=0.003106$), bounded `[1, 10]` ratio `SAW`, `TOPSIS`, and inverted `VIKOR` (`1 - Q`), with $\pm 20\%$ OAT weight sensitivity.
- **ML & Hybrid Learners:** `Naive_Bayes`, `Logistic_Regression`, `Decision_Tree_NBTree`, `Random_Forest`, `XGBoost`, `LightGBM`, `Hybrid_MCDM_XGB` (20-feature concatenation), and `Hybrid_MCDM_Ensemble` (equal-weight mean consensus of `Hybrid_MCDM_XGB + LightGBM + Random_Forest`). Training-fold-only `SimpleImputer(strategy="median")`, `StandardScaler`, and isotonic calibration.
- **Explainable AI:** Exact `shap.TreeExplainer` computed globally (`2,000` points) and live on-demand per map coordinate or What-If slider profile.

---

## 11. Validation Methodology

- **Sampling Protocol ($N=8,000$):** `4,000` multi-event SAR flood points + `4,000` clean dry points separated by a **`495 m` (3-pixel) exclusion buffer** and **symmetric `JRC Occurrence < 15%`** water masking on both classes (`seed=42`).
- **Four Complementary Validation Regimes:**
  1. **Stratified 5-Fold Random CV** (quantifies spatial-autocorrelation inflation).
  2. **5-Fold Spatial Block `GroupKFold`** across 5 contiguous K-Means geographic blocks (`2 km` border-guard checked: `AUC = 0.9806 ± 0.0120`).
  3. **Chronological Forward Validation** (`2020_aug + 2022_jul -> unseen future 2023_jul + 2024_jul`) & **Cross-Basin Spatio-Temporal Validation** (`East >= 81.77°E in 2020+2022 -> unseen West <= 81.73°E in 2023+2024`).
  4. **Retrospective Held-Out-Event Validation** (`2020_aug + 2023_jul + 2024_jul -> 2022_jul`; explicitly not labeled future forecasting because `2023/2024` follow `2022_jul`).
- **Uncertainty & Significance:** 5-fold `Mean ± SD`, `1,000`-resample Bootstrap 95% CIs (`seed=123`), 10-bin Expected Calibration Error (`ECE`), Brier score, and exact two-sided McNemar tests (`binomtest`).

---

## 12. Corrected Phase 12 Research Results

All metrics match [`docs/research/tables/table1_model_comparison_spatial_cv.csv`](docs/research/tables/table1_model_comparison_spatial_cv.csv)–[`table6`](docs/research/tables/table6_vif_multicollinearity.csv) and [`data/research/experiments/research_experiments_report.json`](data/research/experiments/research_experiments_report.json):

| Model | Family | Random CV AUC | Spatial Block AUC (95% CI) | Fold Mean ± SD | PR-AUC | F1 | MCC | Brier | ECE |
|---|---|---:|---|---|---|---|---|---|---|
| **`Hybrid_MCDM_Ensemble`** | Hybrid | `0.9933` | **`0.9865`** (`0.9846–0.9883`) | **`0.9815 ± 0.0112`** | **`0.9854`** | `0.9386` | `0.8768` | `0.0442` | **`0.0085`** |
| **`Random_Forest`** | ML | `0.9921` | `0.9864` (`0.9843–0.9883`) | `0.9811 ± 0.0125` | `0.9851` | **`0.9414`** | **`0.8828`** | **`0.0439`** | `0.0245` |
| **`XGBoost`** | ML | **`0.9934`** | `0.9856` (`0.9835–0.9875`) | `0.9810 ± 0.0106` | `0.9844` | `0.9384` | `0.8763` | `0.0473` | `0.0230` |
| `LightGBM` | ML | `0.9933` | `0.9854` (`0.9830–0.9874`) | `0.9803 ± 0.0110` | `0.9841` | `0.9400` | `0.8798` | `0.0472` | `0.0260` |
| `Hybrid_MCDM_XGB` | Hybrid | `0.9932` | `0.9848` (`0.9827–0.9867`) | `0.9795 ± 0.0118` | `0.9838` | `0.9357` | `0.8710` | `0.0488` | `0.0259` |
| `Logistic_Regression` | ML | `0.9854` | `0.9769` (`0.9735–0.9798`) | `0.9608 ± 0.0309` | `0.9679` | `0.9277` | `0.8537` | `0.0540` | `0.0128` |
| `Decision_Tree_NBTree` | ML | `0.9851` | `0.9759` (`0.9730–0.9789`) | `0.9645 ± 0.0094` | `0.9724` | `0.9265` | `0.8523` | `0.0565` | `0.0274` |
| `Naive_Bayes` | ML | `0.9659` | `0.9611` (`0.9568–0.9652`) | `0.9349 ± 0.0442` | `0.9397` | `0.9084` | `0.8116` | `0.0935` | `0.0937` |
| `AHP_5Factor` | MCDM | `0.9583` | `0.9583` (`0.9537–0.9626`) | `0.9318 ± 0.0439` | `0.9443` | `0.7594` | `0.4734` | `0.1892` | `0.2719` |
| `SAW` | MCDM | `0.9469` | `0.9469` (`0.9421–0.9521`) | `0.9146 ± 0.0588` | `0.9277` | `0.8402` | `0.6684` | `0.1480` | `0.2223` |
| `AHP` (8-Factor) | MCDM | `0.8857` | `0.8857` (`0.8788–0.8924`) | `0.8657 ± 0.0725` | `0.8559` | `0.6890` | `0.2261` | `0.2541` | `0.2495` |
| `TOPSIS` | MCDM | `0.8627` | `0.8627` (`0.8551–0.8701`) | `0.8401 ± 0.0829` | `0.8328` | `0.6796` | `0.1713` | `0.2949` | `0.2889` |
| `VIKOR` | MCDM | `0.7713` | `0.7713` (`0.7615–0.7816`) | `0.7768 ± 0.1234` | `0.7068` | `0.7025` | `0.2835` | `0.2463` | `0.1854` |

- **Statistical Significance (McNemar):** `XGBoost` significantly outperforms 8-factor `AHP` ($p < 10^{-6}$) and `SAW` ($p < 10^{-6}$). Differences among top tree learners are **not statistically significant** (`XGBoost vs Random_Forest` $p = 0.0520$; vs `LightGBM` $p = 0.2232$; vs `Hybrid_MCDM_Ensemble` $p = 0.9122$), whereas consensus ensembling lowers `ECE` by ~`63%` (`0.0230 -> 0.0085`).
- **Temporal & Spatio-Temporal Generalization (`table3`):** Chronological Forward (`Hybrid_MCDM_XGB = 0.9869`, `XGBoost = 0.9868`), Cross-Basin (`Random_Forest = 0.9797`, `XGBoost = 0.9796`), Retrospective Held-Out `2022_jul` (`XGBoost = 0.9663`).
- **SHAP Global Ranking (`table4`):** `elevation` (`21.96%`), `crop_frac` (`20.10%`), `mndwi_dry` (`10.67%`), `hand` (`10.51%`), `ndvi_dry` (`10.20%`), `slope` (`5.17%`), `rain_monsoon_mean_mm` (`4.56%`), `clay_pct` (`2.98%`).
- **Multi-Event SAR (`2020–2024`):** `2020_aug` `981.95 km²` | `2022_jul` `1,246.50 km²` | `2023_jul` `1,425.17 km²` | `2024_jul` `1,864.34 km²` | `2024_sep` `417.39 km²`.

---

## 13. API Endpoints

- **Compatibility & Health:** `GET /`, `GET /health`, `GET /api/data-status`, `GET /api/raster-analysis?lat=16.78&lon=81.88`, `GET /api/v1/boundaries/mandals-geojson`
- **Research & XAI (`/api/v1/research/*`):**
  - `GET /api/v1/research/data-status` — harmonized grid, dataset provenance & model readiness
  - `GET /api/v1/research/benchmarks` — all 13 models, ROC/PR/calibration curves, McNemar tests, ablation, SHAP & temporal regimes
  - `GET /api/v1/research/sar-events` — 2020–2024 same-track SAR inundation series & S2 validation + Leaflet overlay bounds
  - `GET /api/v1/research/mandals-exposure` — 21-mandal WorldPop + OSM road/bridge exposure & composite DSS priority tiering
  - `GET /api/v1/research/explain-point?lat=...&lon=...` — live `TreeExplainer` SHAP drivers, multi-model scores & SAR pixel history
  - `POST /api/v1/research/predict-scenario` — interactive What-If XGBoost + SHAP inference
- **Auth, GIS, Monitoring & Operations:** `/api/v1/auth/{register,login,session,logout}`, `/api/v1/geographic/identify-point`, `/api/v1/risk/*`, `/api/v1/infrastructure/facilities`, `/api/v1/monitoring/{health,ap-disaster-alerts,river-stages}`, `/api/v1/operations/*`, `/api/v1/community/hazards*`, `/api/v1/events/historical`, `/api/v1/emergency/helplines`, `POST /api/v1/voice/tts`.

Full schema documentation: [`docs/api/api_reference.md`](docs/api/api_reference.md).

---

## 14. Application Execution & Operational Data Classification

### Start Backend & Frontend (Single Unified Server)
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
Open [`http://127.0.0.1:8000`](http://127.0.0.1:8000) in any modern browser (the SPA is served statically by FastAPI at `/` with zero separate frontend build needed). Interactive Swagger UI: [`http://127.0.0.1:8000/docs`](http://127.0.0.1:8000/docs).

### Reproduce Research Experiments, Figures & Manuscript PDF
```powershell
.\.venv\Scripts\python.exe scripts/research/run_flood_experiments.py
.\.venv\Scripts\python.exe scripts/research/generate_research_figures.py
.\.venv\Scripts\python.exe scripts/research/export_manuscript_pdf.py
```

### Operational Data Provenance Classification (Strict Non-Conflation Policy)

| Data Tier | Features / Modules | Ground Truth Nature |
|---|---|---|
| **Historical EO & Benchmark Data** | `2020–2024` Sentinel-1 SAR footprints, Copernicus GLO-30, MERIT Hydro, WorldCover, SoilGrids, CHIRPS, WorldPop 2020, OSM lifelines, legacy `/api/v1/prediction/validation-report` | Static/historical observations & experimental benchmarks; static susceptibility does **not** predict live flood depth/arrival time. |
| **External Live Feeds (Key/Network Dependent)** | APSDMA / NDMA SACHET alert poller (`live_monitoring_service.py`), Open-Meteo probe, optional `GOOGLE_WEATHER_API_KEY` & `GOOGLE_TTS_API_KEY` | Live REST ingestion with explicit freshness auditing (`LIVE`, `CACHED`, `STALE`, `API_KEY_NOT_CONFIGURED`) and offline fallback. |
| **Simulated Operations & Stored Gauges** | CWC/WRD river gauge stage updates (`CWC-DWL-01` etc.), Cyclone Murasu / Cyclone Arnab replays, Emergency advisory & AidConnect resource dispatch transitions, academic RAPI integer knapsack formulation | Software simulation workflows & stored authoritative benchmarks; **not** connected to live government agency telemetry or IoT SCADA hardware. |

---

## 15. Test Execution

```powershell
# Recommended: clear proxy variables for loopback and mock-offline DNS tests
Remove-Item Env:HTTP_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:HTTPS_PROXY -ErrorAction SilentlyContinue
$env:NO_PROXY = "127.0.0.1,localhost"

# 1. Research validation suite (FastAPI TestClient + MCDM/manifest/API verification)
.\.venv\Scripts\python.exe -m pytest tests/test_research_enhancement.py -v

# 2. Live server tests (start uvicorn on 127.0.0.1:8000 first, then run):
.\.venv\Scripts\python.exe -m unittest tests/test_emergency_intelligence_enhancements.py -v

# 3. Remaining offline unit & EO data validation suites:
.\.venv\Scripts\python.exe -m unittest tests/test_ahp_consistency_and_weights.py tests/test_alert_freshness_lifecycle.py tests/test_flood_data_validation.py tests/test_flood_risk_assessment.py tests/test_geographic_identification.py tests/test_live_monitoring_schemas_repair.py tests/test_pravah_auth.py tests/test_weather_and_location_service.py tests/test_research_enhancement.py
```

*Note on memory:* Running `tests/test_flood_data_validation.py` loads the uncompressed `36,000 × 36,000` WorldCover 10m tile (`~1.3 GB` in RAM); execute it while no other memory-heavy Uvicorn server process is holding the full research stack to avoid transient OS allocation pressure.

---

## 16. Known Limitations

1. **Sentinel-1 SAR Omission Relative to Sentinel-2 Water & Monsoon Cloud Cover:** Against July–August 2022 clear-sky Sentinel-2 optical water (`62.26%` cloud-free coverage across flat basin pixels, implying `37.74%` monsoon optical cloud omission), Descending C-band SAR detections achieved high **`Precision = 82.81%`** (`17.19%` commission) but modest **`IoU = 0.3597`** (`Recall = 38.88%`, **`61.12%` SAR omission error**). Diagnostic decomposition (`audit_phase12_diagnostics.py`) confirms **`89.65%` of optical water pixels missed by SAR lie on flooded monsoon paddy cropland** where median $\Delta\text{VH} = -1.93\text{ dB}$ falls just short of the conservative `-2.0 dB` change threshold due to wet pre-monsoon paddies and emergent stalk double-bounce (SAR recall rises to **`59.02%`** on deeper open optical water `MNDWI > 0.25`).
2. **Slope-Domain & Dry-Optical Sensitivity:** Enforcing `slope < 5°` symmetrically on both flood and dry pixels lowers `XGBoost` spatial AUC from `0.9856` to `0.9768` (`0.9741 ± 0.0096` fold mean), and removing dry-season optical/crop predictors (`ndvi_dry`, `mndwi_dry`, `crop_frac`, `built_frac`) yields **`0.9586`** (`0.9463 ± 0.0179` fold mean), bounding pure hydro-geomorphic discrimination.
3. **Resolution & Native Masks:** CHIRPS precipitation has $0.05^\circ$ ($\approx 5.5\text{ km}$) native pixels, WorldPop (`1 km`) uses mass-preserving re-gridding, and SoilGrids (`250 m`) masks `9.18%` urban/river pixels (imputed cleanly inside ML training folds).
4. **Unsupervised MCDM Bounds & Missing Field Depth:** MCDM `[0.5, 99.5]` percentile normalization uses basin-wide raster quantiles; physical GNSS/RTK flood-depth validation and hydrodynamic 2D velocity modeling remain future work alongside GloFAS ensemble integration.
5. **Simulated Operations:** Stored CWC gauge benchmarks, dormant `GOOGLE_WEATHER_API_KEY`, and simulated emergency resource workflows do not replace official agency telemetry.

---

## 17. Academic Project Information & License

- **Institution:** Sri Vasavi Engineering College (Autonomous), Pedatadepalli, Tadepalligudem, Andhra Pradesh, India.
- **Department:** Department of Computer Science and Engineering (Artificial Intelligence), B.Tech 2025–2026.
- **Team Members:** P. Harini (`23A81A4348`), P. Likhitha (`23A81A4349`), D. J.S.L.P.Durga (`23A81A4311`), K. Mokshagna Sai Teja (`23A81A4321`).
- **Supervisor:** Mr. M. V. Raghavendra Rao, M.Tech., (Ph.D.) | **HoD:** Dr. G. Loshma, Ph.D. | **Principal:** Dr. Ch. Rambabu, Ph.D.
- **License:** Source code released under [`LICENSE`](LICENSE) (MIT); satellite and vector datasets follow Copernicus, ESA CC-BY 4.0, WorldPop CC-BY 4.0, HydroSHEDS, and OpenStreetMap ODbL 1.0 terms.
