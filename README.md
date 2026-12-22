<div align="center">

# PRAVAH 360
### *Explainable Geospatial AI for Flood Risk & Impact Assessment with Emergency Decision Support*

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.14-blue.svg?style=flat&logo=python)](https://www.python.org/)
[![Leaflet](https://img.shields.io/badge/2D%20GIS-Leaflet%201.9.4-199900.svg?style=flat&logo=leaflet)](https://leafletjs.com/)
[![Three.js](https://img.shields.io/badge/3D%20Globe-Three.js%20r128-000000.svg?style=flat&logo=three.js)](https://threejs.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

*Multi-Source Geospatial Flood Intelligence, Comparative Modeling & Explainable Decision Support*
**Study Region:** Lower Godavari Basin & Delta (21 GADM Mandals), Andhra Pradesh, India (`16.30°–18.02° N`, `80.84°–82.62° E`)

</div>

---

## 1. Overview & Research Problem

**PRAVAH 360** integrates a FastAPI web GIS platform and bilingual (English / Telugu) operational workspace with a scientifically audited Earth Observation (EO) modeling pipeline for **21 GADM v4.1 mandals** across Dr. B.R. Ambedkar Konaseema, East Godavari, and West Godavari / Eluru districts in Andhra Pradesh, India.

Grounded in comparative foundations from Khosravi et al. (2019) (*Journal of Hydrology*, `10.1016/j.jhydrol.2019.03.073`) and 18 additional CrossRef-verified studies (`2022–2026`), the research addresses five common methodological gaps in monsoonal delta flood modeling:

1. **Spatial Autocorrelation Leakage:** Random 70:30 pixel splits inflate test AUC via spatial proximity; prevented via `5`-fold Spatial Block `GroupKFold`, chronological forward, and cross-basin validation.
2. **Asymmetric Masking Bias:** Eliminates uneven permanent-water cutoffs via **symmetric `JRC Occurrence < 15%`** masking, a `495 m` non-flood sampling buffer, and explicit `slope < 5°` / dry-optical ablation checks.
3. **Unmatched SAR Baselines:** Replaces single-date Ascending Track 129 (`31.41%` Track 92 legacy coverage) with same-track Descending **Tracks 19 & 92** across five monsoon events (`2020–2024`).
4. **Heuristic Linear MCDM Bias:** Diagnoses why positive rainfall weighting inflates linear MCDM (`AHP`/`TOPSIS`) susceptibility on steeper Eastern Ghats uplands (`Addatigala`, `RampaChodavaram`) relative to flood-prone delta lowlands.
5. **Uncalibrated Probabilities & Disconnected Infrastructure:** Evaluates `ECE` and `Brier` reliability, `1,000`-resample Bootstrap 95% CIs, exact McNemar tests, and spatial exposure against **`8,749` OpenStreetMap road/bridge segments (`7,752.53 km`, `3,691` bridges)**, `1,542` critical facilities, and WorldPop demographics.

---

## 2. Key Contributions & Features

- **Harmonized `165 m` Multi-Source Data Cube (`1147 × 1187`, `0.0%` NaN):** Fuses 16 VIF-screened (`VIF <= 5.796`) physical predictors from Copernicus DEM GLO-30, MERIT Hydro (`HAND`, `TWI`, `SPI`, `UPA`), WorldCover 2021, SoilGrids v2.0, CHIRPS, Sentinel-2, and HydroRIVERS, with zero SAR bands leaking into predictors.
- **Comparative 13-Model Benchmark & `TreeExplainer` SHAP:** Benchmarks `5` MCDM models (`AHP_5Factor` [`25%/25%/20%/15%/15%`, $\text{CR}=0.000134$], 8-factor `AHP` [$\text{CR}=0.003106$], `SAW`, `TOPSIS`, `VIKOR`), `6` ML classifiers (`Naive_Bayes`, `Logistic_Regression`, `Decision_Tree_NBTree`, `Random_Forest`, `XGBoost`, `LightGBM`), and `2` Hybrid MCDM+ML architectures.
- **Full-Stack Web GIS & Decision Support SPA:** Interactive 2D Leaflet GIS Explorer (`8` SAR & susceptibility overlays), 3D Globe.gl view, live pixel-level and custom What-If **SHAP** attributions, 21-mandal exposure priority ranking, SQLite PBKDF2 RBAC auth, AidConnect SOS, bilingual Telugu/English Web Speech TTS, and CWC/APSDMA alert monitoring.

---

## 3. System Architecture & Technology Stack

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

Detailed diagrams & specs: [`docs/architecture/system_architecture.md`](docs/architecture/system_architecture.md) · [`report_diagrams/`](report_diagrams/) · [`docs/methodology/analysis_methodology.md`](docs/methodology/analysis_methodology.md)

- **Backend:** FastAPI (`0.162.0`), Uvicorn (`0.54.0`), Pydantic (`2.14.2`), SQLite PBKDF2 Auth (`data/users.db`).
- **Geospatial & ML/XAI:** NumPy, Pandas, SciPy, Shapely, Tifffile, Imagecodecs, h5py, PyShp, Scikit-learn (`1.9.1`), XGBoost (`3.4.1`), LightGBM (`4.7.0`), SHAP (`0.54.1`), Joblib.
- **Frontend & Testing:** Vanilla HTML5/ES6+/CSS3 (no Node bundler), Leaflet `1.9.4`, Globe.gl / Three.js, Web Speech API (`en-IN` / `te-IN`), `unittest`, `pytest`.

---

## 4. Repository Structure

```text
pravah-360/
├── .github/workflows/ci.yml              # CI test workflow
├── backend/app/                          # FastAPI main.py, endpoints.py, schemas/, services/
├── data/
│   ├── metadata/                         # Dataset & base-app integrity manifests
│   ├── processed/                        # Clipped WorldCover 50m, WorldPop, OSM points (+ extracted Base vectors)
│   ├── reference/                        # Historical Lower Godavari flood event records
│   └── research/                         # JSON manifests & SNAPSHOT_MANIFEST.json (+ extracted Research COGs/models)
├── docs/
│   ├── api/api_reference.md              # Complete REST & research endpoint reference
│   ├── architecture/system_architecture.md
│   ├── datasets/dataset_inventory.md     # Raw EO acquisition guide
│   └── research/                         # Manuscript (.md/.pdf), methodology, Phase 12 audit, figures/, tables/
├── frontend/                             # Bilingual SPA, GIS Explorer, research_panel.js & 8 map overlays
├── report_diagrams/                      # Architecture, DFD & sequence diagrams (300 DPI PNGs)
├── scripts/                              # validate_base_data.py, validate_flood_data.py & research/ pipeline
├── tests/                                # 10 test modules (115 unittest cases; 6 also runnable via pytest)
├── .env.example                          # Secret-free configuration template
└── requirements.txt                      # Pinned Python dependencies
```

---

## 5. Installation & Configuration

Prerequisites: **Python 3.10–3.14 (64-bit)** and **Git**.

```powershell
# 1. Clone and check out the research-enhancement branch
git clone <repository-url> pravah-360
cd pravah-360
git checkout research-enhancement

# 2. Create and activate virtual environment, then install dependencies
python -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt

# 3. Copy environment template (external API keys are optional)
Copy-Item .env.example .env
```

*(Linux/macOS: use `.venv/bin/python`, `.venv/bin/pip`, and `cp .env.example .env`.)*

All optional environment keys (`GOOGLE_WEATHER_API_KEY`, `GOOGLE_TTS_API_KEY`, `EARTHENGINE_PROJECT`, `CDSE_*`, `NASA_EARTHDATA_*`, `SMTP_*`) live in [`.env.example`](.env.example). When unset, Weather falls back to regional benchmark summaries, TTS uses browser speech synthesis (`browser_synth_fallback`), and pre-harmonized COGs run fully offline. If an outbound corporate proxy (`HTTP_PROXY`/`HTTPS_PROXY`) intercepts loopback `127.0.0.1` traffic, clear proxy variables and set `$env:NO_PROXY = "127.0.0.1,localhost"` before running local checks.

---

## 6. External Data Packages & Validation

Large GeoTIFFs and third-party boundary/hydrography vectors are excluded from ordinary Git history across two versioned archives (while small infrastructure GeoJSONs, `50 m` WorldCover, `1 km` WorldPop, and JSON manifests remain tracked in Git):

| Archive Package | Contents & Size | Purpose | Extraction Targets | Validation Script |
|---|---|---|---|---|
| **1. `PRAVAH360_Base_App_Data_v1.0.zip`** | `9` files (`123.26 MiB`): `4` GADM boundary GeoJSONs (`lower_godavari_mandals.geojson`, `andhra_pradesh_districts.geojson`, `lower_godavari_districts.geojson`, `lower_godavari_study_area.geojson`), `lower_godavari_hydrorivers.geojson`, `4` `30 m` Copernicus DEM tiles | Powers original FastAPI GIS/AHP core (`FloodRiskAssessmentService`, `GeographicIdentificationService`, `/api/v1/boundaries/mandals-geojson`, AidConnect) | `data/processed/boundaries/*.geojson`, `data/processed/rivers/*.geojson`, `data/raw/dem/*.tif` | [`scripts/validate_base_data.py`](scripts/validate_base_data.py) (`14/14`) |
| **2. `PRAVAH360_Research_Data_v1.0.zip`** | `25` files (`226.76 MiB`): `13` harmonized `165 m` GeoTIFF stacks, `4` `.joblib` models, JSONs, `shap_sample_arrays.npz`, `osm_roads_and_bridges.geojson` | Powers Stage 1–12 ML/Hybrid/SHAP endpoints (`/api/data-status`, `/api/raster-analysis`, `/api/v1/research/*`) | `data/research/{rasters,models,experiments,infrastructure}/` | [`scripts/research/validate_research_data.py`](scripts/research/validate_research_data.py) (`25/25`) |

> **Graceful Missing-Data Behavior:** FastAPI boots cleanly (`GET /health` -> `200`, `GET /` -> `200`) even without external archives installed. `/api/data-status` accurately reports `"BASE_AND_RESEARCH_DATA_MISSING"`, `"BASE_DATA_MISSING"`, or `"RESEARCH_DATA_MISSING"`, and dependent GIS/research endpoints return structured HTTP `503` diagnostics rather than silent fallbacks or unhandled `500` errors.

> **Publication Status Notice:** Both archives and their `.sha256` sidecars have been built and verified **locally** (`PRAVAH360_Final_Handover.zip` also bundles the self-contained offline reviewer snapshot), **and have not yet been uploaded to GitHub Releases**. Place both `.zip` files in the repository root (or download them once `base-app-data-v1.0` and `research-data-v1.0` are published under `github.com/Harini-0111/pravah-360/releases`) and run:

```powershell
# 1. Verify SHA-256 checksums
(Get-FileHash PRAVAH360_Base_App_Data_v1.0.zip -Algorithm SHA256).Hash
# Expected: 66899501B5AC681E0A29082664FCBC09328E02CEFFB32AC2B73669B9193EB886

(Get-FileHash PRAVAH360_Research_Data_v1.0.zip -Algorithm SHA256).Hash
# Expected: EB9F0176E2D5B6BB0757913EA8105EC6BDE0B2CC65B8A1DF32E0C392C215A32D

# 2. Extract into repository root (cross-platform: python -m zipfile -e <zip> .)
Expand-Archive -Path PRAVAH360_Base_App_Data_v1.0.zip -DestinationPath . -Force
Expand-Archive -Path PRAVAH360_Research_Data_v1.0.zip -DestinationPath . -Force

# 3. Validate installed data manifests & SHA-256 integrity
.\.venv\Scripts\python.exe scripts/validate_base_data.py
.\.venv\Scripts\python.exe scripts/research/validate_research_data.py
```

*(Note: Running [`tests/test_flood_data_validation.py`](tests/test_flood_data_validation.py) additionally checks raw EO archives in `data/raw/{landcover,population,rainfall}/` and `data/processed/dem/` included in the offline handover bundle or acquired via [`docs/datasets/dataset_inventory.md`](docs/datasets/dataset_inventory.md).)*

---

## 7. Representative Research Findings

All metrics match [`table1_model_comparison_spatial_cv.csv`](docs/research/tables/table1_model_comparison_spatial_cv.csv)–[`table6`](docs/research/tables/table6_vif_multicollinearity.csv) ($N = 8,000$ stratified pixels; `495 m` dry buffer; symmetric `JRC < 15%`):

| Representative Model | Family | Random CV AUC | Spatial Block AUC (95% CI) | F1 | MCC | ECE |
|---|---|---:|---|---|---|---|
| **`Hybrid_MCDM_Ensemble`** | Hybrid | `0.9933` | **`0.9865`** (`0.9846–0.9883`) | `0.9386` | `0.8768` | **`0.0085`** |
| **`Random_Forest`** | ML | `0.9921` | `0.9864` (`0.9843–0.9883`) | **`0.9414`** | **`0.8828`** | `0.0245` |
| **`XGBoost`** | ML | **`0.9934`** | `0.9856` (`0.9835–0.9875`) | `0.9384` | `0.8763` | `0.0230` |
| `LightGBM` | ML | `0.9933` | `0.9854` (`0.9830–0.9874`) | `0.9400` | `0.8798` | `0.0260` |
| `AHP_5Factor` | MCDM | `0.9583` | `0.9583` (`0.9537–0.9626`) | `0.7594` | `0.4734` | `0.2719` |
| `AHP` (8-Factor) | MCDM | `0.8857` | `0.8857` (`0.8788–0.8924`) | `0.6890` | `0.2261` | `0.2495` |

*Diagnostic note: `Random CV AUC` is shown strictly for diagnostic comparison to illustrate spatial autocorrelation optimism; spatial block, chronological forward, and cross-basin validation represent the meaningful generalization assessments.*

- **Statistical Significance & Generalization:** `XGBoost` significantly outperforms linear 8-factor `AHP` and `SAW` (McNemar $p < 10^{-6}$), while differences among top tree learners are not significant (`XGBoost` vs. `Random_Forest` $p = 0.0520$; vs. `LightGBM` $p = 0.2232$; vs. `Hybrid_MCDM_Ensemble` $p = 0.9122$). Ensembling reduces `ECE` by ~`63%` (`0.0230 -> 0.0085`). Strong generalization holds under **Chronological Forward** (`2020+2022 -> 2023+2024`: `0.9869`), **Cross-Basin** (`East -> West`: `0.9797`), and **Retrospective Held-Out** (`2022_jul`: `0.9663`) validation.
- **Explainability & Multi-Event SAR (`2020–2024`):** TreeExplainer SHAP ranks `elevation` (`21.96%`), `crop_frac` (`20.10%`), `mndwi_dry` (`10.67%`), and `hand` (`10.51%`) highest. Same-track SAR flood extents span `981.95 km²` (`2020_aug`), `1,246.50 km²` (`2022_jul`), `1,425.17 km²` (`2023_jul`), `1,864.34 km²` (`2024_jul`), and `417.39 km²` (`2024_sep`).

Full analysis, complete 13-model tables, 300-DPI figures, and CrossRef audits: [`RESEARCH_MANUSCRIPT.md`](docs/research/RESEARCH_MANUSCRIPT.md) · [`PRAVAH360_Research_Manuscript.pdf`](docs/research/PRAVAH360_Research_Manuscript.pdf) · [`RESEARCH_METHODOLOGY.md`](docs/research/RESEARCH_METHODOLOGY.md) · [`PHASE_12_SCIENTIFIC_AUDIT.md`](docs/research/PHASE_12_SCIENTIFIC_AUDIT.md) · [`REFERENCE_VERIFICATION_REPORT.md`](docs/research/REFERENCE_VERIFICATION_REPORT.md) · [`FINAL_RESEARCH_ENHANCEMENT_REPORT.md`](docs/FINAL_RESEARCH_ENHANCEMENT_REPORT.md)

---

## 8. Running & Testing PRAVAH 360

### Start Web App & Reproduce Research Pipeline
```powershell
# Start unified FastAPI backend + SPA frontend (http://127.0.0.1:8000 | Swagger: /docs)
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

# Optional: rerun full experiments, 300-DPI figures, and manuscript PDF export
.\.venv\Scripts\python.exe scripts/research/run_flood_experiments.py
.\.venv\Scripts\python.exe scripts/research/generate_research_figures.py
.\.venv\Scripts\python.exe scripts/research/export_manuscript_pdf.py
```

Key endpoints documented in [`docs/api/api_reference.md`](docs/api/api_reference.md): `/health`, `/api/data-status`, `/api/raster-analysis`, `/api/v1/research/{data-status,benchmarks,sar-events,mandals-exposure,explain-point,predict-scenario}`, `/api/v1/boundaries/mandals-geojson`, `/api/v1/risk/*`, `/api/v1/auth/*`, `/api/v1/operations/*`, and `/api/v1/monitoring/*`.

### Automated Tests
```powershell
# Research API, MCDM & manifest tests (pytest, 6 tests)
.\.venv\Scripts\python.exe -m pytest tests/test_research_enhancement.py -v

# Live emergency tests (start uvicorn on 127.0.0.1:8000 first; 9 tests)
.\.venv\Scripts\python.exe -m unittest tests/test_emergency_intelligence_enhancements.py -v

# Offline regression & EO data validation suites (100 tests; close heavy uvicorn processes first for ~1.3 GB WorldCover 10m RAM check)
.\.venv\Scripts\python.exe -m unittest tests/test_ahp_consistency_and_weights.py tests/test_alert_freshness_lifecycle.py tests/test_flood_data_validation.py tests/test_flood_risk_assessment.py tests/test_geographic_identification.py tests/test_live_monitoring_schemas_repair.py tests/test_pravah_auth.py tests/test_weather_and_location_service.py
```

### Operational Data Provenance Distinction
- **Historical EO & Benchmarks:** `2020–2024` SAR footprints, `165 m` predictors, WorldPop baselines (`9,316,770` research / `9,126,355` legacy), and OSM lifelines measure susceptibility/exposure, not live flood depth.
- **External Live Feeds (Network/Key Dependent):** APSDMA/NDMA SACHET poller and optional `GOOGLE_WEATHER_API_KEY` / `GOOGLE_TTS_API_KEY` carry explicit freshness auditing (`LIVE`, `CACHED`, `STALE`, `API_KEY_NOT_CONFIGURED`).
- **Simulated Operations & Stored Gauges:** CWC/WRD river gauge updates, Cyclone Murasu/Arnab replays, and AidConnect/emergency dispatch states are software workflows and stored benchmarks, not live agency SCADA telemetry.

---

## 9. Known Limitations

1. **Sentinel-1 SAR Omission vs. Sentinel-2 Water & Monsoon Clouds:** Against July–August 2022 clear-sky Sentinel-2 optical water (`62.26%` cloud-free basin coverage; `37.74%` cloud omission), Descending C-band SAR achieved `Precision = 82.81%` (`17.19%` commission) with `IoU = 0.3597` (`Recall = 38.88%`, `61.12%` SAR omission). Diagnostic checks (`audit_phase12_diagnostics.py`) confirm `89.65%` of missed optical water sits on flooded monsoon paddy cropland (median $\Delta\text{VH} = -1.93\text{ dB}$ vs. `-2.0 dB` threshold; recall rises to `59.02%` on open optical water `MNDWI > 0.25`).
2. **Slope-Domain & Dry-Optical Sensitivity:** Restricting `slope < 5°` on both classes lowers `XGBoost` spatial AUC from `0.9856` to `0.9768` (`0.9741 ± 0.0096` fold mean), and excluding optical/cropland indices yields `0.9586` (`0.9463 ± 0.0179`), bounding pure hydro-geomorphic separation.
3. **Native Resolution & Masking:** CHIRPS (`5.5 km`) and WorldPop (`1 km`) are coarser than the `165 m` modeling grid, and SoilGrids (`250 m`) masks `9.18%` urban/water cells (imputed inside CV training folds).
4. **Hydrodynamic & External Telemetry Boundaries:** Unsupervised MCDM `[0.5, 99.5]` normalization uses basin quantiles; RTK/GNSS flood-depth validation, 2D hydrodynamic velocity, and GloFAS forecasts remain future work alongside live telemetry integration.

---

## 10. License & Attribution

Developed as an academic geospatial AI research project at Sri Vasavi Engineering College (Autonomous), Department of CSE (AI) (2025–2026).

Source code is released under [`LICENSE`](LICENSE) (MIT); third-party datasets are excluded from the MIT grant and remain governed by their original provider terms documented in [`LICENSE`](LICENSE), [`dataset_inventory.md`](docs/datasets/dataset_inventory.md), and [`dataset_sources.md`](data/metadata/dataset_sources.md): Copernicus DEM & Sentinel-1/2 (ESA / European Union Open Access), ESA WorldCover (`CC-BY 4.0`), WorldPop (`CC-BY 4.0`), UCSB CHIRPS (Public Domain), OpenStreetMap (`ODbL 1.0`), Open-Meteo (Non-Commercial Educational & Research / `CC-BY 4.0`), HydroSHEDS / HydroRIVERS (free for academic and non-commercial research), GADM v4.1 (free for academic and non-commercial research; public redistribution prohibited), and respective provider terms for MERIT Hydro v1.0.1, ISRIC SoilGrids v2.0, and JRC Global Surface Water v1.4.
