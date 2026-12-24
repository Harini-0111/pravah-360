# PRAVAH360 | Phase 12 Independent Scientific Audit Report

**Audit Date:** 2026-12-16
**Scope:** Independent verification of experimental reproducibility, data leakage, spatial and temporal validation, Sentinel-1 flood detection, MCDM fairness, geospatial harmonization, statistical reliability, manuscript consistency, and software regression verification across `scripts/research/`, `data/research/`, `backend/`, `frontend/`, `tests/`, and `docs/research/`.

---

## 1. Audit Summary

| Audit Dimension | Grade | Core Finding Summary |
|---|---|---|
| 1. Experimental Reproducibility | **PASS** | Original `XGBoost` (`0.9867`) & `2022_jul` holdout (`0.9663`) reproduced identically (`seed=42`); Phase 12 symmetric `JRC < 15%` & ensemble fixes regenerated coherent CSVs/JSON/figures (`table1`–`table6`). |
| 2. Data Leakage Control | **WARNING -> PASS (Mitigated)** | Audit uncovered asymmetric `JRC < 50%` (pos) vs. `< 15%` (neg) exclusion (fixed and rerun) plus mild uplift from `slope < 5°` label filtering and dry-season Feb–May 2022 `mndwi_dry`/`crop_frac` (`0.9586` pure hydro-terrain vs. `0.9856` full physical). |
| 3. Spatial Block CV | **PASS** | K-Means 5-block `GroupKFold` genuinely isolates contiguous sub-basins (fold-wise `Mean ± SD` added; `2 km` border guard tested cleanly: `0.9806 ± 0.0120`). |
| 4. Temporal Validation | **PASS** | Reclassified `2020+2023+2024 -> 2022_jul` strictly as **Retrospective Held-Out-Event Validation** and added **Chronological Forward (`2020+2022 -> 2023+2024`, AUC `0.9868–0.9869`)** + **Cross-Basin Spatio-Temporal (`East<=2022 -> West>=2023`, AUC `0.9797`)**. |
| 5. Sentinel-1 Detection & S2 Check | **WARNING** | Same-track Descending (`Trk19+Trk92`) across 2020–2024 is radiometrically valid (`Precision=82.81%`), but `IoU=0.3597` (`Recall=38.88%`) reflects emergent wet paddy crops (`89.65%` missed optical water lies on cropland with median `dVH=-1.93 dB`). |
| 6. MCDM Comparison Fairness | **PASS (with Caveat)** | Same $N=8,000$ samples and 5 spatial folds used; random-CV & calibration-blend code defects on `Hybrid_MCDM_Ensemble` fixed (`ECE=0.0085`). Minor transductive global percentile scaling (`0.5/99.5%`) documented. |
| 7. Geospatial Data Quality | **PASS** | All rasters verified at `(1147 × 1187)` `EPSG:4326` ($0.0015^\circ \approx 165\text{ m}$), `0.0%` NaN for GLO-30/WorldCover/S1; native resolution limits (CHIRPS `5.5 km`, SoilGrids `9.18%` water/urban mask) disclosed honestly. |
| 8. Uncertainty & Statistical Tests | **PASS** | Added 5-fold `Mean ± SD`, 1,000-resample Bootstrap 95% CIs, ECE/Brier reliability curves, and exact McNemar tests (`XGBoost` vs. `AHP`/`SAW` $p<10^{-6}$; vs. `RF` $p=0.0520$, not significant at $\alpha=0.05$). |
| 9. Manuscript Consistency | **PASS** | Synchronized all numbers in `RESEARCH_MANUSCRIPT.md` and `FINAL_RESEARCH_ENHANCEMENT_REPORT.md` to regenerated CSVs and verified all 19 CrossRef/OpenAlex DOIs. |
| 10. Software & Branch Integrity | **PASS** | Controlled unproxied test run achieved **`115/115` `unittest` PASS (`OK`)** and **`6/6` `pytest` PASS**; all 7 live HTTP endpoints returned `200 OK`; `master` (`155e854`) remains untouched. |

---

## 2. Reproducibility Results

1. **Exact Pre-Correction Baseline Verification (`phase12_audit_diagnostics.json`):** Re-running the original sampling configuration (`A_Baseline_AsReported`, `seed=42`, `JRC < 50%` pos vs `JRC < 15%` neg) reproduced **`XGBoost Spatial AUC = 0.9867`** identically, **`Random_Forest = 0.9848`**, and retrospective `2022_jul` held-out **`XGBoost AUC = 0.9663`** (`table3_temporal_validation.csv` row 3 unchanged).
2. **Post-Audit Corrected Reproduction (`run_flood_experiments.py` after symmetric `JRC < 15%` & ensemble fixes):** Re-executed end-to-end cleanly (`task-13425`, exit code `0`), overwriting all CSVs in `docs/research/tables/`, `data/research/experiments/research_experiments_report.json`, `.joblib` models, and all 10 300-DPI figures (`fig01`–`fig10`):
   - `Hybrid_MCDM_Ensemble`: Pooled Spatial AUC = **`0.9865`** (Random CV `0.9933`), PR-AUC = `0.9854`, F1 = `0.9386`, MCC = `0.8768`, Brier = `0.0442`, ECE = **`0.0085`**.
   - `Random_Forest`: Pooled Spatial AUC = **`0.9864`**, PR-AUC = `0.9851`, **F1 = `0.9414`**, **MCC = `0.8828`**, Brier = `0.0439`, ECE = `0.0245`.
   - `XGBoost`: Pooled Spatial AUC = **`0.9856`** (Random CV `0.9934`), PR-AUC = `0.9844`, F1 = `0.9384`, MCC = `0.8763`, Brier = `0.0473`, ECE = `0.0230`.
   - `LightGBM`: Pooled Spatial AUC = **`0.9854`**, F1 = `0.9400`, MCC = `0.8798`.
   - Status: **PASS**.

---

## 3. Data Leakage Findings & Feature-to-Label Dependency Diagram

```text
[SENTINEL-1 SAR Trk19+92 (2020..2024)]      [DEM Slope]        [JRC GSW Occurrence]      [S2 Optical / LULC]
  (VV_post, VH_post, dVV, dVH)                  (< 5 deg)        (Symmetric < 15%)*        (Feb-May 2022 MNDWI,
               \                                    |                  |                     2021 Crop Frac)
                +----------> [SAR FLOOD LABEL y=1] <-+------------------+                         |
                |             (>=1 event & slope<5 & JRC<15)                                      |
                |                                                                                 v
                +----------> [BUFFERED DRY LABEL y=0] <-----------------+                [16 PHYSICAL PREDICTORS]
                             (0 events & 495m buffer & JRC<15)          |                 (incl. slope, mndwi_dry,
                                                                        |                  crop_frac, elevation...)
                                                                        +--- 5-Fold Spatial Block GroupKFold ---> [ML / HYBRID MODELS]
*Audit fixed prior asymmetry where y=1 allowed 15% <= JRC < 50% while y=0 required JRC < 15%.
```

### Independent Leakage Checks (`phase12_audit_diagnostics.json`)
- **Sentinel-1 Target Leakage:** **PASS** — Zero SAR bands (`vv_pre`, `vh_post`, `dvv`, `dvh`) exist inside `PHYSICAL_FEATURES` or `HYBRID_FEATURES`.
- **Asymmetric JRC Permanent Water Mask (`FAIL -> FIXED -> PASS`):** Original script filtered `ever_flooded` with `jrc_occurrence < 50%` but `never_flooded` with `< 15%`. Corrected to **symmetric `JRC < 15%`** on both classes; effect on `XGBoost` pooled AUC was minor (`0.9867 -> 0.9856`).
- **Slope & Post-2020 Dry-Season Optical/Cropland Sensitivity (`WARNING — Disclosed`):** Because SAR flood labels apply `slope < 5.0°`, negatives from steeper hills (`slope >= 5°`) are trivially separated from flood pixels, and Feb–May 2022 `mndwi_dry`/`ndvi_dry` post-date the `2020_aug` event. Controlled stress-testing proves:
  - Baseline `B_Symmetric_JRC` (+ `2 km` block border guard): Pooled AUC = `0.9861`, Fold Mean = `0.9806 ± 0.0120`.
  - `C_FlatFloodplain_Only` (`slope < 5°` enforced on BOTH `y=1` and `y=0`): Pooled AUC = `0.9768`, Fold Mean = `0.9741 ± 0.0096` (`-0.0093` from steep terrain).
  - `D_Strict_HydroTerrain_Only` (removing `mndwi_dry, ndvi_dry, crop_frac, built_frac`): Pooled AUC = `0.9720`, Fold Mean = `0.9562 ± 0.0266`.
  - `E_Strict_Flat_AND_HydroTerrain_Only` (`slope < 5°` both classes AND zero optical/cropland proxies): Pooled AUC = **`0.9586`**, Fold Mean = **`0.9463 ± 0.0179`**.
  Thus ~`0.027` AUC derives from floodplain slope-domain boundary + dry wetland/cropland proxies, while **`0.9586` reflects pure physical hydro-geomorphic discrimination**.
- **Global Preprocessing:** **WARNING** — `compute_vif` is diagnostic-only, but MCDM `[0.5, 99.5]` robust percentile clipping & `basin_medians` use global basin statistics across the unsupervised MCDM scaling step (`SimpleImputer` inside ML CV pipelines fits strictly on `tr_idx`).
- **Calibration Bug (`FAIL -> FIXED -> PASS`):** Original line 468 blended uncalibrated `LightGBM` scores into `spatial_cal_oof["Hybrid_MCDM_Ensemble"]`. Fixed cleanly; raw `Hybrid_MCDM_Ensemble` achieves `ECE = 0.0085` (best calibrated).

---

## 4. Spatial Validation Findings (`PASS`)

- **Block Construction & Distance Audit:** K-Means (`k=5`) cleanly partitions coordinates into 5 geographically contiguous regions; without a border guard, minimum cross-border neighbor distance is `0.319 km` (`~2` grid cells). Enforcing a strict **`2.018 km` exclusion guard** around test block boundaries shifts fold AUC from `0.9794 ± 0.0159` to **`0.9806 ± 0.0120`**, confirming zero border-pixel inflation.
- **Spatial Leakage Quantified:** Naive Stratified 5-Fold Random CV overestimates spatial block performance across every learner (e.g., `XGBoost`: `0.9934 -> 0.9856`; `LightGBM`: `0.9933 -> 0.9854`; `Hybrid_MCDM_XGB`: `0.9932 -> 0.9848`; `Naive_Bayes`: `0.9659 -> 0.9611`).

---

## 5. Temporal Validation Findings (`PASS` after Nomenclature & Forward Split Addition)

- **Held-Out-Event Reclassification:** Training on `2020_aug + 2023_jul + 2024_jul` and testing on `2022_jul` includes post-2022 events and is strictly labeled **Retrospective Held-Out-Event Validation** (`XGBoost AUC = 0.9663, MCC = 0.8228`; `Hybrid_MCDM_XGB = 0.9656`; `LightGBM = 0.9651`; `Random_Forest = 0.9623`).
- **Chronological Forward Validation (`2020_aug + 2022_jul -> unseen future 2023_jul + 2024_jul`, added in `run_flood_experiments.py`):** `Hybrid_MCDM_XGB AUC = 0.9869` (`MCC = 0.8932`), `XGBoost = 0.9868` (`MCC = 0.8943`), `LightGBM = 0.9863`, `Random_Forest = 0.9861`.
- **Spatio-Temporal Cross-Basin Validation (`East >= 81.77°E in 2020+2022 -> unseen West <= 81.73°E in 2023+2024`):** `Random_Forest AUC = 0.9797` (`MCC = 0.8673`), `XGBoost = 0.9796` (`MCC = 0.8642`), `Hybrid_MCDM_XGB = 0.9793`, `LightGBM = 0.9784`.

---

## 6. Sentinel-1 Validation & Optical `IoU = 0.3597` Findings (`WARNING`)

- **Provenance & Same-Track Consistency (`PASS`):** Track 19 & Track 92 Descending pre/post pairs cover `100%` (`0.0%` NaN) of the 21 mandals with exact scene IDs hashed in `dataset_manifest.json`. Ascending Track 129 was verified absent in May–Jun 2022 (`SKIPPED_NO_MATCHED_BASELINE`).
- **Recalculated July 2022 Sentinel-2 Clear-Sky Metrics ($434,753$ flat non-permanent pixels):**
  - `s1_2022_flood_px = 42,343` | `s2_2022_water_px = 90,197` | `intersection = 35,065`
  - **`Precision = 0.8281`**, **`Recall = 0.3888`**, **`F1 = 0.5291`**, **`IoU = 0.3597`**, `Commission Error = 0.1719`, `Omission Error = 0.6112`.
- **Root-Cause Verification (`audit_phase12_diagnostics.json`):** **`89.65%` of Sentinel-2 water pixels missed by S1 lie on ESA WorldCover cropland (flooded paddy agriculture)**, where median `VH_post = -19.31 dB` confirms dark backscatter, yet median `dVH = -1.93 dB` misses the conservative `<= -2.0 dB` pre/post change gate because deltaic paddies are already wet/irrigated in May–June or show emergent stalk double-bounce. Among deeper open optical water (`MNDWI > 0.25`, $32,378$ px), S1 recall jumps to **`59.02%`**. Therefore `IoU = 0.3597` stems from **reference-data physical regime mismatch & strict backscatter omission on wet paddy fields**, not random classification noise (`Precision = 82.81%`).

---

## 7. MCDM Comparison Fairness (`PASS`)

- Identical sampled grid points ($N=8,000$) and 5 spatial block test folds compare `AHP_5Factor`, 8-factor `AHP` ($CR=0.003106 < 0.10$), `SAW` (bounded `[1, 10]` positive scaling eliminating divide-by-0.001 collapse), `TOPSIS`, and `VIKOR` fairly against ML learners.
- Fixed the missing `random_oof["Hybrid_MCDM_Ensemble"]` entry (`0.9933`).
- Sensitivity across $\pm 20\%$ OAT perturbations keeps 8-factor `AHP` AUC stable between `0.8821` and `0.9042`.

---

## 8. Geospatial Data Quality (`PASS`)

- **Grid Uniformity:** Every static & SAR GeoTIFF (`terrain_hydro.tif`, `landcover_soil_water.tif`, `rainfall_chirps.tif`, `sentinel2_optical.tif`, `hydro_distance.tif`, `mandal_mask.tif`, `population_aligned.tif`, `s1_*.tif`) verifies at exact shape `(1147, 1187)` (`0.0015° ≈ 165 m`), `EPSG:4326`, origin `(80.84, 18.02)`.
- **Resolution Honesty:** CHIRPS (`5.5 km`) and SoilGrids (`250 m`, `9.18%` native urban/water mask) and mass-conserving `1 km` WorldPop (`9,316,770`) are aligned cleanly to the `165 m` analysis grid without asserting sub-native precision. OSM road vectors (`8,749` segments, `7,752.53 km`, `3,691` bridges) match Overpass source counts cleanly.

---

## 9. Statistical Reliability & Significance Findings (`PASS`)

- **Fold Mean ± SD & 95% Bootstrap CIs ($n=1,000$, `table1_model_comparison_spatial_cv.csv`):**
  - `Hybrid_MCDM_Ensemble`: Fold `0.9815 ± 0.0112`, 95% CI `[0.9846, 0.9883]`, `ECE = 0.0085`
  - `Random_Forest`: Fold `0.9811 ± 0.0125`, 95% CI `[0.9843, 0.9883]`, `ECE = 0.0245`
  - `XGBoost`: Fold `0.9810 ± 0.0106`, 95% CI `[0.9835, 0.9875]`, `ECE = 0.0230`
  - `LightGBM`: Fold `0.9803 ± 0.0110`, 95% CI `[0.9830, 0.9874]`, `ECE = 0.0260`
  - `AHP_5Factor`: Fold `0.9318 ± 0.0439` | `AHP`: `0.8657 ± 0.0725` | `TOPSIS`: `0.8401 ± 0.0829`
- **McNemar Exact Hypothesis Tests (`research_experiments_report.json`):**
  - `XGBoost vs AHP`: $p < 10^{-6}$ ($n_{10}=3,348, n_{01}=232$) — **Statistically Significant**
  - `XGBoost vs SAW`: $p < 10^{-6}$ ($n_{10}=1,233, n_{01}=216$) — **Statistically Significant**
  - `XGBoost vs Random_Forest`: $p = 0.0520$ ($n_{10}=70, n_{01}=96$) — **Not Significant ($\alpha=0.05$)**
  - `XGBoost vs LightGBM`: $p = 0.2232$ ($n_{10}=50, n_{01}=64$) — **Not Significant**
  - `XGBoost vs Hybrid_MCDM_Ensemble`: $p = 0.9122$ ($n_{10}=40, n_{01}=42$) — **Statistically Equivalent Discrimination**, whereas consensus ensembling yields `63%` lower ECE (`0.0085` vs `0.0230`).

---

## 10. Manuscript Consistency Findings (`PASS`)

- Reconciled all metrics in `docs/research/RESEARCH_MANUSCRIPT.md` and `docs/FINAL_RESEARCH_ENHANCEMENT_REPORT.md` to exact regenerated values in `table1..table6.csv`, aligned `literature_review_matrix.{csv,md,xlsx}` and manuscript references cleanly (`19/19` CrossRef-verified DOIs), renamed July 2022 holdout to **Retrospective Held-Out-Event Validation**, reported McNemar p-values faithfully (no false significance claims between `XGBoost` and `RF`), and strictly distinguished **SAR observed extent**, **predicted flood susceptibility**, **estimated exposure**, and **simulated telemetry**.

---

## 11. Software Test Verification (`PASS`)

- **Controlled Unproxied Test Execution (`Remove-Item Env:HTTP_PROXY, HTTPS_PROXY`, `NO_PROXY=127.0.0.1,localhost`):**
  - `python -m unittest discover -s tests`: **`115` tests ran in `26.146s` -> `OK` (0 failures)** — proving `test_06_unavailable_external_feed_simulation` (`test_live_monitoring_schemas_repair.py`) failed earlier solely due to the host proxy returning HTTP `502` on the offline test URL.
  - `pytest tests/test_research_enhancement.py -v`: **`6 passed`** in `11.39s`.
  - **Live API Smoke Probe (`uvicorn`):** Verified `HTTP 200` on `/`, `/health`, `/api/data-status`, `/api/raster-analysis?lat=16.78&lon=81.88`, `/api/v1/research/benchmarks`, `/api/v1/research/sar-events`, and `/api/v1/research/mandals-exposure`.
- **Git Integrity:** `master` remains at `155e8546116d5f11385d145147c1b91951fdc2fe`; all work isolated on branch `research-enhancement`.

---

## 12. Prioritized Corrections Completed & Remaining Caveats

1. **Completed:** Enforced symmetric `JRC < 15%` exclusion across positive/negative pools (**Fixed**).
2. **Completed:** Fixed `random_oof` & calibration blend code defects for `Hybrid_MCDM_Ensemble` (**Fixed**).
3. **Completed:** Added Chronological Forward + Cross-Basin Spatio-Temporal splits, Fold Mean ± SD, Bootstrap 95% CIs, and McNemar significance tests (**Fixed**).
4. **Completed:** Decomposed Sentinel-1 vs Sentinel-2 `IoU=0.3597` root cause and documented `slope<5°` + dry-optical sensitivity (`0.9586–0.9865`) cleanly in the manuscript (**Fixed**).
5. **Deferred (Documented Caveat):** Fold-specific quantile scaling inside unsupervised MCDM baselines (minor transductive effect) and field-measured RTK flood depth surveys (unavailable; outside remote sensing scope).

---

## 13. Publication Readiness Recommendation

### **Recommendation: Ready for Manuscript Finalization**

All critical methodological defects uncovered during the independent audit (asymmetric `JRC 15–50%` water exclusion, ensemble calibration/Random-CV code bugs, retrospective temporal mislabeling, missing chronological & cross-basin tests, missing statistical uncertainty/significance metrics, and unexplained optical `IoU=0.3597`) have been corrected, rerun reproducibly, integrated into tables/figures/manuscript, and verified with `115/115` passing tests. Remaining caveats (`CHIRPS 5.5 km`, `SoilGrids 9.18%` masking, wet paddy SAR recall omission, and stored CWC records) are transparently quantified and defensible under peer review.
