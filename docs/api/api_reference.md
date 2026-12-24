# PRAVAH 360: REST API Specification & Endpoint Reference

**Base URL:** `http://127.0.0.1:8000/api/v1`
**Interactive Swagger UI:** `http://127.0.0.1:8000/docs`
**OpenAPI Specification:** `http://127.0.0.1:8000/openapi.json`

---

## 1. Geographic Identification & Spatial Lookups

### `GET /api/v1/geographic/identify`
Resolves geographic coordinates (latitude, longitude) to the enclosing administrative mandal and district via spatial indexing (STRtree / R-tree).

- **Parameters:**
  - `lat` (float, required): Latitude in decimal degrees (e.g., `16.5724`).
  - `lon` (float, required): Longitude in decimal degrees (e.g., `81.9961`).
- **Response `200 OK`:**
  ```json
  {
    "status": "success",
    "mandal_name": "Amalapuram",
    "district_name": "Dr. B.R. Ambedkar Konaseema",
    "fsi_score": 3.82,
    "fsi_category": "High",
    "population": 142850,
    "critical_facilities": 84,
    "primary_driver": "Low elevation & high drainage density"
  }
  ```

### `GET /api/v1/geographic/mandals`
Returns the GeoJSON FeatureCollection of all 21 study mandals with baseline demographic and susceptibility attributes.

---

## 2. Flood Susceptibility & Risk Assessment

### `GET /api/v1/flood-risk/basin-assessment`
Retrieves basin-wide flood susceptibility statistics, AHP criteria weightings, and cumulative population exposure metrics.

- **Response `200 OK`:**
  ```json
  {
    "study_area": "Lower Godavari Basin, AP",
    "total_mandals": 21,
    "baseline_population": 9126355,
    "elevated_exposure_population": 8252724,
    "critical_facilities_total": 1542,
    "ahp_weights": {
      "elevation": 0.25,
      "distance_to_river": 0.25,
      "slope": 0.20,
      "land_cover": 0.15,
      "historical_hazard": 0.15
    },
    "consistency_ratio": 0.000134
  }
  ```

### `GET /api/v1/flood-risk/mandal/{mandal_name}`
Returns granular risk profile, individual factor ratings, critical facilities count, and Telugu risk drivers for a specific mandal.

---

## 3. Alerts & Disaster Monitoring

### `GET /api/v1/alerts/feed`
Returns current official emergency warnings aggregated from APSDMA SACHET and IMD, complete with source freshness metadata.

- **Response `200 OK`:**
  ```json
  {
    "status": "success",
    "timestamp": "2026-11-09T14:30:00Z",
    "freshness_status": "FRESH (< 5 min)",
    "active_alerts_count": 3,
    "alerts": [
      {
        "alert_id": "APSDMA-2026-081",
        "severity": "Warning",
        "title": "Stage 2 Flood Warning - Godavari Mainstem",
        "source": "APSDMA / CWC",
        "source_timestamp": "2026-11-09T14:15:00Z",
        "affected_mandals": ["Polavaram", "Devipatnam", "Rajahmundry Rural"]
      }
    ]
  }
  ```

### `GET /api/v1/notifications/continuous-feed`
Provides a real-time event stream for the frontend sliding notification drawer.

### `POST /api/v1/notifications/acknowledge`
Records operator or resident acknowledgment of an active emergency broadcast.

---

## 4. Emergency Operations & Resource Allocation

### `POST /api/v1/operations/allocate`
Calculates optimal resource distribution across mandals using the Resource Allocation Priority Index (RAPI) and Hare-Niemeyer integer apportionment.

- **Request Body:**
  ```json
  {
    "available_boats": 50,
    "available_medical_kits": 100,
    "available_ration_packets": 200000
  }
  ```
- **Response `200 OK`:**
  ```json
  {
    "status": "success",
    "allocations": [
      {
        "mandal_name": "P.Gannavaram",
        "rapi_score": 0.884,
        "boats_allocated": 6,
        "medical_kits_allocated": 12,
        "ration_packets_allocated": 24500,
        "is_lanka_guaranteed": true
      }
    ]
  }
  ```

### `GET /api/v1/emergency/helplines`
Returns verified emergency response helpline numbers, SDRF control rooms, and district disaster management contacts.

---

## 5. Model Validation & Transparency

### `GET /api/v1/prediction/validation-report`
Returns the backward-compatible legacy experimental susceptibility benchmark across historical and scenario observations (retained for API compatibility; superseded scientifically by `/api/v1/research/benchmarks`). Does not establish independent real-world predictive accuracy.

- **Response `200 OK`:**
  ```json
  {
    "evaluation_event": "Godavari July 2022 (Track 129)",
    "accuracy": 0.896,
    "brier_score": 0.088,
    "expected_calibration_error": 0.034,
    "contingency_matrix": {
      "true_positives": 18,
      "false_positives": 2,
      "false_negatives": 3,
      "true_negatives": 25
    }
  }
  ```

---

## 6. Voice Assistant & Accessibility

### `POST /api/v1/voice/tts`
Synthesizes Telugu (`te-IN`) or English (`en-IN`) speech audio payloads for emergency advisories.

- **Request Body:**
  ```json
  {
    "text": "గోదావరి నదికి వరద ప్రమాదం ఉంది. సహాయ కేంద్రాలకు తరలించండి.",
    "lang": "te-IN"
  }
  ```
- **Response `200 OK`:**
  ```json
  {
    "status": "success",
    "lang": "te-IN",
    "audio_type": "web_speech_or_encoded",
    "spoken_text": "..."
  }
  ```

---

## 7. Research AI, Explainability (SHAP) & Compatibility Endpoints

- `GET /health` and `GET /api/v1/health`: Application health & active research-enhanced phase status.
- `GET /api/data-status` and `GET /api/v1/research/data-status`: Harmonized `1147 × 1187` grid status, `5` same-track Descending Sentinel-1 events, OSM road/bridge counts (`8,749` segments, `3,691` bridges), and model/API-key transparency (`GOOGLE_WEATHER_API_KEY`, CWC stored gauge benchmarks, prospective GloFAS).
- `GET /api/raster-analysis?lat=16.78&lon=81.88` and `GET /api/v1/research/explain-point?lat=16.78&lon=81.88`: Multi-model (`AHP`, `TOPSIS`, `VIKOR`, `Random_Forest`, `XGBoost`, `Hybrid_MCDM_XGB`) susceptibility scores, live `TreeExplainer` SHAP factor attributions, and pixel-level `2020–2024` SAR inundation history.
- `GET /api/v1/research/benchmarks`: Complete `13`-model comparison across Random 5-Fold CV, Spatial Block 5-Fold CV (Bootstrap 95% CIs, Fold Mean ± SD, ECE/Brier), McNemar tests, feature ablation, SHAP global rankings, and Retrospective/Chronological/Cross-Basin validation tables.
- `GET /api/v1/research/sar-events`: Multi-event Descending SAR flood areas (`2020_aug`–`2024_sep`) and July 2022 Sentinel-2 optical cross-validation (`Precision = 82.81%`, `Recall = 38.88%`, `IoU = 0.3597`).
- `GET /api/v1/research/mandals-exposure`: 21-mandal WorldPop, OSM road/bridge, critical facility exposure, and composite DSS priority tiers.
- `POST /api/v1/research/predict-scenario`: Interactive What-If XGBoost susceptibility prediction and top SHAP driver attribution.
