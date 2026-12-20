"""
PRAVAH360 Research Intelligence Service (Stage 7 Full-Stack Integration).
Provides:
  - Traceable dataset quality & provenance status (/api/data-status)
  - Live point/raster extraction + MCDM/ML/Hybrid scoring + TreeExplainer SHAP local explanations
  - Full Spatial Block CV, Temporal Cross-Event Validation, Calibration & Ablation benchmarks
  - Multi-event (2020-2024) same-track Sentinel-1 flood extent & S2 optical cross-validation
  - Mandal-level exposure (WorldPop, OSM facilities, 8,749 OSM roads & 3,691 bridges) & DSS priority
"""
from __future__ import annotations

import json
import logging
import os
import threading
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import shap
import tifffile

logger = logging.getLogger("pravah360.research")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
RASTER_DIR = os.path.join(BASE_DIR, "data", "research", "rasters")
S1_DIR = os.path.join(RASTER_DIR, "s1_events")
EXP_DIR = os.path.join(BASE_DIR, "data", "research", "experiments")
MODEL_DIR = os.path.join(BASE_DIR, "data", "research", "models")
INFRA_DIR = os.path.join(BASE_DIR, "data", "research", "infrastructure")
MANIFEST_PATH = os.path.join(BASE_DIR, "data", "research", "dataset_manifest.json")
REPORT_PATH = os.path.join(EXP_DIR, "research_experiments_report.json")
ROADS_SUMMARY_PATH = os.path.join(INFRA_DIR, "osm_roads_summary.json")
ROADS_GEOJSON_PATH = os.path.join(INFRA_DIR, "osm_roads_and_bridges.geojson")
OVERLAY_META_PATH = os.path.join(BASE_DIR, "frontend", "overlays", "research", "metadata.json")

GRID_XMIN, GRID_YMAX, GRID_RES = 80.84, 18.02, 0.0015
GRID_H, GRID_W = 1147, 1187

REQUIRED_RUNTIME_ASSETS = [
    ("dataset_manifest", MANIFEST_PATH),
    ("experiments_report", REPORT_PATH),
    ("susceptibility_models_stack", os.path.join(EXP_DIR, "susceptibility_models_stack.tif")),
    ("mandal_lookup", os.path.join(RASTER_DIR, "mandal_lookup.json")),
    ("mandal_mask", os.path.join(RASTER_DIR, "mandal_mask.tif")),
    ("terrain_hydro", os.path.join(RASTER_DIR, "terrain_hydro.tif")),
    ("landcover_soil_water", os.path.join(RASTER_DIR, "landcover_soil_water.tif")),
    ("rainfall_chirps", os.path.join(RASTER_DIR, "rainfall_chirps.tif")),
    ("sentinel2_optical", os.path.join(RASTER_DIR, "sentinel2_optical.tif")),
    ("hydro_distance", os.path.join(RASTER_DIR, "hydro_distance.tif")),
    ("population_aligned", os.path.join(RASTER_DIR, "population_aligned.tif")),
    ("s1_2020_aug", os.path.join(S1_DIR, "s1_2020_aug.tif")),
    ("s1_2022_jul", os.path.join(S1_DIR, "s1_2022_jul.tif")),
    ("s1_2023_jul", os.path.join(S1_DIR, "s1_2023_jul.tif")),
    ("s1_2024_jul", os.path.join(S1_DIR, "s1_2024_jul.tif")),
    ("s1_2024_sep", os.path.join(S1_DIR, "s1_2024_sep.tif")),
    ("xgboost_model", os.path.join(MODEL_DIR, "xgboost_physical.joblib")),
    ("hybrid_model", os.path.join(MODEL_DIR, "hybrid_mcdm_xgb.joblib")),
    ("osm_roads_summary", ROADS_SUMMARY_PATH),
    ("osm_roads_geojson", ROADS_GEOJSON_PATH),
]


class ResearchDataMissingError(RuntimeError):
    """Raised when required research rasters, models, or experiment outputs are absent."""

    def __init__(self, message: str, missing_files: Optional[List[str]] = None) -> None:
        super().__init__(message)
        self.missing_files = missing_files or []


class ResearchIntelligenceService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loaded = False
        self._report: Dict[str, Any] = {}
        self._manifest: Dict[str, Any] = {}
        self._roads_summary: Dict[str, Any] = {}
        self._overlay_meta: Dict[str, Any] = {}
        self._mandal_lookup: List[Dict[str, Any]] = []
        self._mandal_mask: Optional[np.ndarray] = None
        self._th: Optional[np.ndarray] = None
        self._lsw: Optional[np.ndarray] = None
        self._rain: Optional[np.ndarray] = None
        self._s2: Optional[np.ndarray] = None
        self._hd: Optional[np.ndarray] = None
        self._susc_stack: Optional[np.ndarray] = None
        self._s1_events: Dict[str, np.ndarray] = {}
        self._xgb_bundle: Optional[Dict[str, Any]] = None
        self._hyb_bundle: Optional[Dict[str, Any]] = None
        self._shap_explainer: Optional[shap.TreeExplainer] = None

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        with self._lock:
            if self._loaded:
                return
            if os.path.exists(REPORT_PATH):
                with open(REPORT_PATH, "r", encoding="utf-8") as f:
                    self._report = json.load(f)
            if os.path.exists(MANIFEST_PATH):
                with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
                    self._manifest = json.load(f)
            if os.path.exists(ROADS_SUMMARY_PATH):
                with open(ROADS_SUMMARY_PATH, "r", encoding="utf-8") as f:
                    self._roads_summary = json.load(f)
            if os.path.exists(OVERLAY_META_PATH):
                with open(OVERLAY_META_PATH, "r", encoding="utf-8") as f:
                    self._overlay_meta = json.load(f)
            mlookup_path = os.path.join(RASTER_DIR, "mandal_lookup.json")
            if os.path.exists(mlookup_path):
                with open(mlookup_path, "r", encoding="utf-8") as f:
                    self._mandal_lookup = json.load(f)

            def _read(path: str) -> Optional[np.ndarray]:
                return tifffile.imread(path) if os.path.exists(path) else None

            self._mandal_mask = _read(os.path.join(RASTER_DIR, "mandal_mask.tif"))
            self._th = _read(os.path.join(RASTER_DIR, "terrain_hydro.tif"))
            self._lsw = _read(os.path.join(RASTER_DIR, "landcover_soil_water.tif"))
            self._rain = _read(os.path.join(RASTER_DIR, "rainfall_chirps.tif"))
            self._s2 = _read(os.path.join(RASTER_DIR, "sentinel2_optical.tif"))
            self._hd = _read(os.path.join(RASTER_DIR, "hydro_distance.tif"))
            self._susc_stack = _read(os.path.join(EXP_DIR, "susceptibility_models_stack.tif"))

            for ev_id in ["2020_aug", "2022_jul", "2023_jul", "2024_jul", "2024_sep"]:
                p = os.path.join(S1_DIR, f"s1_{ev_id}.tif")
                if os.path.exists(p):
                    self._s1_events[ev_id] = tifffile.imread(p)

            xgb_path = os.path.join(MODEL_DIR, "xgboost_physical.joblib")
            if os.path.exists(xgb_path):
                self._xgb_bundle = joblib.load(xgb_path)
                self._shap_explainer = shap.TreeExplainer(self._xgb_bundle["model"])
            hyb_path = os.path.join(MODEL_DIR, "hybrid_mcdm_xgb.joblib")
            if os.path.exists(hyb_path):
                self._hyb_bundle = joblib.load(hyb_path)

            self._loaded = not bool(self.get_missing_runtime_files())
            logger.info("ResearchIntelligenceService initialized cleanly.")

    @staticmethod
    def get_missing_runtime_files() -> List[str]:
        return [
            os.path.relpath(path, BASE_DIR).replace("\\", "/")
            for _, path in REQUIRED_RUNTIME_ASSETS
            if not os.path.exists(path)
        ]

    @staticmethod
    def _clean_val(v: Any) -> Optional[float]:
        try:
            fv = float(v)
            return round(fv, 4) if np.isfinite(fv) else None
        except Exception:
            return None

    def get_data_status(self) -> Dict[str, Any]:
        self._ensure_loaded()
        static_status = []
        for key, info in (self._manifest.get("static_layers") or {}).items():
            full_path = os.path.join(BASE_DIR, info["path"])
            static_status.append({
                "layer_key": key,
                "provider": info.get("provider"),
                "shape": info.get("shape"),
                "bands": info.get("bands"),
                "size_mb": round(info.get("size_bytes", 0) / (1024 * 1024), 2),
                "nan_pct": info.get("nan_pct"),
                "verified_on_disk": os.path.exists(full_path),
            })

        s1_status = []
        for ev_id, info in (self._manifest.get("sentinel1_events") or {}).items():
            r = info.get("raster") or {}
            path = r.get("path")
            s1_status.append({
                "event_id": ev_id,
                "label": info.get("label"),
                "status": info.get("status", "OK"),
                "matched_tracks": info.get("matched_tracks", []),
                "pre_window": info.get("pre_window"),
                "post_window": info.get("post_window"),
                "verified_on_disk": bool(path and os.path.exists(os.path.join(BASE_DIR, path))),
            })

        from backend.app.services.flood_risk_service import FloodRiskAssessmentService

        weather_key_set = bool(os.getenv("GOOGLE_WEATHER_API_KEY"))
        missing_research = self.get_missing_runtime_files()
        missing_base = FloodRiskAssessmentService.get_missing_base_files()
        if missing_base and missing_research:
            sys_status = "BASE_AND_RESEARCH_DATA_MISSING"
        elif missing_base:
            sys_status = "BASE_DATA_MISSING"
        elif missing_research:
            sys_status = "RESEARCH_DATA_MISSING"
        else:
            sys_status = "RESEARCH_VALIDATED_PIPELINE_READY"

        return {
            "system_status": sys_status,
            "missing_count": len(missing_research),
            "missing_required_files": missing_research,
            "base_app_data_ready": len(missing_base) == 0,
            "missing_base_count": len(missing_base),
            "missing_base_files": missing_base,
            "remediation": (
                "Install missing archive(s) per README.md Section 9.1 (PRAVAH360_Base_App_Data_v1.0.zip and/or PRAVAH360_Research_Data_v1.0.zip), "
                "then run python scripts/validate_base_data.py and python scripts/research/validate_research_data.py"
                if (missing_base or missing_research)
                else None
            ),
            "study_area": self._manifest.get("study_area", "Lower Godavari Basin (21 Mandals)"),
            "harmonized_grid": {
                "crs": self._manifest.get("crs", "EPSG:4326"),
                "resolution_deg": self._manifest.get("pixel_size_deg", GRID_RES),
                "approx_resolution_m": self._manifest.get("approx_resolution_m", 165),
                "dimensions": [GRID_H, GRID_W],
            },
            "static_datasets": static_status,
            "sentinel1_events": s1_status,
            "infrastructure_vectors": {
                "osm_roads_and_bridges_loaded": os.path.exists(ROADS_GEOJSON_PATH),
                "road_features_inside_21_mandals": self._roads_summary.get("total_features_inside_21_mandals", 0),
                "bridge_segments": self._roads_summary.get("total_bridge_segments", 0),
                "total_road_km": self._roads_summary.get("total_road_km", 0.0),
            },
            "models_status": {
                "xgboost_loaded": self._xgb_bundle is not None,
                "hybrid_mcdm_xgb_loaded": self._hyb_bundle is not None,
                "shap_explainer_ready": self._shap_explainer is not None,
                "validation_protocol": "5-Fold Spatial Block CV + Retrospective Held-Out (2022_jul), Chronological Forward (2020+2022->2023+2024) & Cross-Basin (East->West)",
            },
            "external_services": {
                "google_weather_api": "ACTIVE" if weather_key_set else "API_KEY_NOT_CONFIGURED (dormant)",
                "open_meteo_stream": "REAL_HTTP_HEALTH_CHECK",
                "cwc_wrd_gauges": "STORED_BENCHMARK_RECORDS_AND_SCENARIO_SIMULATION (not live agency telemetry)",
                "glofas": "FUTURE_SCOPE_NOT_INTEGRATED",
            },
            "caveats": self._manifest.get("caveats", []),
        }

    def _require_report(self) -> Dict[str, Any]:
        self._ensure_loaded()
        if not self._report:
            raise ResearchDataMissingError(
                "Research experiments report is missing. Extract PRAVAH360_Research_Data_v1.0.zip to restore data/research/.",
                missing_files=self.get_missing_runtime_files(),
            )
        return self._report

    def get_benchmark_report(self) -> Dict[str, Any]:
        return self._require_report()

    def get_sar_events_summary(self) -> Dict[str, Any]:
        sar = dict(self._require_report().get("sar_multi_event_summary") or {})
        sar["leaflet_overlays"] = self._overlay_meta
        return sar

    def get_all_mandals_exposure(self) -> Dict[str, Any]:
        rows = self._require_report().get("mandal_exposure_hybrid") or []
        enriched = []
        for idx, r in enumerate(rows):
            # Emergency Decision Support composite priority index (0-100): combines exposure, SAR recurrence, road & facility vulnerability
            pop_score = min(r.get("potentially_exposed_pop_hyb", 0) / 550000.0, 1.0) * 40.0
            sar_score = min(r.get("sar_recurrent_flood_km2", 0) / 200.0, 1.0) * 30.0
            infra_score = min((r.get("roads_km_high_susceptibility", 0) / 350.0) * 0.6 + (r.get("facilities_high_susceptibility", 0) / 30.0) * 0.4, 1.0) * 30.0
            priority = round(pop_score + sar_score + infra_score, 1)
            tier = "CRITICAL" if priority >= 65 else ("HIGH" if priority >= 45 else ("MODERATE" if priority >= 25 else "LOW"))
            enriched.append({
                "priority_rank": idx + 1,
                "dss_priority_score": priority,
                "dss_priority_tier": tier,
                **r,
            })
        enriched.sort(key=lambda x: x["dss_priority_score"], reverse=True)
        for rank_i, item in enumerate(enriched, 1):
            item["priority_rank"] = rank_i
        return {
            "methodology": "Composite exposure index combining WorldPop cell exposure (40%), Multi-Event SAR flood recurrence (30%), and OSM Road/Facility hazard intersection (30%). Distinguishes estimated exposure from confirmed damage.",
            "mandals_count": len(enriched),
            "mandals": enriched,
        }

    def analyze_point(self, lat: float, lon: float) -> Dict[str, Any]:
        self._ensure_loaded()
        c = int((lon - GRID_XMIN) / GRID_RES)
        r = int((GRID_YMAX - lat) / GRID_RES)
        in_grid = (0 <= r < GRID_H) and (0 <= c < GRID_W)
        if not in_grid:
            return {"in_study_grid": False, "lat": lat, "lon": lon, "error": "Coordinate outside Lower Godavari 165m research grid"}
        missing_files = self.get_missing_runtime_files()
        if self._th is None or self._lsw is None or self._rain is None or self._s2 is None or self._hd is None or self._xgb_bundle is None:
            raise ResearchDataMissingError(
                "Required research GeoTIFFs or model artifacts are missing; point extraction and SHAP inference cannot run.",
                missing_files=missing_files,
            )

        mid = int(self._mandal_mask[r, c]) if self._mandal_mask is not None else -1
        mandal_info = next((m for m in self._mandal_lookup if m["id"] == mid), None)

        feats = {
            "elevation": self._clean_val(self._th[r, c, 0]),
            "slope": self._clean_val(self._th[r, c, 1]),
            "curvature": self._clean_val(self._th[r, c, 3]),
            "hand": self._clean_val(self._th[r, c, 4]),
            "upa_log": self._clean_val(self._th[r, c, 5]),
            "twi": self._clean_val(self._th[r, c, 6]),
            "spi": self._clean_val(self._th[r, c, 7]),
            "dist_river_m": self._clean_val(self._hd[r, c, 0]) if self._hd is not None else None,
            "drainage_density": self._clean_val(self._hd[r, c, 1]) if self._hd is not None else None,
            "crop_frac": self._clean_val(self._lsw[r, c, 2]) if self._lsw is not None else None,
            "built_frac": self._clean_val(self._lsw[r, c, 3]) if self._lsw is not None else None,
            "clay_pct": self._clean_val(self._lsw[r, c, 5]) if self._lsw is not None else None,
            "bulk_density": self._clean_val(self._lsw[r, c, 7]) if self._lsw is not None else None,
            "ndvi_dry": self._clean_val(self._s2[r, c, 0]) if self._s2 is not None else None,
            "mndwi_dry": self._clean_val(self._s2[r, c, 2]) if self._s2 is not None else None,
            "rain_monsoon_mean_mm": self._clean_val(self._rain[r, c, 1]) if self._rain is not None else None,
        }
        dist_road_m = self._clean_val(self._hd[r, c, 2]) if self._hd is not None else None
        jrc_occ = self._clean_val(self._lsw[r, c, 8]) if self._lsw is not None else 0.0
        is_perm_water = bool((jrc_occ or 0.0) >= 50.0)

        # Model scores from stack: ["AHP", "TOPSIS", "VIKOR", "Random_Forest", "XGBoost", "Hybrid_MCDM_XGB"]
        model_scores = {}
        if self._susc_stack is not None and mid >= 0:
            names = ["AHP", "TOPSIS", "VIKOR", "Random_Forest", "XGBoost", "Hybrid_MCDM_XGB"]
            for i, mname in enumerate(names):
                model_scores[mname] = self._clean_val(self._susc_stack[r, c, i])

        # Observed multi-event SAR history at exact coordinate
        sar_history = {}
        flooded_event_count = 0
        sl = feats["slope"] if feats["slope"] is not None else 99.0
        for ev_id, arr in self._s1_events.items():
            vv_pre, vh_pre, vv_post, vh_post, dvv, dvh = [float(arr[r, c, k]) for k in range(6)]
            is_f = bool((not is_perm_water) and sl < 5.0 and vh_post <= -19.0 and vv_post <= -13.0 and (dvh <= -2.0 or dvv <= -2.0))
            if is_f and ev_id != "2024_sep":
                flooded_event_count += 1
            sar_history[ev_id] = {
                "inundation_detected": is_f,
                "vv_post_db": round(vv_post, 2) if np.isfinite(vv_post) else None,
                "vh_post_db": round(vh_post, 2) if np.isfinite(vh_post) else None,
                "dvh_db": round(dvh, 2) if np.isfinite(dvh) else None,
            }

        # Real-time local SHAP explanation via TreeExplainer on loaded XGBoost model
        shap_payload = None
        if self._xgb_bundle is not None and self._shap_explainer is not None:
            feat_order = self._xgb_bundle["features"]
            x_vec = np.array([[feats[k] if feats[k] is not None else np.nan for k in feat_order]], dtype=np.float32)
            x_imp = self._xgb_bundle["imputer"].transform(x_vec)
            prob_xgb = float(self._xgb_bundle["model"].predict_proba(x_imp)[0, 1])
            sv = self._shap_explainer.shap_values(x_imp)[0]
            base_val = float(self._shap_explainer.expected_value)
            if isinstance(base_val, (list, np.ndarray)):
                base_val = float(base_val[0])

            contribs = []
            for idx, fname in enumerate(feat_order):
                contribs.append({
                    "feature": fname,
                    "raw_value": feats[fname],
                    "shap_value": round(float(sv[idx]), 4),
                    "direction": "increases_risk" if sv[idx] > 0 else "decreases_risk",
                })
            contribs.sort(key=lambda x: abs(x["shap_value"]), reverse=True)

            top_pos = [x for x in contribs if x["shap_value"] > 0.05][:3]
            top_neg = [x for x in contribs if x["shap_value"] < -0.05][:2]
            risk_label = "High/Very High" if prob_xgb >= 0.50 else "Low/Moderate"
            reasons = [f"{p['feature']}={p['raw_value']} (SHAP {p['shap_value']:+.2f})" for p in top_pos]
            mitig = [f"{n['feature']}={n['raw_value']} (SHAP {n['shap_value']:+.2f})" for n in top_neg]
            narrative = f"XGBoost predicts {risk_label} susceptibility (p={prob_xgb:.3f}). "
            if reasons:
                narrative += "Primary upward drivers: " + ", ".join(reasons) + ". "
            if mitig:
                narrative += "Primary mitigating factors: " + ", ".join(mitig) + "."

            shap_payload = {
                "model": "XGBoost (Spatial-Block-Validated Physical Model)",
                "predicted_probability": round(prob_xgb, 4),
                "base_log_odds": round(base_val, 4),
                "top_contributions": contribs[:8],
                "all_contributions": contribs,
                "narrative": narrative.strip(),
                "uncertainty_note": "Raw model scores reflect historical SAR flood similarity (2020-2024); see Spatial Block Brier (0.044) & ECE (0.020) for empirical calibration spread.",
            }

        return {
            "in_study_grid": True,
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "mandal": mandal_info["name"] if mandal_info else "Outside 21 GADM Mandals",
            "district": mandal_info["district"] if mandal_info else None,
            "is_permanent_water_jrc": is_perm_water,
            "jrc_occurrence_pct": jrc_occ,
            "dist_road_m": dist_road_m,
            "physical_features": feats,
            "model_scores": model_scores,
            "observed_sar_events": sar_history,
            "observed_sar_flood_count": flooded_event_count,
            "shap_explanation": shap_payload,
        }

    def infer_custom_scenario(self, features: Dict[str, float]) -> Dict[str, Any]:
        """Run live XGBoost + TreeExplainer SHAP inference on user-supplied physical conditioning values."""
        self._ensure_loaded()
        if self._xgb_bundle is None or self._shap_explainer is None:
            raise ResearchDataMissingError(
                "Trained XGBoost model artifact is missing. Extract PRAVAH360_Research_Data_v1.0.zip to restore data/research/models/.",
                missing_files=self.get_missing_runtime_files(),
            )
        feat_order = self._xgb_bundle["features"]
        x_vec = np.array([[features.get(f, np.nan) for f in feat_order]], dtype=np.float32)
        x_imp = self._xgb_bundle["imputer"].transform(x_vec)
        prob = float(self._xgb_bundle["model"].predict_proba(x_imp)[0, 1])
        sv = self._shap_explainer.shap_values(x_imp)[0]
        contribs = [
            {"feature": f, "input_value": round(float(x_imp[0, i]), 4), "shap_value": round(float(sv[i]), 4)}
            for i, f in enumerate(feat_order)
        ]
        contribs.sort(key=lambda x: abs(x["shap_value"]), reverse=True)
        tier = "Very High" if prob >= 0.70 else ("High" if prob >= 0.50 else ("Moderate" if prob >= 0.30 else "Low"))
        return {
            "model": "XGBoost_16_Physical_Predictors",
            "predicted_probability": round(prob, 4),
            "susceptibility_tier": tier,
            "top_shap_contributions": contribs[:8],
        }


research_intelligence_service = ResearchIntelligenceService()
