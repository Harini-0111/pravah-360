# PRAVAH 360 | CI & Dataset-Tier Test Documentation

PRAVAH 360 separates tests into clear execution tiers so GitHub Actions CI (`ubuntu-latest`, Python `3.12`) verifies all application logic, schemas, lazy loading, missing-data HTTP `503` diagnostics, and live startup **without** requiring non-committed external EO archives, while full-data suites enforce strict validation whenever local archives are present or `PRAVAH360_REQUIRE_FULL_DATA=1` is set.

## Test Tiers

| Tier | Modules | Dataset Requirements | CI Behavior |
|---|---|---|---|
| **Tier 1: Offline Unit, Startup & Fixture Tests** | `test_ahp_consistency_and_weights.py`, `test_alert_freshness_lifecycle.py`, `test_live_monitoring_schemas_repair.py`, `test_pravah_auth.py`, `test_missing_data_startup.py`, `test_ci_geospatial_fixtures.py`, `test_research_enhancement.py` (`test_01`, `test_02`, `test_04`, `test_06`) | Git-tracked code, manifests & test-only synthetic fixtures (`TemporaryDirectory`) | **Always Executed** |
| **Tier 2: Live ASGI Emergency & Replay Endpoints** | `test_emergency_intelligence_enhancements.py` | Live `uvicorn backend.app.main:app --port 8000` (runs with or without external GIS archives) | **Always Executed in CI** |
| **Tier 3A: Full Base App Data Tests** | `test_flood_risk_assessment.py`, `test_geographic_identification.py`, `test_weather_and_location_service.py` | `PRAVAH360_Base_App_Data_v1.0.zip` (`data/processed/{boundaries,rivers}/`, `data/raw/dem/*.tif`) | Skipped in clean CI unless archive is present; **strict fail if `PRAVAH360_REQUIRE_FULL_DATA=1`** |
| **Tier 3B: Full Research Data Binary Tests** | `test_research_enhancement.py` (`test_03`, `test_05`) | `PRAVAH360_Research_Data_v1.0.zip` (13 GeoTIFFs, `.joblib` models, `.npz`) | Skipped in clean CI unless archive is present; **strict fail if `PRAVAH360_REQUIRE_FULL_DATA=1`** |
| **Tier 3C: Raw EO Source Validation** | `test_flood_data_validation.py` | Raw EO source files (~`250+ MiB`: GPM IMERG `.nc4`, WorldCover `10m`, WorldPop India `1km`, CHIRPS `.nc`, DEM `N16E081` derivatives) | Skipped in clean CI unless raw EO files exist; **strict fail if `PRAVAH360_REQUIRE_FULL_DATA=1`** |

## Strict Verification Command (With Local Archives Installed)
```powershell
$env:PRAVAH360_REQUIRE_FULL_DATA = "1"
$env:NO_PROXY = "127.0.0.1,localhost"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pytest tests/test_research_enhancement.py -v
```
