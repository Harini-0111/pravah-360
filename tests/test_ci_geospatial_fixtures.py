"""
CI-Safe Synthetic Geospatial Fixture Tests [TEST-ONLY SYNTHETIC FIXTURES].

Provides deterministic coverage without requiring external Base/Research EO archives in CI:
1. Synthetic GeoJSON boundary loading & point/batch identification (GeographicIdentificationService)
2. WeatherService unconfigured API-key, TTL cache & transliteration search safety
3. Small synthetic GeoTIFF rasters (DEM, WorldCover, WorldPop) + HydroRIVERS/OSM GeoJSONs driving
   end-to-end FloodRiskAssessmentService lazy loading, AHP scoring, point evaluation, zonal stats,
   DEM-gap NoData preservation, and missing-data BaseAppDataMissingError diagnostics.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path

import numpy as np
import tifffile

import backend.app.services.flood_risk_service as frs_mod
from backend.app.services.flood_risk_service import BaseAppDataMissingError, FloodRiskAssessmentService
from backend.app.services.geographic_identification_service import GeographicIdentificationService
from backend.app.services.weather_service import WeatherService

# Synthetic polygon GeoJSON strictly for CI logic testing (NOT real GADM data)
SYNTHETIC_MANDALS = {
    "type": "FeatureCollection",
    "test_only_synthetic_fixture": True,
    "features": [
        {
            "type": "Feature",
            "properties": {
                "NAME_1": "AndhraPradesh",
                "NAME_2": "EastGodavari",
                "NAME_3": "Kottapeta",
                "GID_2": "TEST.2.1",
                "GID_3": "TEST.2.1.1",
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[81.80, 16.65], [81.95, 16.65], [81.95, 16.80], [81.80, 16.80], [81.80, 16.65]]],
            },
        },
        {
            "type": "Feature",
            "properties": {
                "NAME_1": "AndhraPradesh",
                "NAME_2": "WestGodavari",
                "NAME_3": "Kovvur",
                "GID_2": "TEST.2.2",
                "GID_3": "TEST.2.2.1",
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[80.85, 16.95], [81.77, 16.95], [81.77, 17.08], [80.85, 17.08], [80.85, 16.95]]],
            },
        },
    ],
}

SYNTHETIC_DISTRICTS = {
    "type": "FeatureCollection",
    "test_only_synthetic_fixture": True,
    "features": [
        {
            "type": "Feature",
            "properties": {"NAME_1": "AndhraPradesh", "NAME_2": "EastGodavari", "GID_2": "TEST.2.1"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[81.78, 16.60], [82.20, 16.60], [82.20, 17.10], [81.78, 17.10], [81.78, 16.60]]],
            },
        }
    ],
}

SYNTHETIC_RIVERS = {
    "type": "FeatureCollection",
    "test_only_synthetic_fixture": True,
    "features": [
        {
            "type": "Feature",
            "properties": {"ORD_STRA": 6, "MAIN_RIV": 1},
            "geometry": {
                "type": "LineString",
                "coordinates": [[81.85, 16.62], [81.85, 17.10]],
            },
        },
        {
            "type": "Feature",
            "properties": {"ORD_STRA": 2, "MAIN_RIV": 1},
            "geometry": {
                "type": "LineString",
                "coordinates": [[81.15, 16.96], [81.25, 17.05]],
            },
        },
    ],
}

SYNTHETIC_FACILITIES = {
    "type": "FeatureCollection",
    "test_only_synthetic_fixture": True,
    "features": [
        {
            "type": "Feature",
            "properties": {"name": "Synthetic Test Facility", "amenity": "hospital"},
            "geometry": {"type": "Point", "coordinates": [81.87, 16.72]},
        }
    ],
}

EMPTY_FACILITIES = {
    "type": "FeatureCollection",
    "test_only_synthetic_fixture": True,
    "features": [],
}


class TestCIGeospatialFixtures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp_obj = tempfile.TemporaryDirectory()
        cls.tmp = cls.tmp_obj.name
        bdir = os.path.join(cls.tmp, "data", "processed", "boundaries")
        os.makedirs(bdir, exist_ok=True)
        with open(os.path.join(bdir, "lower_godavari_mandals.geojson"), "w", encoding="utf-8") as f:
            json.dump(SYNTHETIC_MANDALS, f)
        with open(os.path.join(bdir, "andhra_pradesh_districts.geojson"), "w", encoding="utf-8") as f:
            json.dump(SYNTHETIC_DISTRICTS, f)

        cls.geo = GeographicIdentificationService(base_dir=cls.tmp)
        cls.weather = WeatherService(geo_service=cls.geo)

    @classmethod
    def tearDownClass(cls):
        cls.tmp_obj.cleanup()

    def test_01_lazy_boundary_loading_and_point_in_polygon(self):
        # Not loaded in __init__ until accessed
        fresh = GeographicIdentificationService(base_dir=self.tmp)
        self.assertFalse(fresh._boundary_load_attempted)

        res = fresh.identify_point(16.72, 81.88)
        self.assertTrue(fresh._boundary_load_attempted)
        self.assertTrue(res["is_valid_coordinate"])
        self.assertTrue(res["within_study_area"])
        self.assertEqual(res["mandal"], "Kothapeta")
        self.assertEqual(res["district"], "East Godavari")
        self.assertIsNone(res["village"])
        self.assertIn("unavailable", res["village_status"].lower())

    def test_02_outside_and_invalid_coordinates(self):
        outside = self.geo.identify_point(15.0, 84.0)
        self.assertTrue(outside["is_valid_coordinate"])
        self.assertFalse(outside["within_study_area"])
        self.assertIsNone(outside["mandal"])

        bad = self.geo.identify_point(95.0, 81.0)
        self.assertFalse(bad["is_valid_coordinate"])

    def test_03_batch_identification_and_transliteration_search(self):
        batch = self.geo.identify_points([{"lat": 17.01, "lon": 81.72}, {"lat": 15.0, "lon": 84.0}])
        self.assertEqual(len(batch), 2)
        self.assertEqual(batch[0]["mandal"], "Kovvur")
        self.assertIsNone(batch[1]["mandal"])

        found_exact = self.weather.search_locations("Kottapeta")
        self.assertGreater(len(found_exact), 0)
        self.assertEqual(found_exact[0]["mandal"], "Kothapeta")
        self.assertTrue(found_exact[0]["within_study_area"])

        found_norm = self.weather.search_locations("Kothapeta")
        self.assertGreater(len(found_norm), 0)
        self.assertEqual(found_norm[0]["mandal"], "Kothapeta")

    def test_04_weather_unconfigured_api_and_cache_safety(self):
        svc = WeatherService(geo_service=self.geo)
        svc.api_key = ""
        res = svc.get_unified_weather(16.72, 81.88)
        self.assertFalse(res["is_available"])
        self.assertEqual(res["api_status"], "API_KEY_NOT_CONFIGURED")
        self.assertTrue(res["flood_model_supported"])
        self.assertIn("Exploratory", res["flood_model_note"])

        svc._set_in_cache("ci_key", {"ok": True})
        self.assertEqual(svc._get_from_cache("ci_key", ttl=10.0), {"ok": True})
        self.assertIsNone(svc._get_from_cache("ci_key", ttl=0.0))

    def test_05_ahp_normalization_methods_work_without_rasters(self):
        self.assertEqual(FloodRiskAssessmentService.normalize_elevation_score(0.0), 1.0)
        self.assertEqual(FloodRiskAssessmentService.normalize_slope_score(0.5), 1.0)
        self.assertEqual(FloodRiskAssessmentService.normalize_river_distance_score(0.2), 1.0)
        self.assertEqual(FloodRiskAssessmentService.normalize_landcover_score(80), 1.0)
        self.assertEqual(FloodRiskAssessmentService.classify_risk(0.80), "Very High")
        self.assertEqual(FloodRiskAssessmentService.classify_risk(0.10), "Low")


class TestCIRasterAndFloodRiskFixtures(unittest.TestCase):
    """[TEST-ONLY SYNTHETIC FIXTURES] End-to-end FloodRiskAssessmentService raster + vector tests."""

    @classmethod
    def setUpClass(cls):
        cls.tmp_obj = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls.tmp_obj.name)

        cls._orig_base = frs_mod.BASE_DIR
        cls._orig_files = list(frs_mod.MANDATORY_BASE_FILES)
        cls._orig_inst = frs_mod.FloodRiskAssessmentService._instance

        for sub in (
            "data/processed/boundaries",
            "data/processed/rivers",
            "data/processed/landcover",
            "data/processed/population",
            "data/processed/infrastructure",
            "data/raw/dem",
        ):
            (cls.tmp / sub).mkdir(parents=True, exist_ok=True)

        (cls.tmp / "data/processed/boundaries/lower_godavari_mandals.geojson").write_text(
            json.dumps(SYNTHETIC_MANDALS), encoding="utf-8"
        )
        (cls.tmp / "data/processed/rivers/lower_godavari_hydrorivers.geojson").write_text(
            json.dumps(SYNTHETIC_RIVERS), encoding="utf-8"
        )
        (cls.tmp / "data/processed/infrastructure/osm_healthcare.geojson").write_text(
            json.dumps(SYNTHETIC_FACILITIES), encoding="utf-8"
        )
        (cls.tmp / "data/processed/infrastructure/osm_education.geojson").write_text(
            json.dumps(EMPTY_FACILITIES), encoding="utf-8"
        )
        (cls.tmp / "data/processed/infrastructure/osm_emergency_shelters.geojson").write_text(
            json.dumps(EMPTY_FACILITIES), encoding="utf-8"
        )

        # Synthetic 16x16 DEM tiles -> (32, 32) mosaic:
        # Southern tiles (N16 = coastal delta) set to 2.0m flat flood-prone terrain;
        # Northern tiles (N17 = upland plateau) set to 140.0m with synthetic local relief.
        dem_low = np.full((16, 16), 2.0, dtype=np.float32)
        dem_high = np.full((16, 16), 140.0, dtype=np.float32)
        dem_high[:, ::2] = 152.0
        for fname, arr in (
            ("Copernicus_DSM_COG_10_N17_00_E081_00_DEM.tif", dem_high),
            ("Copernicus_DSM_COG_10_N17_00_E082_00_DEM.tif", dem_high),
            ("Copernicus_DSM_COG_10_N16_00_E081_00_DEM.tif", dem_low),
            ("Copernicus_DSM_COG_10_N16_00_E082_00_DEM.tif", dem_low),
        ):
            tifffile.imwrite(str(cls.tmp / "data/raw/dem" / fname), arr)

        # Synthetic 16x16 ESA WorldCover (cropland=40 in south, forest=10 in north)
        wc_arr = np.full((16, 16), 40, dtype=np.uint8)
        wc_arr[:8, :] = 10
        tifffile.imwrite(
            str(cls.tmp / "data/processed/landcover/esa_worldcover_lower_godavari_50m.tif"), wc_arr
        )

        # Synthetic 16x16 WorldPop population raster (positive cell values + negative NoData cell)
        wp_arr = np.full((16, 16), 500.0, dtype=np.float32)
        wp_arr[0, 0] = -9999.0  # Verify negative NoData values are filtered cleanly to 0.0
        tifffile.imwrite(
            str(cls.tmp / "data/processed/population/worldpop_lower_godavari_2020.tif"), wp_arr
        )

        frs_mod.BASE_DIR = cls.tmp
        frs_mod.MANDATORY_BASE_FILES = [cls.tmp / p.relative_to(cls._orig_base) for p in cls._orig_files]
        frs_mod.FloodRiskAssessmentService._instance = None
        cls.service = FloodRiskAssessmentService()

    @classmethod
    def tearDownClass(cls):
        frs_mod.BASE_DIR = cls._orig_base
        frs_mod.MANDATORY_BASE_FILES = cls._orig_files
        frs_mod.FloodRiskAssessmentService._instance = cls._orig_inst
        cls.tmp_obj.cleanup()

    def test_01_lazy_constructor_defers_raster_io(self):
        frs_mod.FloodRiskAssessmentService._instance = None
        fresh = FloodRiskAssessmentService()
        self.assertFalse(fresh._load_attempted)
        self.assertFalse(fresh.data_ready)
        self.assertEqual(fresh.get_missing_base_files(), [])
        frs_mod.FloodRiskAssessmentService._instance = self.service

    def test_02_synthetic_raster_ahp_and_basin_summary(self):
        basin = self.service.get_basin_assessment()
        self.assertTrue(self.service.data_ready)
        self.assertEqual(basin.total_mandals, 2)
        self.assertAlmostEqual(sum(basin.factor_weights.values()), 1.0, places=5)
        self.assertEqual(basin.total_mapped_facilities, 1)
        self.assertEqual(sum(basin.facilities_by_risk.values()), basin.total_mapped_facilities)
        self.assertGreater(basin.total_population, 0)

        low_mandal = self.service.assess_mandal_risk("Kottapeta")
        high_mandal = self.service.assess_mandal_risk("Kovvur")
        self.assertGreater(low_mandal.susceptibility_score, high_mandal.susceptibility_score)
        self.assertEqual(low_mandal.total_facilities_count, 1)

    def test_03_synthetic_dem_point_evaluation_contrast(self):
        coastal_pt = self.service.evaluate_point(16.72, 81.88)
        upland_pt = self.service.evaluate_point(17.02, 81.70)

        self.assertTrue(coastal_pt.is_inside_study_area)
        self.assertEqual(coastal_pt.mandal, "Kottapeta")
        self.assertAlmostEqual(coastal_pt.elevation_m, 2.0, places=1)
        self.assertIsNotNone(coastal_pt.susceptibility_score)

        self.assertTrue(upland_pt.is_inside_study_area)
        self.assertEqual(upland_pt.mandal, "Kovvur")
        self.assertGreater(upland_pt.elevation_m, 100.0)
        self.assertGreater(coastal_pt.susceptibility_score, upland_pt.susceptibility_score)

    def test_04_missing_dem_gap_and_invalid_inputs_handled_safely(self):
        # Inside Kovvur polygon (80.85..81.77), but west of 81.0E DEM extent -> must report NoData gap
        gap_pt = self.service.evaluate_point(17.00, 80.90)
        self.assertTrue(gap_pt.is_inside_study_area)
        self.assertIsNone(gap_pt.elevation_m)
        self.assertIsNone(gap_pt.susceptibility_score)
        self.assertEqual(gap_pt.risk_level, "Unavailable (DEM Coverage Gap)")
        self.assertIn("DEM Gap", gap_pt.explanation)

        # Outside study area
        out_pt = self.service.evaluate_point(16.20, 81.50)
        self.assertFalse(out_pt.is_inside_study_area)
        self.assertIsNone(out_pt.susceptibility_score)
        self.assertEqual(out_pt.confidence_level, "NODATA")

        # Unknown mandal must raise ValueError cleanly
        with self.assertRaises(ValueError):
            self.service.assess_mandal_risk("InvalidNonExistentMandal")

    def test_05_partial_missing_raster_raises_base_data_missing(self):
        import shutil
        with tempfile.TemporaryDirectory() as broken_tmp:
            broken_path = Path(broken_tmp)
            shutil.copytree(self.tmp / "data", broken_path / "data")
            missing_dem_rel = "data/raw/dem/Copernicus_DSM_COG_10_N16_00_E082_00_DEM.tif"
            (broken_path / missing_dem_rel).unlink()

            orig_base = frs_mod.BASE_DIR
            orig_files = list(frs_mod.MANDATORY_BASE_FILES)
            orig_inst = frs_mod.FloodRiskAssessmentService._instance
            try:
                frs_mod.BASE_DIR = broken_path
                frs_mod.MANDATORY_BASE_FILES = [broken_path / p.relative_to(orig_base) for p in orig_files]
                frs_mod.FloodRiskAssessmentService._instance = None
                svc = FloodRiskAssessmentService()
                with self.assertRaises(BaseAppDataMissingError) as ctx:
                    svc.get_basin_assessment()
                self.assertEqual(ctx.exception.missing_files, [missing_dem_rel])
            finally:
                frs_mod.BASE_DIR = orig_base
                frs_mod.MANDATORY_BASE_FILES = orig_files
                frs_mod.FloodRiskAssessmentService._instance = orig_inst


if __name__ == "__main__":
    unittest.main()
