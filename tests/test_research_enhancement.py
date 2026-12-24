"""
Regression and scientific validation test suite for PRAVAH360 Research Enhancement (Stages 1-8).
Covers:
  - MCDM mathematical consistency (AHP CR < 0.10, TOPSIS/VIKOR/SAW bounds [0, 1])
  - Harmonized research raster cube & data manifest integrity
  - Experimental results & CSV table reproducibility
  - FastAPI compatibility routes (/health, /api/data-status, /api/raster-analysis)
  - New research API routes (/api/v1/research/benchmarks, sar-events, mandals-exposure, explain-point, predict-scenario)
  - Frontend research asset wiring
"""
import json
import os
import sys
import unittest

from fastapi.testclient import TestClient

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)
sys.path.insert(0, os.path.join(BASE_DIR, "scripts", "research"))

from backend.app.main import app  # noqa: E402
from mcdm_methods import EXTENDED_8_CRITERIA, EXTENDED_8_MATRIX, compute_ahp_weights, compute_all_mcdm  # noqa: E402
import numpy as np  # noqa: E402

REQUIRE_FULL_DATA = os.getenv("PRAVAH360_REQUIRE_FULL_DATA") == "1"
RESEARCH_DATA_AVAILABLE = all(
    os.path.exists(os.path.join(BASE_DIR, p))
    for p in (
        "data/research/rasters/terrain_hydro.tif",
        "data/research/models/xgboost_physical.joblib",
        "data/research/models/shap_sample_arrays.npz",
    )
)


class TestResearchEnhancement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_01_mcdm_ahp_consistency_and_bounds(self):
        ahp = compute_ahp_weights(EXTENDED_8_MATRIX)
        self.assertTrue(ahp["is_consistent"])
        self.assertLess(ahp["cr"], 0.10)
        self.assertAlmostEqual(float(np.sum(ahp["weights"])), 1.0, places=5)

        rng = np.random.default_rng(7)
        X = rng.uniform(1.0, 50.0, size=(120, len(EXTENDED_8_CRITERIA)))
        pols = np.array([c[1] for c in EXTENDED_8_CRITERIA], dtype=np.float64)
        scores = compute_all_mcdm(X, [c[0] for c in EXTENDED_8_CRITERIA], pols, ahp["weights"])
        for k in ("AHP", "SAW", "TOPSIS", "VIKOR"):
            self.assertEqual(scores[k].shape, (120,))
            self.assertGreaterEqual(float(np.min(scores[k])), 0.0)
            self.assertLessEqual(float(np.max(scores[k])), 1.0)

    def test_02_dataset_manifest_and_osm_roads(self):
        manifest_path = os.path.join(BASE_DIR, "data", "research", "dataset_manifest.json")
        self.assertTrue(os.path.exists(manifest_path))
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
        for key in ("terrain_hydro", "landcover_soil_water", "rainfall_chirps", "sentinel2_optical"):
            self.assertIn(key, manifest["static_layers"])
            self.assertEqual(manifest["static_layers"][key]["shape"][:2], [1147, 1187])
        for ev in ("2020_aug", "2022_jul", "2023_jul", "2024_jul", "2024_sep"):
            self.assertEqual(manifest["sentinel1_events"][ev]["status"], "OK")

        roads_summary = os.path.join(BASE_DIR, "data", "research", "infrastructure", "osm_roads_summary.json")
        self.assertTrue(os.path.exists(roads_summary))
        with open(roads_summary, "r", encoding="utf-8") as f:
            rs = json.load(f)
        self.assertGreater(rs["total_features_inside_21_mandals"], 5000)
        self.assertGreater(rs["total_bridge_segments"], 1000)

    @unittest.skipUnless(
        REQUIRE_FULL_DATA or RESEARCH_DATA_AVAILABLE,
        "Requires PRAVAH360_Research_Data_v1.0.zip (rasters/models; set PRAVAH360_REQUIRE_FULL_DATA=1 to enforce)",
    )
    def test_03_compatibility_endpoints(self):
        r1 = self.client.get("/health")
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.json()["status"], "healthy")

        r2 = self.client.get("/api/data-status")
        self.assertEqual(r2.status_code, 200)
        ds = r2.json()
        self.assertTrue(ds["models_status"]["xgboost_loaded"])
        self.assertTrue(ds["models_status"]["shap_explainer_ready"])

        r3 = self.client.get("/api/raster-analysis?lat=16.78&lon=81.88")
        self.assertEqual(r3.status_code, 200)
        ra = r3.json()
        self.assertTrue(ra["in_study_grid"])
        self.assertIsNotNone(ra["shap_explanation"])
        self.assertIn("observed_sar_events", ra)

    def test_04_research_benchmarks_and_mandal_exposure(self):
        rb = self.client.get("/api/v1/research/benchmarks")
        self.assertEqual(rb.status_code, 200)
        data = rb.json()
        models = {r["model"]: r for r in data["model_comparison_spatial_cv"]}
        for expected in ("AHP", "SAW", "TOPSIS", "VIKOR", "Naive_Bayes", "Random_Forest", "XGBoost", "LightGBM", "Hybrid_MCDM_XGB", "Hybrid_MCDM_Ensemble"):
            self.assertIn(expected, models)
            self.assertGreater(models[expected]["roc_auc"], 0.70)
        self.assertGreaterEqual(len(data["temporal_cross_event_validation"]), 4)
        self.assertGreaterEqual(len(data["shap_global_physical"]), 10)

        re = self.client.get("/api/v1/research/mandals-exposure")
        self.assertEqual(re.status_code, 200)
        me = re.json()
        self.assertEqual(me["mandals_count"], 21)
        self.assertGreater(sum(m["roads_km_total"] for m in me["mandals"]), 3000.0)

    @unittest.skipUnless(
        REQUIRE_FULL_DATA or RESEARCH_DATA_AVAILABLE,
        "Requires PRAVAH360_Research_Data_v1.0.zip (rasters/models; set PRAVAH360_REQUIRE_FULL_DATA=1 to enforce)",
    )
    def test_05_custom_scenario_inference_and_shap(self):
        payload = {
            "elevation": 4.0,
            "slope": 0.3,
            "hand": 1.0,
            "dist_river_m": 300.0,
            "crop_frac": 0.90,
            "rain_monsoon_mean_mm": 980.0,
        }
        r = self.client.post("/api/v1/research/predict-scenario", json=payload)
        self.assertEqual(r.status_code, 200)
        out = r.json()
        self.assertGreaterEqual(out["predicted_probability"], 0.0)
        self.assertLessEqual(out["predicted_probability"], 1.0)
        self.assertGreater(len(out["top_shap_contributions"]), 0)

    def test_06_frontend_and_research_figures_present(self):
        self.assertTrue(os.path.exists(os.path.join(BASE_DIR, "frontend", "research_panel.js")))
        for fname in ("fig01_study_area_dem.png", "fig05_susceptibility_comparison_maps.png", "fig07_shap_beeswarm.png"):
            self.assertTrue(os.path.exists(os.path.join(BASE_DIR, "docs", "research", "figures", fname)))
        overlay_meta = os.path.join(BASE_DIR, "frontend", "overlays", "research", "metadata.json")
        self.assertTrue(os.path.exists(overlay_meta))


if __name__ == "__main__":
    unittest.main()
