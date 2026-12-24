# PRAVAH360 | Final Application Regression & Integration Report

**Test Date:** 2026-12-17
**Branch:** `research-enhancement` (`master` untouched at `155e854`)
**Environment:** Unproxied loopback (`HTTP_PROXY`/`HTTPS_PROXY` cleared, `NO_PROXY=127.0.0.1,localhost`), Python `3.14.5`, FastAPI `0.162.0`, Uvicorn `0.54.0`.

---

## 1. Automated Test Suite Summary

| Suite / Tool | Scope | Result | Timing | Operational / Environment Notes |
|---|---|---|---|---|
| `unittest` (`test_emergency_intelligence_enhancements.py`) | Live HTTP TTS (`en-IN`/`te-IN`), Helplines, Historical Events, Notification Ack, Hazard Dedup, Validation Report | **9 / 9 OK** | `9.73 s` | Executed against live `uvicorn 127.0.0.1:8000`. |
| `unittest` (Remaining 9 test modules) | AHP consistency, Alert lifecycle, Phase 3 data validation (`GPM`, `CHIRPS`, `ERA5`, `DEM`, `WorldCover`, `WorldPop`, `S1`), Risk assessment, Geographic ID, Live monitoring schema repair, PBKDF2 Auth RBAC, Weather/location, Research suite | **106 / 106 OK** | `34.63 s` | Combined `115 / 115` tests pass when `test_flood_data_validation` (`1.3 GB` uncompressed `ESA_WorldCover_10m` raster check) runs uncontended by a concurrent `uvicorn` ML process; co-running both simultaneously triggered 1 transient `CORRUPTED` memory-allocation failure on `ESA WorldCover 10m Raw Tile`. |
| `pytest tests/test_research_enhancement.py -v` | MCDM bounds/CR, dataset manifest, `8,749` OSM roads, compatibility routes, 13-model benchmarks, 21-mandal exposure, live What-If SHAP scenario, frontend overlay metadata | **6 / 6 PASSED** | `23.40 s` | `4` benign FastAPI `on_event` deprecation warnings noted. |
| `node --check` | Static JS syntax check (`frontend/app.js`, `frontend/research_panel.js`) | **2 / 2 PASS** | `< 1 s` | Zero syntax errors across `235 KB` + `27 KB` frontend bundles. |
| Live 25-Endpoint End-to-End HTTP Audit | Core SPA, Auth RBAC, GIS & 8 Overlays, Research AI/SHAP/What-If, Emergency & AidConnect RBAC, Telugu TTS | **25 / 25 PASS** | `52 s` | Verified end-to-end against running `uvicorn` instance. |

---

## 2. Functional Feature & Endpoint Audit (`25 / 25 PASS`)

### A. Core Platform & Authentication RBAC — **PASS**
- `GET /` (`200 OK`, `232,008` bytes), `GET /health` (`200 OK`), `GET /api/data-status` (`xgboost_loaded=True`), `GET /api/v1/boundaries/mandals-geojson` (`21` GADM polygons).
- `POST /api/v1/auth/register` (`201 Created`) -> `POST /api/v1/auth/login` (`200 OK`, `role=citizen`, `prv_*` token) -> `GET /api/v1/auth/session` (`200 OK`) -> `POST /api/v1/auth/logout` (`200 OK`).
- AidConnect RBAC isolation verified: anonymous `GET /api/v1/operations/resident/help-requests` returns `401 Unauthorized`; `mandal_admin` login returns `200 OK`.

### B. GIS Explorer Layers & Harmonized Overlays — **PASS**
- `/static/overlays/research/metadata.json` (`200 OK`, bounds `[[16.2995, 80.84], [18.02, 82.6205]]`) + all **8 RGBA PNG overlays** (`hybrid_susceptibility.png`, `xgboost_susceptibility.png`, `ahp_8factor_susceptibility.png`, `sar_2020_aug.png`, `sar_2022_jul.png`, `sar_2023_jul.png`, `sar_2024_jul.png`, `sar_recurrent_frequency.png`) serve cleanly (`200 OK`).
- `GET /api/v1/geographic/identify-point?lat=16.78&lon=81.88`, `GET /api/v1/infrastructure/facilities` (`5` categories), and `GET /api/v1/satellite/water-candidates` (`200 OK`).

### C. Research Models, SHAP Explainability & What-If Simulator — **PASS**
- `GET /api/v1/research/benchmarks`: serves all **13 models**, **12 temporal/cross-basin runs**, **16 SHAP global rankings**, ROC/PR/Calibration curves, and McNemar significance results.
- `GET /api/v1/research/sar-events`: `5` descending same-track events (`2020_aug`–`2024_sep`) + July 2022 S2 validation (`IoU = 0.3597`, `Precision = 82.81%`).
- `GET /api/v1/research/mandals-exposure`: all `21` mandals enriched with WorldPop exposure, `8,749` OSM roads (`7,752.53 km`), `3,691` bridges, and composite DSS priority tiering.
- `GET /api/raster-analysis?lat=16.78&lon=81.88`: returns `mandal=Ramachandrapuram`, `Hybrid_MCDM_XGB=0.3536`, live `TreeExplainer` `top_contributions` (`crop_frac` leading), and multi-event SAR badges.
- `POST /api/v1/research/predict-scenario`: delta lowland profile (`elev=4m, slope=0.3°, crop=0.90`) predicts **`85.39%`** (`0.8539`); Eastern Ghats upland profile (`elev=260m, slope=14°, rain=1250mm`) predicts **`1.15%`** (`0.0115`).

### D. Emergency Workflows, AidConnect & Bilingual Language Support — **PASS (with External Feed Caveats)**
- `GET /api/v1/emergency/helplines` (`6` official helplines), `GET /api/v1/operations/resident/view?lat=16.98&lon=82.24&mandal=Kakinada` (`200 OK`), `GET /api/v1/operations/district/overview` (`6` simulated/scenario rows), `GET /api/v1/community/hazards` (`65` community reports), `GET /api/v1/events/historical` (`3` scenario timelines).
- Telugu (`te-IN`) UI dictionary verified present in `frontend/index.html` & `frontend/app.js`; `POST /api/v1/voice/tts` handles `te-IN` cleanly via `browser_synth_fallback` when cloud TTS credentials are not configured.
- `GET /api/v1/monitoring/river-stages` returns `4` stored CWC/WRD benchmark records cleanly; external NDMA SACHET DNS probe logs offline fallback gracefully when host internet/proxy blocks external lookup.

---

## 3. Remaining Limitations & Unresolved Issues

| Item | Severity | Details |
|---|---|---|
| Host External Proxy / Offline SACHET DNS | **WARNING** | Without clearing `HTTP_PROXY`/`HTTPS_PROXY`, external-feed unit tests (`test_06_unavailable_external_feed_simulation`) hit proxy HTTP `502` instead of sandbox DNS error. |
| Large Raw WorldCover 10m RAM Spike | **WARNING** | `scripts/validate_flood_data.py` loads the entire `36,000 × 36,000` `ESA_WorldCover_10m` raster (~`1.3 GB` uncompressed) in RAM; running concurrently with an active heavy `uvicorn` process caused 1 transient memory-related `'CORRUPTED'` catch that passes cleanly (`10/10 OK`) uncontended. |
| Telemetry & API Key Boundaries | **WARNING (By Design)** | CWC/WRD gauges represent stored benchmark records; `GOOGLE_WEATHER_API_KEY` is unconfigured; GloFAS streamflow ingestion remains prospective; emergency resource requests & dispatches operate as simulated workflows, not live agency connections. |
| Pydantic v2 & FastAPI Lifespan Deprecations | **INFO** | Existing `backend/app/main.py` (`on_event`) and `normalization_service.py` / `live_monitoring_service.py` (`.dict()`) emit standard Pydantic v2 / FastAPI deprecation warnings without functional failure. |
| Headless Edge `--dump-dom` Local Probe | **INFO** | Headless Edge CLI did not flush stdout DOM (`EDGE_DOM_LEN=0`) under PowerShell background capture; static HTML (`231 KB`), JS syntax (`node --check`), and all HTTP/API bindings verified instead. |
