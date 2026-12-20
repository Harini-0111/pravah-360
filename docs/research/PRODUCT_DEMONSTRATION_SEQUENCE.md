# PRAVAH360 | Product Demonstration Sequence

**Objective:** Structured 10-minute end-to-end live walkthrough of PRAVAH360 (`http://127.0.0.1:8000`) covering implemented features, comparative scientific modeling, SHAP explainability, multi-event Sentinel-1 evidence, infrastructure exposure, and transparent operational boundaries.

---

### Pre-Demo Launch Command
```powershell
Remove-Item Env:HTTP_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:HTTPS_PROXY -ErrorAction SilentlyContinue
$env:NO_PROXY = "127.0.0.1,localhost"
& "c:\major project\.venv\Scripts\python.exe" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

---

### Step-by-Step Live Sequence

1. **Welcome & Role Selection (`/` — Auth & Bilingual Gateway):**
   - Show dual-language support (English / Telugu selector + voice announcements).
   - Demonstrate Citizen self-registration/login vs Emergency Coordinator RBAC workspace isolation (`/api/v1/auth/login`).
2. **Overview Dashboard (`#workspace-overview`):**
   - Inspect Lower Godavari 21-mandal summary (`9,126,355` legacy cell-by-cell WorldPop / `9,316,770` research-grid aligned WorldPop across `698,256` pixels; `1,542` mapped OSM community assets).
   - Explicitly point out the **Stored Gauge Benchmark Notice** (`CWC-DWL-01`, `CWC-BDC-02`, `CWC-POL-03`, `CWC-KNV-04` stored records/scenarios, NOT live telemetry) and APSDMA/SACHET status banner.
3. **GIS Explorer & Multi-Event Research Overlays (`#workspace-explorer`):**
   - Toggle **Mandal Boundaries (21 GADM)** and **HydroRIVERS Drainage Network**.
   - Compare legacy **Exploratory AHP Susceptibility** (`0.25/0.25/0.20/0.15/0.15`) against the Phase 12 validated **`Hybrid MCDM+XGBoost (165m Validated)`** raster overlay (`chkLyrHybridSusc`) — visually highlighting how northern Eastern Ghats uplands (`Addatigala`, `RampaChodavaram`) drop from false high AHP zones into true low risk while Konaseema/West Godavari delta lowlands (`Bhimavaram`, `Tanuku`, `Ramachandrapuram`) sharpen.
   - Toggle **`July 2024 Same-Track SAR (Trk19+92)`** (`1,864.34 km²`) and **`Multi-Event Flood Frequency (2020–2024)`** (`chkLyrSarRecurrent`) to distinguish observed SAR inundation from static terrain susceptibility.
   - **Click any delta coordinate** (e.g., `16.78°N, 81.88°E` near Kottapeta/Ramachandrapuram) and show the **Inspection Drawer (`research/explain-point`)** rendering local `AHP`, `Random Forest`, `Hybrid MCDM+XGB` probabilities, real-time **`TreeExplainer` SHAP bar drivers**, natural-language rationale, and `2020–2024` SAR inundation badges (`FLOOD` vs `Dry`).
4. **Model Validation & Comparative Metrics Modal (`📊 Open Detailed Model Validation & Metrics`):**
   - Display `/api/v1/research/benchmarks` table comparing all **13 models** (5 MCDM, 6 ML, 2 Hybrid) across Random CV, 5-Fold Spatial Block CV (`Hybrid_MCDM_Ensemble` AUC = `0.9865`, `Random_Forest` = `0.9864`, `XGBoost` = `0.9856`), McNemar statistical significance, **SVG ROC Curves**, **Reliability/Calibration Curves** (`Hybrid_MCDM_Ensemble` `ECE = 0.0085`), **TreeExplainer SHAP Global Bar Chart**, **Chronological Forward Validation**, and the explicit legacy synthetic benchmark disclaimer banner.
5. **Research Analytics, OSM Roads & What-If SHAP Simulator (`#workspace-research`):**
   - Scroll through Section 6 (**Multi-Event Sentinel-1 Series 2020–2024**), Section 7 (**21-Mandal Exposure + `8,749` OSM Road / `3,691` Bridge Risk Table + DSS Priority Tier**), and Section 8 (**Data Quality & External Feed Transparency**).
   - Run Section 9 (**Live What-If XGBoost + SHAP Scenario Simulator**) twice:
     * *Delta Flat Paddy Profile* (`Elevation=4m, HAND=1m, Slope=0.3°, Dist=300m, Crop=0.90`) -> observe High/Very High probability & positive `elevation/crop_frac` SHAP bars.
     * *Upland Hill Profile* (`Elevation=260m, HAND=45m, Slope=14°, Crop=0.10, Rain=1250mm`) -> observe Low susceptibility despite heavy upland rainfall!
6. **Emergency Operations & AidConnect SOS (`#workspace-operations` / Community Hazards):**
   - Show Cyclone Murasu historical/synthetic scenario replay clearly labeled as simulated scenario training, and demonstrate citizen hazard reporting + simulated dispatch lifecycle transitions cleanly without claiming live government agency deployment.
