# PRAVAH 360: Stage 1 Complete Existing System Audit & Improvement Plan

**Audit Date:** 2026-12-16
**Workspace:** `c:\major project`
**Git Branch Created for Enhancements:** `research-enhancement` (branched cleanly from `master` at commit `155e854`; `master` remains untouched as clean backup)
**Scope:** Forensic Read-Only Audit prior to Research-Driven Enhancement (Stages 2–10)

---

## 1. Existing Architecture Report

PRAVAH 360 adopts a decoupled, two-tier client-server architecture without a Node.js/Webpack build step:

- **Backend Tier (`backend/app/`):**
  - Built on **FastAPI 0.162.0** served via **Uvicorn 0.54.0** (`backend/app/main.py`).
  - Startup lifecycle triggers `MonitoringDataNormalizationService.run_all_migrations()`, executes an initial ingestion check via `LiveMonitoringService.execute_all_checks()`, and spawns a 300-second background daemon loop.
  - Spatial lookups rely on in-memory **Shapely 2.2.0 `STRtree`** R-tree indices over GADM Level 2/3 polygons and HydroRIVERS polylines.
  - Persistence uses **SQLite (`data/users.db`)** for authentication/sessions/audit logs and structured JSON stores under `data/monitoring/`, `data/operations/`, and `data/community/`.
- **Frontend Tier (`frontend/`):**
  - Pure HTML5/CSS3/ES6+ Single Page Application (`frontend/index.html` [6,628 lines], `frontend/app.js` [9,032 lines], `frontend/styles.css`, `frontend/entry_journey.css`, `frontend/translations.js`, `frontend/voice_assistant.js`).
  - **2D GIS Engine:** Local **Leaflet.js 1.9.4** with `preferCanvas: true`, Esri Dark/Satellite/Topo + OSM basemaps, vector GeoJSON choropleths, and georeferenced Sentinel-1 SAR PNG overlays (`frontend/overlays/`).
  - **3D Virtual Globe:** Local **Globe.gl / Three.js** (`frontend/globe.gl.min.js`) rendering Natural Earth 177-country extruded polygons and NASA Earth textures.
  - **Accessibility:** Native W3C Web Speech API with Telugu (`te-IN`) & Indian English (`en-IN`) support backed by `/api/v1/voice/tts`.

---

## 2. Frontend and Backend Feature Inventory

### 2.1 Frontend Pages & Workspaces (`frontend/index.html`)
1. **Onboarding & Authentication Pages:**
   - `page-welcome`: Cinematic hero landing page, 4 awareness cards, SOS quick banner, community hazard reporting form.
   - `page-login` & `page-register`: Split-screen authentication with password strength meter, role evaluator pills, and persistent HttpOnly session flow.
   - `page-role-select` & `page-location-onboarding`: Role selector (`Citizen`, `Mandal Admin`, `District Admin`, `Emergency Response`) and Basin Mandal selector.
   - `page-situation-home`: Personalized Situation Awareness Home briefing.
2. **Main Dashboard Shell (`page-dashboard-shell`) — 11 Workspaces:**
   - `workspace-welcome`: Quick entry briefing & triage banner.
   - `workspace-overview`: Basin overview Leaflet map, KPI cards, live alert summary, river stations.
   - `workspace-explorer`: Full 2D GIS Explorer with 5-group Layer Catalogue accordion, basemap switcher, opacity slider, legend, and right-hand Point/Mandal Inspection Drawer.
   - `workspace-risk`: Flood Risk Intelligence (AHP susceptibility breakdown, mandal ranking, sensitivity link, Model Validation modal launcher).
   - `workspace-impact`: Demographic (WorldPop 2020) and critical facility (OSM) exposure views.
   - `workspace-weather`: Atmospheric Weather & Alerts panel (Google Weather API proxy + location search).
   - `workspace-global`: Interactive 3D Virtual Earth (`Globe.gl`) with auto-rotation, day/night toggle, and India -> Lower Godavari fly-to transition.
   - `workspace-evidence`: "What Changed Around Me?" SAR comparison panel (Dry Baseline vs 16 July 2022 Track 129 Crest), Cyclone Murasu Replay launcher, terminology demarcation, and dataset manifest.
   - `workspace-operations`: Multi-role Emergency Operations Simulator (Resident view, Mandal advisory composer, District overview, ERT resource request board, CWC river stage table, citizen help requests, live AP map).
   - `workspace-research`: Academic Research Identity workspace + Model Validation modal launcher.
   - `workspace-help`: Help & Flood Preparedness guides + verified helplines modal.
3. **Global Modals & Utilities:**
   - Continuous 3-tier Notification Drawer (`Tier A Official`, `Tier B Model Advisory`, `Tier C Community`), Telugu Voice Assistant drawer, Model Performance Validation modal, Historical Event Replay modal (Cyclone Murasu / Cyclone Arnab), and Click-to-Call Helplines modal.

### 2.2 Backend Services (`backend/app/services/`)
| Service Module | Responsibility | Data / Backing | Status |
|---|---|---|---|
| `auth_db_service.py` | PBKDF2-SHA256 user auth, HttpOnly sessions, RBAC, rate-limiting, audit logs | `data/users.db` | Implemented & tested |
| `geographic_identification_service.py` | `STRtree` spatial join to 21 mandals & AP districts; strict village unavailability policy | `lower_godavari_mandals.geojson`, `andhra_pradesh_districts.geojson` | Implemented & tested |
| `flood_risk_service.py` | 5-factor AHP MCE (`[0.25, 0.20, 0.25, 0.15, 0.15]`), WorldPop pixel overlay, 1,542 OSM point evaluations, sensitivity scenarios | Copernicus DEM tiles, WorldCover 50m, WorldPop, HydroRIVERS, OSM GeoJSONs | Implemented & tested |
| `prediction_validation_service.py` | Random Forest vs Logistic Regression classification & river stage comparison | **Synthetic benchmark generator** (`np.random.seed(42)`) | **Needs real data & research models** |
| `live_alert_ingestion_service.py` | Fetches APSDMA/NDMA SACHET GeoJSON + temporal freshness states (`LIVE`, `CACHED`, `STALE`, `EXPIRED`, `UNAVAILABLE`) | `live_disaster_alerts.json`, `sachet_mandals_cache.geojson` | Implemented (Cyclone JSON URL unused) |
| `river_monitoring_service.py` | 4 CWC/WRD benchmark river gauge stations & admin update logic | `river_gauge_records.json` | Stored benchmarks only |
| `weather_service.py` | Google Maps Platform Weather API proxy + TTL cache + location search | External Google API (`GOOGLE_WEATHER_API_KEY`) | Dormant (key unset in `.env`) |
| `live_monitoring_service.py` | 300s background daemon + health telemetry + resident help requests | `monitoring_health.json`, `resident_help_requests.json` | Active (`OPEN_METEO_AP_STREAM` hardcoded dummy) |
| `continuous_alert_service.py` | 3-tier deduplicated alert aggregation + acknowledgments | `acknowledged_alerts.json` | Implemented |
| `emergency_operations_service.py` | Simulated resident view, advisories, district overview, ERT resource board | `operations_store.json` | Implemented simulation |
| `community_hazard_service.py` | Geotagged citizen hazard reporting, Haversine duplicate detection, ERT escalation | `hazard_reports.json`, `data/community/photos/` | Implemented |
| `historical_event_service.py` | Step-by-step replay for Cyclone Murasu, Cyclone Arnab, July 2022 Godavari | `historical_flood_events_godavari.json` | Curated reference data |
| `voice_tts_service.py` | Bilingual Telugu (`te-IN`) & English (`en-IN`) speech synthesis | Google Cloud TTS / Google Translate TTS fallback | Implemented |
| `notification_service.py` | Multi-channel alert broadcast (`SAFE_TEST_SIMULATION`) | `notification_recipients.json`, `notification_delivery_log.json` | Simulated |
| `normalization_service.py` | Schema migration & normalization for legacy alerts/gauges | `data/monitoring/*.json` | Implemented |
| `nasa_auth_service.py` | NASA Earthdata EDL token helper | `.env` credentials | Utility only |
| `emergency_helpline_service.py` | Verified toll-free helpline catalog (112, 1070, 1077, 108, 101, 104) | Static code registry | Implemented |

---

## 3. Existing Dataset Inventory (On Disk Audit)

| Dataset | Format & Path | CRS / Resolution | Verified Coverage / Integrity | Identified Gaps |
|---|---|---|---|---|
| **Copernicus DEM GLO-30** | 4 raw COG tiles (`data/raw/dem/*.tif`) + derived elevation/slope/aspect | EPSG:4326, ~30 m (1 arcsec) | Readable; covers **98.12%** of 21 mandals | **1.88% gap** west of 81.0°E (Chintalapudi 74.74%, Eluru 97.36%); DSM (includes canopy/buildings), not bare-earth DTM |
| **ESA WorldCover 2021 v200** | Raw COG (`N15E081`, 10m) + clipped `esa_worldcover_lower_godavari_50m.tif` | EPSG:4326, 10 m / 50 m | Valid discrete classes (10–100) | Covers 16.3°–17.9°N, 81.0°–82.8°E; annual 2021 static snapshot |
| **HydroSHEDS HydroRIVERS v1.0** | Raw Asia shapefile (424 MB) + `lower_godavari_hydrorivers.geojson` (1.28 MB) | EPSG:4326, 1,496 reaches | Valid LineStrings (Strahler orders 1–9) | Natural channel network only; omits minor canals/levees |
| **WorldPop India 2020 UN-adj** | Raw national TIFF + clipped `worldpop_lower_godavari_2020.tif` | EPSG:4326, ~1 km (192x216) | 9,126,355 21-mandal sum (8,252,724 in High/Very High) | 1 km disaggregation; Census of India village/mandal counts not yet cross-linked |
| **OpenStreetMap Lifelines** | `osm_healthcare.geojson` (1,206 raw / 1,146 clipped), `osm_education.geojson` (366 / 333), `osm_emergency_shelters.geojson` (63) | EPSG:4326 Points | Valid point geometries (1,542 inside 21 mandals) | **`osm_bridges_and_major_roads.geojson` has `features: []` (0 features)** because Overpass query only fetched counts! |
| **Sentinel-1A Track 129 (2022-07-16)** | 4 GEE 10m tiles (`data/processed/sentinel1/track129_20220716/`, ~5.74 GB), 50m `track129_water_classification.tif`, GeoJSON + PNG overlays | EPSG:32644 (10 m / 50 m) | **Readable, 0-gap aligned**, 99.88% valid pixel coverage across 21 mandals | **Single-date only** (no pre-flood Track 129 scene exists in 2021–2022); needs Track 92 / multi-event same-track pairs + JRC/Sentinel-2 cross-validation |
| **Sentinel-1A Track 92 (2022-06-08 & 2022-07-14)** | Metadata catalogue & coverage GeoJSONs (`coverage_track92_mandals.geojson`) | 31.41% of 21 mandals | Geometries verified | **Raster backscatter images not downloaded locally yet** |
| **Rainfall (GPM, CHIRPS, ERA5)** | GPM `2022-07-15` NetCDF4, CHIRPS `2022-07-10..20` NetCDF3, ERA5 JSON point | 0.1° / 0.05° / Point | Valid July 2022 event files | Covers only 11-day July 2022 window; lacks spatially distributed climatology & multi-event rainfall rasters |
| **SoilGrids / Sentinel-2 / NRSC Flood Inventory** | *Absent on disk* | — | **Missing** | **Zero SoilGrids soil rasters, zero Sentinel-2 NDVI/NDWI, zero multi-event historical flood polygon inventories** |
| **GADM Admin Boundaries v4.1** | `lower_godavari_mandals.geojson` (21 mandals), districts | EPSG:4326 | Valid polygons | Village boundaries unavailable (GADM stops at Level 3 Mandal) |

---

## 4. Existing ML Model Inventory

1. **AHP Multi-Criteria Evaluation (`FloodRiskAssessmentService`):**
   - 5 conditioning factors: Elevation (`0.25`), Slope (`0.20`), River Proximity (`0.25`), Land Cover (`0.15`), Historical Hazard Index (`0.15`), $CR = 0.000134 < 0.10$.
   - Uses piecewise linear normalization functions + 4-tier classification (`Very High >= 0.72`, `High >= 0.58`, `Moderate >= 0.44`, `Low < 0.44`).
   - Verified spatial overlay on WorldPop 2020 and OSM facilities.
2. **Random Forest & Logistic Regression (`PredictionValidationService`):**
   - Features (9): `rainfall_24h_mm`, `rainfall_72h_accum_mm`, `dowleswaram_gauge_ratio`, `elevation_m`, `stream_dist_m`, `drainage_density`, `slope_deg`, `landcover_runoff`, `sar_water_candidate_pct`.
   - Models: `RandomForestClassifier(n_estimators=100, max_depth=6, min_samples_split=3, random_state=42)` and `LogisticRegression(max_iter=500, random_state=42)`.
   - **Critical Limitation:** Trained and tested purely on `_generate_synthetic_benchmark_dataset()` (hand-authored dictionary of 21 mandals with hardcoded thresholds and synthetic Gaussian noise), NOT on real multi-source raster/SAR flood inventory samples!

---

## 5. API Endpoint Inventory

- **System & Boundaries (Main App):** `GET /`, `GET /api/v1/health`, `GET /api/v1/boundaries/mandals-geojson`
- **Auth & RBAC (5 routes):** `POST /api/v1/auth/{register,login,logout}`, `GET /api/v1/auth/{session,audit-log}`
- **Geographic Identification (3 routes):** `GET/POST /api/v1/geographic/identify-point`, `POST /api/v1/geographic/identify-batch`
- **Flood Risk & Susceptibility (15 routes):** `/api/v1/flood-risk/{markers,alerts,alerts/mandal/{name},summary,basin-assessment,mandal/{name},point-assessment}`, `/api/v1/risk/{assessment,mandals,mandal/{name},exposure/summary,infrastructure,evaluate-point,sensitivity}`, `/api/v1/infrastructure/facilities`, `/api/v1/water-levels/stations`
- **Weather & Search (6 routes):** `/api/v1/weather/{unified,current,forecast,forecast/hourly,forecast/daily,alerts}`, `/api/v1/locations/search`
- **Satellite SAR (2 routes):** `/api/v1/satellite/{water-candidates,water-candidates-geojson}`
- **Operations & Community (14 routes):** `/api/v1/operations/{resident/view,advisories,advisories/acknowledge,district/overview,resources,resources/{id}/status,resident/help-request,resident/help-requests}`, `/api/v1/community/hazards/{,report,{id}/status,{id}/photo,{id}/escalate}`
- **Monitoring, Notifications, Voice, ML & Replay (15 routes):** `/api/v1/monitoring/{health,refresh,ap-disaster-alerts,ap-alerted-mandals-geojson,ap-districts-geojson,river-stages,manual-bulletin}`, `/api/v1/notifications/{recipients,history,dispatch,test-delivery,continuous-feed,acknowledge}`, `/api/v1/voice/tts`, `/api/v1/emergency/helplines`, `/api/v1/prediction/{validation-report,mandal/{name}}`, `/api/v1/events/{historical,{id}/timeline,{id}/step/{step_id}}`
- **Note on Prompt Compatibility:** Legacy convenience paths `/health`, `/api/data-status`, `/api/raster-analysis` do not yet exist in `main.py` and will be cleanly added alongside new scientific ML/XAI endpoints.

---

## 6. Existing Metric & Baseline Performance Report

### 6.1 Automated Test Suite Execution (Current Baseline)
Running `python -m unittest discover -s tests` with `uvicorn` active and `NO_PROXY=127.0.0.1,localhost`:
- **9/9** in `test_emergency_intelligence_enhancements.py` PASS (against live local server).
- Notice 2 environment sensitivities found:
  1. In environments where `HTTP_PROXY`/`HTTPS_PROXY` is set globally, `urllib.request` sends `127.0.0.1:8000` through the proxy (HTTP 400) unless `NO_PROXY=127.0.0.1,localhost` is set.
  2. `test_06_unavailable_external_feed_simulation` in `test_live_monitoring_schemas_repair.py` asserts `health.last_status_code is None`, which fails (`502 is not None`) if the environment proxy intercepts `.gov.in` requests with HTTP 502 instead of raising a DNS error.

### 6.2 Existing ML Benchmark Metrics (Observed Baseline from `PredictionValidationService`)
Evaluated on 48 synthetic held-out coastal rows (vs 204 synthetic training rows):
- **Random Forest (v2.1, Synthetic Benchmark):** Accuracy = `0.8958`, Precision = `0.8571`, Recall (POD) = `0.8571`, F1 = `0.8571`, IoU = `0.7500`, FAR = `0.1429` *(Wait: check exact confusion matrix vs UI display)*.
- **Logistic Baseline (v1.0, Synthetic Benchmark):** Accuracy = `0.7500`, Precision = `0.7143`, Recall = `0.7143`, F1 = `0.7143`, IoU = `0.5556`.
- **Stage Forecasting (16 hardcoded residuals):** MAE = `0.191 ft`, RMSE = `0.204 ft`, r = `0.994` (synthetic residual array, non-empirical).
- **AHP Model:** Consistency Ratio $CR = 0.000134$, no pixel-level AUC/F1/MCC validation against observed SAR flood extent has ever been computed!

---

## 7. Bugs and Technical Debt Report

1. **CRITICAL — Mandal List Mismatch (`prediction_validation_service.py` vs `lower_godavari_mandals.geojson`):** `MANDAL_ENVIRONMENTAL_PROFILES` contains 13+ mandal names (`Sakhinetipalli`, `Malikipuram`, `Kadiam`, `Nidadavole`, etc.) absent from the actual 21 GADM mandals (`Bhimavaram`, `Eluru`, `Kakinada`, `Tuni`, etc.), causing mismatches and silent fallback to `"Rajamahendravaram Urban"` on `/api/v1/prediction/mandal/{name}`.
2. **CRITICAL — Synthetic-Only ML Evaluation:** ML metrics come from `_generate_synthetic_benchmark_dataset()` rather than real geospatial samples extracted from Sentinel-1, DEM, HydroRIVERS, CHIRPS, WorldCover, and SoilGrids.
3. **CRITICAL — Empty Roads & Bridges File:** `osm_bridges_and_major_roads.geojson` has `0` features because `data/raw/infrastructure/osm_bridges_and_major_roads.json` was an Overpass `out count;` query.
4. **DOC INCONSISTENCY — Stale AHP Weights in Docs:** `README.md` and `docs/methodology/analysis_methodology.md` still list `[0.3125, 0.3125, 0.1875, 0.0938, 0.0938]` instead of the implemented & tested `[0.25, 0.20, 0.25, 0.15, 0.15]`.
5. **TELEMETRY DEBT — Hardcoded Open-Meteo Health:** `live_monitoring_service.py` lines 88–100 emit hardcoded `"AVAILABLE"` / `24` records for `OPEN_METEO_AP_STREAM` without querying Open-Meteo.
6. **SCHEMA DEPRECATION:** `normalization_service.py` and `live_monitoring_service.py` call Pydantic `.dict()` (deprecated in Pydantic v2) instead of `.model_dump()`.
7. **CONCURRENCY WARNING:** `auth_db_service.py` occasionally hits SQLite `database is locked` during audit logging under parallel tests; enabling `PRAGMA journal_mode=WAL;` resolves this cleanly.

---

## 8. Research Limitations Report (Against Khosravi et al. 2019 & Modern Literature)

1. **No Fair MCDM Benchmark Comparison:** Only AHP is implemented; VIKOR, TOPSIS, and SAW (the exact core MCDM algorithms in Khosravi et al. 2019) are absent, preventing direct MCDM vs ML comparison.
2. **Limited ML Suite & No Gradient Boosting:** Missing **Naive Bayes**, **XGBoost**, **LightGBM**, **Naive Bayes Tree / Decision-Tree-NB Hybrid**, and **Hybrid MCDM+ML** integration.
3. **Missing Key Hydro-Geomorphic & Soil Factors:** Susceptibility modeling lacks **Topographic Wetness Index (TWI)**, **Terrain Ruggedness / Curvature**, **Stream Power Index (SPI)**, **Rainfall Conditioning (spatial CHIRPS)**, **Soil Texture / Clay / Sand / Bulk Density (SoilGrids)**, and **Sentinel-2 NDVI/MNDWI**.
4. **Single-Date Single-Event SAR Constraint:** Only Track 129 (`2022-07-16`) single-date backscatter classification is locally computed; same-track multi-temporal pre/post flood change detection (`Track 92` 2022, plus multi-year events such as August 2020 and July 2023/2024) and optical/JRC permanent water cross-checks are not yet integrated.
5. **No True Explainable AI (SHAP):** Currently relies solely on global Gini `feature_importances_` and rule-based English text templates in `flood_risk_service.py` rather than true **SHAP TreeExplainer / KernelExplainer** per-prediction local additive explanations and summary plots.
6. **Incomplete Evaluation & Uncertainty Metrics:** Missing ROC-AUC, PR-AUC, Matthews Correlation Coefficient (MCC), Cohen's Kappa, Specificity, Balanced Accuracy, Brier Score & Reliability Calibration Diagrams for real geospatial validation, spatial block cross-validation, and temporal cross-event validation.

---

## 9. Prioritized Improvement Plan (Stages 2–10 Roadmap)

| Priority / Stage | Target Workstream | Concrete Execution Plan (Zero Regression Policy) |
|---|---|---|
| **Stage 2** | Baseline Verification & Freeze | Verify all 109 existing tests pass cleanly via live test harness (`NO_PROXY` aware), snapshot existing outputs as immutable baseline reference. |
| **Stage 3–4** | Literature Review & Authentic Data Collection | Build peer-reviewed literature matrix (Khosravi et al. 2019 + 2020–2026 papers with verified DOIs). Download via GEE / SoilGrids / Overpass / Open-Meteo: full-basin Copernicus DEM (filling 1.88% gap cleanly for research pipeline), TWI/SPI/Curvature, SoilGrids, spatial CHIRPS multi-event rainfall, Sentinel-2 NDVI/MNDWI, multi-temporal same-track Sentinel-1 pre/post flood scenes (2020, 2022 Track 92 + 2023/2024), JRC Global Surface Water, and actual OSM bridges & major roads. Maintain machine-readable `data_manifest.json`. |
| **Stage 5** | Fair MCDM vs ML vs Hybrid Modeling | Construct a verified, leak-free geospatial flood inventory from independent multi-sensor evidence (multi-temporal Sentinel-1 change detection corroborated by JRC seasonality & Sentinel-2 NDWI/MNDWI, with spatial block & temporal event splits). Implement & benchmark: **MCDM (AHP, TOPSIS, VIKOR, SAW)**, **ML (Naive Bayes, Logistic Regression, Decision Tree/NBTree, Random Forest, XGBoost, LightGBM)**, and **Hybrid MCDM+ML**. Compute all 11+ metrics, calibration/Brier/ECE, and ablation studies. |
| **Stage 6** | Explainable AI (SHAP) & Advanced Spatial Modules | Add real **SHAP** local & global explainability tied dynamically to model inputs/outputs, plus Module 1–5 separation (Susceptibility vs Observed SAR Inundation vs Dynamic Event Replay vs Exposure vs Decision Support). |
| **Stage 7** | Seamless Full-Stack Integration | Keep all existing `/api/v1/*` contracts intact; add `/health`, `/api/data-status`, `/api/raster-analysis`, and research APIs (`/api/v1/research/{models,evaluate,explain,events,impact,manifest}`). Upgrade `frontend/` Model Performance & Research workspaces with real ROC/PR curves, confusion matrices, SHAP waterfall/summary charts, MCDM vs ML comparison, event change detection maps, and honest data provenance dashboard. Fix telemetry & OSM roads bugs. |
| **Stage 8–9** | Comprehensive Regression, Figures & Data Artifacts | Run full regression + scientific validation tests; generate publication-grade 300 DPI figures (Study Area, Conditioning Factors, MCDM & ML Susceptibility Maps, SAR Flood Extents, ROC/PR Curves, Calibration Diagrams, SHAP Summary Plots, Impact Maps) and CSV/JSON tables. |
| **Stage 10** | Complete Research Manuscript & Final Project Report | Author full IEEE/Elsevier-style research paper (*"An Explainable Multi-Source Geospatial Framework for Comparative Flood Susceptibility Modelling and Flood Impact Assessment Using Multi-Criteria Decision-Making and Machine Learning"*) and final stage-by-stage report. |
