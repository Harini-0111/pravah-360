# PRAVAH360 | Academic Research Presentation Outline & Defense Guide

**Title:** *An Explainable Multi-Source Geospatial Framework for Comparative Flood Susceptibility Modelling and Flood Impact Assessment Using Multi-Criteria Decision-Making and Machine Learning*

---

### Slide-by-Slide Structure (14 Slides)

1. **Title & Institutional Identity:** PRAVAH360 title, Lower Godavari Basin (21 GADM mandals), Andhra Pradesh study region, team & guide metadata.
2. **Problem Statement & Research Gaps (Anchored on Khosravi et al. 2019):**
   - Spatial leakage in random 70:30 pixel splits; single-track SAR limitations; heuristic linear MCDM failure when upland rain > lowland rain; lack of probability calibration & statistical testing; disconnected emergency infrastructure.
   - Cite 19 CrossRef-verified studies (`2019–2026`).
3. **Baseline Audit Findings (What Was Fixed):**
   - Empty `0`-feature OSM road vector replaced with **`8,749` road segments (`7,752.53 km`) & `3,691` bridges**.
   - Legacy `1.88%` Chintalapudi/Eluru DEM gap closed using full Copernicus GLO-30 (`1147 × 1187`, `165 m`, `0.0%` NaN).
   - Legacy Ascending Track 129 lacked May–Jun pre-flood scenes -> switched to **same-track Descending Track 19 + Track 92 (2020–2024)**.
   - Asymmetric `JRC 15–50%` label mask corrected to symmetric **`JRC Occurrence < 15%`** in Phase 12 audit.
4. **Study Area & Harmonized Multi-Source Data Cube:** Embed `fig01_study_area_dem.png` + `fig03_conditioning_factors.png`; state native resolution caveats (`CHIRPS 5.5 km`, `SoilGrids 250 m` with `9.18%` urban/river mask, `WorldPop 1 km` mass-conserving alignment).
5. **Methodology & Anti-Leakage Architecture:** Embed `fig02_methodology_flowchart.png`; detail 16 VIF-screened features (`VIF < 6.0`), `495 m` negative buffer, Random CV vs. 5-Fold Spatial Block GroupKFold (`2 km` border-guard checked), Retrospective Held-Out-Event, Chronological Forward (`2020+2022 -> 2023+2024`), and Cross-Basin Spatio-Temporal (`East -> West`) splits.
6. **Multi-Event Sentinel-1 Flood Extraction & Optical Cross-Check:** Embed `fig04_multi_event_sar_inundation.png`; report `2020_aug` (`981.95 km²`), `2022_jul` (`1,246.50 km²`), `2023_jul` (`1,425.17 km²`), `2024_jul` (`1,864.34 km²`), `2024_sep` (`417.39 km²`). Explain `S2` Precision (`82.81%`) vs. `IoU = 0.3597` (`89.65%` missed optical pixels are wet/emergent rice paddies at median `dVH = -1.93 dB`).
7. **MCDM vs. ML vs. Hybrid Model Comparison:** Present verified `table1_model_comparison_spatial_cv.csv` (`Hybrid_MCDM_Ensemble` `0.9865`, `Random_Forest` `0.9864`, `XGBoost` `0.9856`, `LightGBM` `0.9854`, `AHP_5Factor` `0.9583`, `SAW` `0.9469`, `AHP` `0.8857`, `TOPSIS` `0.8627`, `VIKOR` `0.7713`) with 95% Bootstrap CIs and Fold Mean ± SD.
8. **Spatial Leakage & McNemar Statistical Significance:** Embed `fig09_spatial_leakage_and_cm.png` + `fig06_roc_pr_calibration.png`; report McNemar $p < 10^{-6}$ vs `AHP`/`SAW`, vs. non-significant difference among top trees (`XGBoost` vs `RF` $p = 0.0520$), highlighting `Hybrid_MCDM_Ensemble` **Calibration Advantage (`ECE = 0.0085`)**.
9. **Ablation & Multi-Regime Temporal Generalization:** Show `table2` (`0.9600 -> 0.9836 -> 0.9856`, MCDM concatenation `0.9848` proves feature fusion does not beat physical GBDTs) and `table3` (**Chronological** `0.9869`, **East->West Spatio-Temporal** `0.9797`, **Retrospective Held-Out** `0.9663`) plus pure hydro-terrain floor (`0.9586`).
10. **Explainable AI (SHAP) & Why Upland Rainfall Confuses Linear MCDM:** Embed `fig07_shap_beeswarm.png`, `fig08_shap_global_bar.png`, and `fig05_susceptibility_comparison_maps.png`. Contrast `Addatigala` (`AHP = 0.6124` false upland bias vs `XGB/Hybrid = 0.0170`).
11. **Infrastructure Exposure & Decision Support (`table5`):** Embed `fig10_mandal_exposure_roads_pop.png`; highlight top exposed mandals (`Ramachandrapuram`, `Kakinada`, `Tanuku`, `Bhimavaram`, `Narsapur`) and critical OSM bridges (`Eluru 297`, `Bhimavaram 267`, `Kakinada 161`).
12. **Live Platform Integration (FastAPI + Leaflet SPA):** Show API architecture (`/api/v1/research/*`, click-to-explain SHAP, What-If simulator, bilingual support) & `115/115` passing tests under controlled unproxied execution.
13. **Limitations & Scientific Transparency:** Clearly distinguish observed SAR extent, modelled terrain susceptibility, WorldPop estimated exposure, and simulated operations/gauges from ground damage or live CWC telemetry.
14. **Conclusion & Future Work:** GloFAS streamflow ensemble integration, hydrodynamic 2D inundation depth modelling, and post-event GNSS field validation.

---

### Expected Examiner Questions & Verified Answers
- **Q: Did Hybrid MCDM+ML beat XGBoost?** *Honest answer: Feature concatenation (`Hybrid_MCDM_XGB`, AUC `0.9848`) did not outperform standalone `XGBoost` (`0.9856`) or `Random Forest` (`0.9864`). Instead, probability consensus (`Hybrid_MCDM_Ensemble`, AUC `0.9865`) reduced Expected Calibration Error by ~63% (`0.0230 -> 0.0085`).*
- **Q: Why is Sentinel-1 vs Sentinel-2 July 2022 IoU only `0.3597`?** *Because S1 achieved `82.81%` precision (low false alarms) on open water, while `89.65%` of optical water missed by S1 lay over flooded monsoon paddy cropland where median `dVH = -1.93 dB` narrowly missed our conservative `-2.0 dB` change threshold due to wet pre-monsoon paddies and double-bounce scattering.*
- **Q: Could `slope < 5°` or dry `MNDWI` artificially boost AUC?** *Yes — our Phase 12 sensitivity analysis explicitly measured that restricting both classes to `slope < 5°` and stripping optical/crop features reduces `XGBoost` pooled AUC from `0.9856` to `0.9586` (`fold = 0.9463 ± 0.0179`), confirming strong residual hydro-geomorphic predictability alongside transparent proxy disclosure.*
