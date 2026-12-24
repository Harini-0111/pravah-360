"""
CI & Fresh-Clone Missing-Data Startup and 503 Diagnostic Verification Suite.

Verifies without touching or modifying any real local datasets that:
1. Importing backend.app.main succeeds even when Base App Data and Research Data are missing.
2. /health, /api/v1/health, and /api/data-status remain accessible (HTTP 200).
3. GIS/boundary endpoints return structured HTTP 503 BASE_DATA_MISSING (not 500 or fabricated values).
4. Research raster/ML/SHAP endpoints return structured HTTP 503 RESEARCH_DATA_MISSING.
"""
import copy
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

import backend.app.main as main_mod
import backend.app.services.flood_risk_service as frs_mod
import backend.app.services.geographic_identification_service as gis_mod
import backend.app.services.research_intelligence_service as ris_mod
from backend.app.api import endpoints as ep_mod


class TestMissingDataStartupBehavior(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp_obj = tempfile.TemporaryDirectory()
        cls.tmp = cls.tmp_obj.name
        for sub in ("data/monitoring", "data/operations", "data/community"):
            os.makedirs(os.path.join(cls.tmp, sub), exist_ok=True)

        # Snapshot globals cleanly for guaranteed restoration
        cls._orig_frs_base = frs_mod.BASE_DIR
        cls._orig_frs_files = list(frs_mod.MANDATORY_BASE_FILES)
        cls._orig_frs_inst = frs_mod.FloodRiskAssessmentService._instance
        cls._orig_ep_risk = ep_mod.risk_service
        cls._orig_ep_geo = ep_mod.geo_service
        cls._orig_ep_ops_geo = ep_mod.ops_service.geo_service
        cls._orig_ep_ops_risk = ep_mod.ops_service.risk_service
        cls._orig_ep_weather_geo = ep_mod.weather_service.geo_service
        cls._orig_main_bounds = main_mod.BOUNDARIES_GEOJSON

        cls._orig_ris_paths = {
            "BASE_DIR": ris_mod.BASE_DIR,
            "RASTER_DIR": ris_mod.RASTER_DIR,
            "S1_DIR": ris_mod.S1_DIR,
            "EXP_DIR": ris_mod.EXP_DIR,
            "MODEL_DIR": ris_mod.MODEL_DIR,
            "INFRA_DIR": ris_mod.INFRA_DIR,
            "MANIFEST_PATH": ris_mod.MANIFEST_PATH,
            "REPORT_PATH": ris_mod.REPORT_PATH,
            "ROADS_SUMMARY_PATH": ris_mod.ROADS_SUMMARY_PATH,
            "ROADS_GEOJSON_PATH": ris_mod.ROADS_GEOJSON_PATH,
            "REQUIRED_RUNTIME_ASSETS": copy.deepcopy(ris_mod.REQUIRED_RUNTIME_ASSETS),
        }
        cls._orig_ris_inst = ris_mod.research_intelligence_service

        # Rebind module directories strictly to empty TemporaryDirectory
        tmp_path = Path(cls.tmp)
        frs_mod.BASE_DIR = tmp_path
        frs_mod.MANDATORY_BASE_FILES = [tmp_path / p.relative_to(cls._orig_frs_base) for p in cls._orig_frs_files]
        frs_mod.FloodRiskAssessmentService._instance = None

        isolated_risk = frs_mod.FloodRiskAssessmentService()
        isolated_geo = gis_mod.GeographicIdentificationService(base_dir=cls.tmp)
        ep_mod.risk_service = isolated_risk
        ep_mod.geo_service = isolated_geo
        ep_mod.ops_service.geo_service = isolated_geo
        ep_mod.ops_service.risk_service = isolated_risk
        ep_mod.weather_service.geo_service = isolated_geo
        main_mod.BOUNDARIES_GEOJSON = os.path.join(cls.tmp, "data", "processed", "boundaries", "lower_godavari_mandals.geojson")

        ris_mod.BASE_DIR = cls.tmp
        ris_mod.RASTER_DIR = os.path.join(cls.tmp, "data", "research", "rasters")
        ris_mod.S1_DIR = os.path.join(ris_mod.RASTER_DIR, "s1_events")
        ris_mod.EXP_DIR = os.path.join(cls.tmp, "data", "research", "experiments")
        ris_mod.MODEL_DIR = os.path.join(cls.tmp, "data", "research", "models")
        ris_mod.INFRA_DIR = os.path.join(cls.tmp, "data", "research", "infrastructure")
        ris_mod.MANIFEST_PATH = os.path.join(cls.tmp, "data", "research", "dataset_manifest.json")
        ris_mod.REPORT_PATH = os.path.join(ris_mod.EXP_DIR, "research_experiments_report.json")
        ris_mod.ROADS_SUMMARY_PATH = os.path.join(ris_mod.INFRA_DIR, "osm_roads_summary.json")
        ris_mod.ROADS_GEOJSON_PATH = os.path.join(ris_mod.INFRA_DIR, "osm_roads_and_bridges.geojson")
        ris_mod.REQUIRED_RUNTIME_ASSETS = [
            (k, os.path.join(cls.tmp, os.path.relpath(p, cls._orig_ris_paths["BASE_DIR"])))
            for k, p in cls._orig_ris_paths["REQUIRED_RUNTIME_ASSETS"]
        ]
        isolated_ris = ris_mod.ResearchIntelligenceService()
        main_mod.research_intelligence_service = isolated_ris
        ep_mod.research_intelligence_service = isolated_ris

        cls.client = TestClient(main_mod.app, raise_server_exceptions=False)

    @classmethod
    def tearDownClass(cls):
        frs_mod.BASE_DIR = cls._orig_frs_base
        frs_mod.MANDATORY_BASE_FILES = cls._orig_frs_files
        frs_mod.FloodRiskAssessmentService._instance = cls._orig_frs_inst
        ep_mod.risk_service = cls._orig_ep_risk
        ep_mod.geo_service = cls._orig_ep_geo
        ep_mod.ops_service.geo_service = cls._orig_ep_ops_geo
        ep_mod.ops_service.risk_service = cls._orig_ep_ops_risk
        ep_mod.weather_service.geo_service = cls._orig_ep_weather_geo
        main_mod.BOUNDARIES_GEOJSON = cls._orig_main_bounds

        for attr, val in cls._orig_ris_paths.items():
            setattr(ris_mod, attr, val)
        main_mod.research_intelligence_service = cls._orig_ris_inst
        ep_mod.research_intelligence_service = cls._orig_ris_inst

        cls.tmp_obj.cleanup()

    def test_01_lazy_service_constructors_perform_no_file_reads(self):
        self.assertFalse(ep_mod.risk_service._load_attempted)
        self.assertFalse(ep_mod.geo_service._boundary_load_attempted)
        self.assertFalse(ep_mod.research_intelligence_service._loaded)

    def test_02_health_and_data_status_accessible_without_archives(self):
        for route in ("/health", "/api/v1/health"):
            res = self.client.get(route)
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["status"], "healthy")

        ds = self.client.get("/api/data-status")
        self.assertEqual(ds.status_code, 200)
        body = ds.json()
        self.assertEqual(body["system_status"], "BASE_AND_RESEARCH_DATA_MISSING")
        self.assertFalse(body["base_app_data_ready"])
        self.assertFalse(body["models_status"]["xgboost_loaded"])
        self.assertFalse(body["models_status"]["shap_explainer_ready"])
        self.assertGreater(body["missing_base_count"], 0)
        self.assertGreater(body["missing_count"], 0)

    def test_03_missing_base_data_returns_503_base_data_missing(self):
        routes = [
            "/api/v1/boundaries/mandals-geojson",
            "/api/v1/monitoring/ap-districts-geojson",
            "/api/v1/geographic/identify-point?lat=16.78&lon=81.88",
            "/api/v1/risk/assessment",
            "/api/v1/risk/mandals",
            "/api/v1/risk/mandal/Amalapuram",
            "/api/v1/risk/evaluate-point?lat=16.78&lon=81.88",
            "/api/v1/flood-risk/markers",
            "/api/v1/flood-risk/alerts",
            "/api/v1/operations/resident/view?lat=16.78&lon=81.88",
            "/api/v1/operations/district/overview",
        ]
        for route in routes:
            res = self.client.get(route)
            self.assertEqual(res.status_code, 503, f"Expected 503 on {route}, got {res.status_code}: {res.text}")
            payload = res.json()
            self.assertEqual(payload["error"], "BASE_DATA_MISSING", f"Route {route} payload: {payload}")
            self.assertTrue(payload.get("missing_files"))

    def test_04_missing_research_data_returns_503_research_data_missing(self):
        get_routes = [
            "/api/raster-analysis?lat=16.78&lon=81.88",
            "/api/v1/research/explain-point?lat=16.78&lon=81.88",
            "/api/v1/research/benchmarks",
            "/api/v1/research/sar-events",
            "/api/v1/research/mandals-exposure",
        ]
        for route in get_routes:
            res = self.client.get(route)
            self.assertEqual(res.status_code, 503, f"Expected 503 on {route}, got {res.status_code}: {res.text}")
            self.assertEqual(res.json()["error"], "RESEARCH_DATA_MISSING")

        res_post = self.client.post(
            "/api/v1/research/predict-scenario",
            json={
                "elevation": 4.0,
                "slope": 0.3,
                "hand": 1.0,
                "dist_river_m": 300.0,
                "crop_frac": 0.9,
                "rain_monsoon_mean_mm": 980.0,
            },
        )
        self.assertEqual(res_post.status_code, 503)
        self.assertEqual(res_post.json()["error"], "RESEARCH_DATA_MISSING")

    def test_05_non_gis_features_remain_available_without_archives(self):
        res_ev = self.client.get("/api/v1/events/historical")
        self.assertEqual(res_ev.status_code, 200)
        res_help = self.client.get("/api/v1/emergency/helplines")
        self.assertEqual(res_help.status_code, 200)


if __name__ == "__main__":
    unittest.main()
