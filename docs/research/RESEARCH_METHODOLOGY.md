# PRAVAH360 | Research Methodology & Phase 12 Validation Protocol

This companion technical note documents the verified computational pipeline implemented across [`scripts/research/`](../../scripts/research/) and served by [`backend/app/services/research_intelligence_service.py`](../../backend/app/services/research_intelligence_service.py). For full narrative analysis and citations (`19/19` CrossRef DOIs), see [`RESEARCH_MANUSCRIPT.md`](RESEARCH_MANUSCRIPT.md) and [`PHASE_12_SCIENTIFIC_AUDIT.md`](PHASE_12_SCIENTIFIC_AUDIT.md).

---

## 1. Multi-Source Harmonized Data Cube (`1147 × 1187`, `EPSG:4326`, `~165 m`)

All predictors are aligned cleanly onto a common $0.0015^\circ$ grid spanning `16.2995°–18.02° N`, `80.84°–82.6205° E` covering **21 GADM v4.1 Lower Godavari mandals** (`698,256` valid inside-basin pixels):
- **Topography & Geomorphology (`terrain_hydro.tif`):** Copernicus DEM GLO-30 ($30\text{ m}$ native: `elevation`, `slope`, Laplacian `curvature`) and MERIT Hydro v1.0.1 ($90\text{ m}$ native: `hand`, `upa_log`, `twi`, `spi`). Closed the earlier `1.88%` western DEM sliver in Chintalapudi/Eluru (`0.0%` NaN on `elevation`, `slope`, `HAND`).
- **Hydrography (`hydro_distance.tif`):** Euclidean distance to HydroSHEDS HydroRIVERS channels (`dist_river_m`), $5\text{ km}$ `drainage_density`, and distance to OSM road segments (`dist_road_m`).
- **Land Cover, Soil & Permanent Water (`landcover_soil_water.tif`):** ESA WorldCover 2021 v200 (`crop_frac`, `built_frac`, `tree_frac`, `water_frac`), ISRIC SoilGrids v2.0 (`clay_pct`, `sand_pct`, `bulk_density`; native `9.18%` urban/river mask imputed strictly via training-fold `SimpleImputer(strategy="median")` inside ML pipelines), and JRC Global Surface Water v1.4 (`jrc_occurrence`).
- **Precipitation & Optical Indices (`rainfall_chirps.tif`, `sentinel2_optical.tif`):** UCSB CHIRPS ($0.05^\circ \approx 5.5\text{ km}$ native) 2015–2024 JJAS monsoon climatology (`rain_monsoon_mean_mm`) and Sentinel-2 SR Harmonized dry-season composites (`ndvi_dry`, `mndwi_dry`, Feb–May 2022) plus monsoon optical water check (`mndwi_post2022`, Jul–Aug 2022).
- **Exposure Vectors:** WorldPop 2020 UN-adjusted (`population_aligned.tif`, `9,316,770` mass-conserved grid sum across 21 mandals), `1,542` OSM critical facilities, and `8,749` OSM road segments (`7,752.53 km`, `3,691` bridges in `osm_roads_and_bridges.geojson`).

---

## 2. Non-Synthetic Multi-Event Sentinel-1 SAR Inventory & Leakage Controls

Legacy Ascending Track 129 (`16 Jul 2022`) had zero May–June 2022 pre-flood same-track baselines and only `31.41%` Track 92 spatial overlap in early checks. All five research flood footprints (`2020_aug`, `2022_jul`, `2023_jul`, `2024_jul`, `2024_sep`) therefore use exclusively **same-track Descending Tracks 19 and 92** after $30\text{ m}$ speckle filtering (`0.0%` NaN across all 21 mandals):
$$\text{Flood} = (\text{slope} < 5^\circ) \land (\neg\text{perm\_water}) \land (\text{VH}_{\text{post}} \le -19.0\text{ dB}) \land (\text{VV}_{\text{post}} \le -13.0\text{ dB}) \land (\Delta\text{VH} \le -2.0\text{ dB} \lor \Delta\text{VV} \le -2.0\text{ dB})$$

Critical Phase 12 anti-leakage controls enforced in `run_flood_experiments.py`:
1. **Symmetric JRC Water Exclusion:** Both positive (`ever_flooded`) and negative (`never_flooded`) sampling pools require **`jrc_occurrence < 15.0%`**.
2. **495 m Dry Sampling Buffer:** `binary_dilation(ever_flooded, iterations=3)` (~`495 m`) excludes transition border pixels around flooded areas before stratified sampling (`4,000` flood + `4,000` dry = `8,000` points).
3. **Zero SAR Bands in Predictors:** No SAR backscatter bands enter any predictor matrix; VIF across all `16` physical features stays below `6.0` ($\max \text{VIF} = 5.796$).
4. **Cross-Sensor S2 Validation Root Cause:** Against clear-sky Jul–Aug 2022 Sentinel-2 optical water (`62.26%` valid flat basin view after `37.74%` monsoon cloud masking), S1 SAR achieved `Precision = 82.81%`, `Recall = 38.88%` (**`61.12%` SAR omission relative to optical water**), `F1 = 0.5291`, `IoU = 0.3597` (`59.02%` SAR recall on deeper open optical water `MNDWI > 0.25`). Audit decomposition (`audit_phase12_diagnostics.py`) confirms `89.65%` of SAR-omitted optical water pixels lie over flooded monsoon rice paddies (median $\Delta\text{VH} = -1.93\text{ dB}$ vs `-2.0 dB` threshold).

---

## 3. Comparative Modeling, Multi-Regime Validation & Statistical Testing

- **MCDM Baselines (`mcdm_methods.py`):** Legacy approved 5-factor `AHP_5Factor` (`0.25/0.25/0.20/0.15/0.15`, $\text{CR}=0.000134$), 8-factor Saaty `AHP` ($\text{CR}=0.003106$), `[1, 10]` ratio `SAW`, Euclidean `TOPSIS`, and compromise `VIKOR`, plus $\pm 20\%$ OAT sensitivity analysis. Note: unsupervised MCDM percentile clipping (`[0.5, 99.5]%`) uses basin-wide statistics.
- **ML & Hybrid Models:** `Naive_Bayes`, `Logistic_Regression`, `Decision_Tree_NBTree`, `Random_Forest`, `XGBoost`, `LightGBM`, `Hybrid_MCDM_XGB` (16 physical + 4 MCDM features), and `Hybrid_MCDM_Ensemble` (unweighted mean of `Hybrid_MCDM_XGB + LightGBM + Random_Forest`).
- **Validation Regimes (`seed=42`):**
  - *Stratified 5-Fold Random CV* (baseline spatial-leakage comparator) vs. *5-Fold Spatial Block `GroupKFold`* (contiguous K-Means spatial blocks; `2 km` border guard verified AUC `0.9806 ± 0.0120`).
  - *Retrospective Held-Out-Event:* `2020_aug + 2023_jul + 2024_jul -> 2022_jul` (distinct from forward forecasting because `2023/2024` follow `2022_jul`).
  - *Chronological Forward:* `2020_aug + 2022_jul -> unseen future 2023_jul + 2024_jul`.
  - *Cross-Basin Spatio-Temporal:* `East >= 81.77°E (2020+2022) -> unseen West <= 81.73°E (2023+2024)`.
- **Uncertainty & Statistical Testing:** Fold-wise `Mean ± SD`, `1,000`-resample Bootstrap 95% CIs (`seed=123`), 10-bin Expected Calibration Error (`ECE`), Brier score, and exact two-sided McNemar binomial tests (`scipy.stats.binomtest`).
- **Explainability:** Exact `shap.TreeExplainer` computed globally on `2,000` test-representative samples and served live per coordinate or custom scenario via FastAPI.
