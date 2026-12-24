# An Explainable Multi-Source Geospatial Framework for Comparative Flood Susceptibility Modelling and Flood Impact Assessment Using Multi-Criteria Decision-Making and Machine Learning

**Project Framework:** PRAVAH360 — Lower Godavari River Basin Flood Intelligence & Emergency Decision Support System
**Study Region:** Lower Godavari Basin (21 GADM Mandals), Andhra Pradesh, India (16.30°–18.02° N, 80.84°–82.62° E)

---

## Abstract

Flood susceptibility assessment and emergency decision support in monsoonal deltaic basins are frequently undermined by spatial autocorrelation leakage, asymmetric seasonal water masking, uncalibrated probability estimates, and heuristic linear weighting biases. This study presents an end-to-end, explainable multi-source geospatial framework—operationalized within **PRAVAH360**—comparing Multi-Criteria Decision-Making (MCDM), Machine Learning (ML), and Hybrid architectures across 21 mandals of the Lower Godavari Basin, Andhra Pradesh, India. Harmonizing 16 low-multicollinearity physical conditioning factors ($\text{VIF} \in [1.084, 5.796]$) from Copernicus DEM GLO-30, MERIT Hydro ($\text{HAND}$, $\text{TWI}$, $\text{SPI}$, upstream drainage area), ISRIC SoilGrids v2.0, ESA WorldCover 2021, Sentinel-2 optical indices, CHIRPS precipitation, and HydroRIVERS at $0.0015^\circ$ ($\approx 165\text{ m}$), we derive a non-synthetic, symmetrically water-masked (`JRC Occurrence < 15%`) multi-event flood inventory across four same-track Sentinel-1 Descending (Tracks 19 and 92) flood events (`2020_aug`: $981.95\text{ km}^2$; `2022_jul`: $1,246.50\text{ km}^2$; `2023_jul`: $1,425.17\text{ km}^2$; `2024_jul`: $1,864.34\text{ km}^2$; plus `2024_sep`: $417.39\text{ km}^2$). Cross-comparison against clear-sky July 2022 Sentinel-2 optical water yields $\text{Precision}=82.81\%$ with $\text{IoU}=0.3597$ ($\text{Recall}=38.88\%$), traced quantitatively to emergent wet paddy canopies (`89.65%` of missed optical water sits on cropland with median $\Delta\text{VH}=-1.93\text{ dB}$). Evaluating five MCDM models, six ML learners, and two hybrids under 5-fold Spatial Block CV reveals random-split optimism across all ML models and confirms significant superiority of tree ensembles over linear 8-factor MCDM baselines (McNemar $p < 10^{-6}$ vs. `AHP`/`SAW`). Under Spatial Block CV ($N=8,000$), `Hybrid_MCDM_Ensemble` achieves pooled $\text{AUC}=0.9865$ (`95% CI: 0.9846–0.9883`; fold mean `0.9815 ± 0.0112`) and lowest calibration error ($\text{ECE}=0.0085$, $\text{Brier}=0.0442$), statistically matching `Random_Forest` ($\text{AUC}=0.9864$, `95% CI: 0.9843–0.9883`, $\text{F1}=0.9414$, $\text{MCC}=0.8828$) and `XGBoost` ($\text{AUC}=0.9856$, McNemar $p=0.9122$). Forward **chronological validation** (`2020+2022 -> 2023+2024`) yields $\text{AUC}=0.9869$ (`Hybrid_MCDM_XGB`) and $0.9868$ (`XGBoost`), while **cross-basin spatio-temporal transfer** (`East<=2022 -> West>=2023`, separated across the Godavari mainstem) retains $\text{AUC}=0.9797$ (`Random_Forest`) and $0.9796$ (`XGBoost`). Retrospective held-out-event testing on `2022_jul` achieves $\text{AUC}=0.9663$ (`XGBoost`). TreeExplainer SHAP ranks `elevation` ($21.96\%$), `crop_frac` ($20.10\%$), `mndwi_dry` ($10.67\%$), and `hand` ($10.51\%$) highest, explaining why upland rainfall weighting inflates linear 8-factor MCDM susceptibility in steep northern hills. Coupled with aligned WorldPop demographics ($9,316,770$ basin total), `1,542` OSM facilities, and `8,749` newly acquired OSM roads (`7,752.53 km`, `3,691` bridges), PRAVAH360 delivers calibrated spatial risk, live SHAP explanations, and transparent exposure prioritization.

**Keywords:** Flood Susceptibility Modelling; MCDM (AHP, TOPSIS, VIKOR, SAW); Gradient Boosting; Explainable AI (SHAP); Sentinel-1 SAR; Spatial Block Cross-Validation; Probability Calibration; Lower Godavari Basin.

---

## 1. Introduction

Monsoonal river deltas face recurring compound flood hazards driven by intense catchment rainfall, barrage releases, and low-gradient deltaic drainage bottlenecks. In coastal Andhra Pradesh, India, the Lower Godavari River Basin experiences flood discharges exceeding $2.5\text{ million cusecs}$ at Dowleswaram Barrage, impacting densely cultivated alluvial plains and settlements. Operational decision-makers require clear separation between long-term **terrain-hydrologic flood susceptibility** (modelled risk propensity), **observed satellite inundation** (empirical floodwater footprints), **estimated exposure** (overlay of people and assets in flood-prone zones), and **simulated gauge scenarios**—never conflating unverified indices with confirmed flood damage.

Recent geospatial AI studies highlight key methodological pitfalls: (1) naive random pixel splitting inflates accuracy via spatial autocorrelation; (2) asymmetric permanent-water masking or hard terrain thresholds in SAR labels can artificially separate uplands from valleys; (3) heuristic linear MCDM models can misassign flood risk when heavy monsoon rain falls primarily on upstream hill ranges rather than inundated floodplains; (4) retrospective event splits including future years cannot be described as future forecasting; and (5) probability calibration and statistical hypothesis testing are frequently omitted. This work addresses each issue systematically within the existing **PRAVAH360** platform.

---

## 2. Related Work

The comparative methodology builds upon **Khosravi et al. (2019)** (*Journal of Hydrology*, Vol. 573, pp. 311–323, `DOI: 10.1016/j.jhydrol.2019.03.073`), who benchmarked `VIKOR`, `TOPSIS`, and `SAW` against `Naive Bayes` (`NB`) and `Naive Bayes Tree` (`NBT`) across 11 conditioning factors in the Ningdu Catchment, China (reporting validation AUCs of `NBT=0.984`, `NB=0.979`, `SAW=0.970`, `TOPSIS=0.968`, `VIKOR=0.965` under 70:30 random splitting). Recent 2022–2026 advances (summarized across all 19 verified studies in [`literature_review_matrix.md`](literature_review_matrix.md)):

- **Regional MCDM & Indian Studies:** Mitra & Das (2022) compared `TOPSIS`, `VIKOR`, and `EDAS` in Koch Bihar ($\text{AUC} > 0.700$); Mitra et al. (2022) reported `AUC=0.73` for GIS-AHP in Uttar Dinajpur and urged sensitivity checks; Penki et al. (2022) mapped AHP susceptibility in neighboring Krishna District, Andhra Pradesh; and Kara & Singh (2024) produced an AHP Flood Risk Index across the Lower Godavari Basin without ML or SAR calibration tests. Efraimidou & Spiliotis (2024) analyzed GIS-DEMATEL sensitivity, and Leta & Adugna (2023) examined urban SETS flood vulnerability via MCDM-AHP.
- **Lower Godavari SAR Monitoring:** Mukherjee & Ghosh (2023) utilized GEE Sentinel-1 Otsu thresholding and GPM IMERG precipitation for July 2022 inundation around Polavaram ($170\text{ km}^2$), Yanam ($142\text{ km}^2$), Bhadrachalam ($91\text{ km}^2$), Kunavaram ($86\text{ km}^2$), and Kothapalli ($60\text{ km}^2$).
- **Ensemble Learning, XAI & Spatial Generalization:** Rahimi et al. (2026) evaluated `XGBoost` (`0.985`), `RF` (`0.984`), `LightGBM` (`0.982`), `DT` (`0.972`), and `GLM` (`0.879`) over Global Flood Database inventories; Amiri et al. (2024) and Widya et al. (2024) confirmed strong boosted-tree skill; Navarro et al. (2025) demonstrated geomorphic (`GFI/HAND`) gains; Hoang & Liou (2024) quantified anthropogenic LULC/NDVI shifts; Zhao et al. (2024) coupled `XGBoost` with `SHAP`; Adnan et al. (2023) exposed inter-model spatial disagreement ($r=0.62\text{–}0.91$); Ren et al. (2024) tested negative sampling variance; Mukomberanwa & Madamombe (2025) proposed AHP+ML fusion; and Borowska-Stefańska et al. (2023) linked flood-zone road closures to evacuation network load.

---

## 3. Research Gap and Contributions

1. **Leak-Audited Spatial, Chronological, and Cross-Basin Validation:** Quantifying spatial leakage across Random CV, 5-fold Spatial Block GroupKFold, retrospective held-out-event (`2022_jul`), chronological forward (`2020+2022 -> 2023+2024`), and cross-river spatio-temporal (`East<=2022 -> West>=2023`) regimes, plus explicit sensitivity bounds (`0.9586–0.9864`) removing slope and optical proxies.
2. **Traceable Resolution of Missing Infrastructure & Terrain Data:** Replacing empty OSM road vectors (`0` features) with `8,749` Overpass road/bridge LineStrings (`7,752.53 km`, `3,691` bridges), eliminating the western `1.88%` Chintalapudi/Eluru DEM gap via full GLO-30 coverage, and enforcing symmetric `JRC Occurrence < 15%` masking across all flood/non-flood classes.
3. **Empirically Tested Hybridization & Statistical Uncertainty:** Ablating feature-level MCDM fusion (`Hybrid_MCDM_XGB`) against multi-paradigm consensus (`Hybrid_MCDM_Ensemble`), backed by 1,000-resample Bootstrap 95% CIs, fold-wise Mean ± SD, calibration reliability ($\text{Brier}, \text{ECE}$), and exact McNemar hypothesis tests.
4. **Operational SHAP XAI Integration:** Connecting physical drivers cleanly to PRAVAH360's live FastAPI/Leaflet emergency interface.

---

## 4. Study Area and Data Acquisition

The study domain encompasses **21 GADM v4.1 mandals** across coastal/deltaic and upland Lower Godavari (`16.30°–18.02° N`, `80.84°–82.62° E`; `698,256` basin pixels on the harmonized `1147 × 1187` grid at $0.0015^\circ \approx 165\text{ m}$). Elevation ranges from `-4.5 m` in coastal lowlands to `1,305.8 m` in northern Eastern Ghats mandals (`RampaChodavaram`, `Addatigala`, `Polavaram`) (Figure 1).

![Study Area Elevation Map](figures/fig01_study_area_dem.png)
*Figure 1: Lower Godavari Basin study domain (21 GADM mandals) with Copernicus DEM GLO-30 elevation.*

| Domain | Source Dataset | Native Resolution | Derived Variables on 165 m Grid | Inside-Basin Coverage & Provenance Notes |
|---|---|---|---|---|
| **Terrain & Geomorphology** | Copernicus DEM GLO-30 & MERIT Hydro v1.0.1 | $30\text{ m}$ / $90\text{ m}$ | Elevation, Slope, Laplacian Curvature, HAND, $\ln(1+\text{UPA})$, TWI, SPI | `100%` elevation/slope/HAND (`0.013%` coastal edge NaN in UPA/TWI) |
| **Hydrography** | HydroSHEDS HydroRIVERS | Vector ($1{:}100\text{k}$) | River distance (`dist_river_m`), 5 km Drainage Density | `39,423` rasterized river cells; `0.0%` NaN |
| **Land Cover & Water** | ESA WorldCover v200 (2021) & JRC GSW v1.4 | $10\text{ m}$ / $30\text{ m}$ | `crop_frac`, `built_frac`, JRC Occurrence & Seasonality | `100%` coverage; symmetric `JRC < 15%` masks permanent/seasonal water |
| **Soil Properties** | ISRIC SoilGrids v2.0 ($0\text{–}5\text{ cm}$) | $250\text{ m}$ | Clay (`clay_pct`, $21.0\text{–}37.1\%$), Bulk Density (`bulk_density`, $0.79\text{–}1.45\text{ g/cm}^3$) | Native `9.18%` urban/river mask; training-fold median imputed |
| **Optical Indices** | Copernicus Sentinel-2 SR Harmonized (SCL masked) | $10\text{–}20\text{ m}$ | Feb–May 2022 `ndvi_dry`, `mndwi_dry`; Jul–Aug 2022 `mndwi_post2022` | `100%` dry clear-sky; `62.26%` valid flat pixels in Jul–Aug 2022 monsoon window |
| **Precipitation** | UCSB CHIRPS Pentad & Daily v2.0 | $\approx 5.5\text{ km}$ ($0.05^\circ$) | 2015–2024 JJAS `rain_monsoon_mean_mm` ($648\text{–}1,477\text{ mm}$) | Aligned without claiming finer-than-5.5 km precipitation variance |
| **Exposure Vectors** | WorldPop 2020 (UN-adj) & OSM Overpass API | $1\text{ km}$ & Vector | Aligned WorldPop (`9,316,770`), `1,542` facilities, **`8,749` roads (`7,752.53 km`), `3,691` bridges** | Provenance hashed in [`dataset_manifest.json`](../../data/research/dataset_manifest.json) |

---

## 5. Multi-Temporal Sentinel-1 Inventory & Cross-Sensor Audit

Legacy Ascending Track 129 (16 July 2022) had `0` May–June 2022 same-track pre-flood scenes. Multi-event flood extraction therefore utilizes exclusively **Descending Tracks 19 and 92**, computing independent same-track pre-vs.-post backscatter drops ($\Delta\text{VV}, \Delta\text{VH}$) after $30\text{ m}$ speckle filtering before mosaicking (`0.0%` NaN across all 21 mandals, Figures 2 & 4). Flood masks require `slope < 5°`, symmetric `JRC Occurrence < 15%`, `VH_post <= -19.0 dB`, `VV_post <= -13.0 dB`, and (`dVH <= -2.0 dB` or `dVV <= -2.0 dB`):

![Methodology Flowchart](figures/fig02_methodology_flowchart.png)
*Figure 2: Multi-source harmonization, same-track SAR change detection, anti-leakage validation, XAI, and exposure workflow.*

| Event ID | Peak Flood Dates | Same-Track Descending Pairs (Pre / Post) | Otsu VH (dB) | Observed SAR Flood Area ($\text{km}^2$) | Basin Area (%) | Potentially Exposed Pop (WorldPop) |
|---|---|---|---|---|---|---|
| `2020_aug` | 2020-08-10 .. 2020-08-26 | Trk19 (6/4), Trk92 (6/2) | `-17.66` | `981.95` | `5.17%` | `506,341` |
| `2022_jul` | 2022-07-12 .. 2022-07-24 | Trk19 (6/2), Trk92 (6/2) | `-18.22` | `1,246.50` | `6.56%` | `744,765` |
| `2023_jul` | 2023-07-20 .. 2023-08-05 | Trk19 (8/2), Trk92 (6/4) | `-18.60` | `1,425.17` | `7.50%` | `802,212` |
| `2024_jul` | 2024-07-20 .. 2024-08-05 | Trk19 (6/4), Trk92 (8/2) | `-18.47` | `1,864.34` | `9.81%` | `1,063,100` |
| `2024_sep` | 2024-08-30 .. 2024-09-12 | Trk19 (6/2), Trk92 (8/2) | `-16.43` | `417.39` | `2.20%` | `171,535` |

### 5.1 Sentinel-2 Cross-Validation & Root-Cause Decomposition of IoU = 0.3597
Against July 12–August 5, 2022 clear-sky Sentinel-2 water (`MNDWI_post > 0.05` and `dMNDWI > 0.15`, $434,753$ flat pixels covering `62.26%` of flat non-permanent basin terrain after `37.74%` monsoon cloud masking), SAR detections achieved high **`Precision = 82.81%`** ($\text{commission error} = 17.19\%$), confirming low false-alarm rate, yet modest **`IoU = 0.3597`** (`Recall = 38.88%`, **`61.12%` SAR omission relative to optical water**, `F1 = 0.5291`). Independent decomposition traces this SAR recall gap cleanly: **`89.65%` of optical water pixels missed by the SAR change rule lie on ESA WorldCover cropland (wet/emergent monsoon rice paddies)**, where median $\text{VH}_{\text{post}} = -19.31\text{ dB}$ is dark but median $\Delta\text{VH} = -1.93\text{ dB}$ falls `0.07 dB` short of the conservative `-2.0 dB` change cutoff because pre-monsoon deltaic paddy soils are already wet/irrigated and emergent paddy stalks introduce double-bounce backscatter; for deeper open optical water (`MNDWI > 0.25`), SAR recall rises to **`59.02%`**.

Excluding `JRC >= 15%` symmetrically yields $96,762$ multi-event flood pixels ($2,634.3\text{ km}^2$) and $52,631$ recurrent pixels ($1,432.9\text{ km}^2$), plus $376,261$ clean dry pixels outside a $495\text{ m}$ (3-pixel) exclusion buffer (`4,000` flood + `4,000` dry = $8,000$ spatially thinned samples). All 16 predictors pass VIF screening (`elevation 5.796`, `spi 5.749`, `slope 5.340`, `twi 5.294`, rest `< 3.9`, Table 6).

![Conditioning Factors](figures/fig03_conditioning_factors.png)
*Figure 3: Flood conditioning factors on the 165 m harmonized Lower Godavari grid.*

![Multi-Event SAR Inundation](figures/fig04_multi_event_sar_inundation.png)
*Figure 4: Multi-event same-track Sentinel-1 flood footprints (2020–2024) excluding JRC permanent water.*

---

## 6. Comparative Methodology: MCDM, ML, Hybrid & Explainable AI

Five MCDM baselines (`AHP_5Factor` with approved `0.25/0.25/0.20/0.15/0.15` weights $\text{CR}=0.000134$; `AHP` 8-factor Saaty matrix $\text{CR}=0.003106$; bounded `[1, 10]` ratio `SAW`; Euclidean `TOPSIS`; compromise `VIKOR`), six ML classifiers (`Naive_Bayes`, `Logistic_Regression`, `Decision_Tree_NBTree`, `Random_Forest`, `XGBoost`, `LightGBM`), and two hybrids (`Hybrid_MCDM_XGB` 20-feature fusion; `Hybrid_MCDM_Ensemble` consensus blend of `Hybrid_MCDM_XGB + LightGBM + Random_Forest`) were evaluated identically across:
1. **Stratified 5-Fold Random CV** vs. **5-Fold Spatial Block GroupKFold** (5 contiguous K-Means geographic blocks).
2. **Retrospective Held-Out-Event Validation** (`2020_aug + 2023_jul + 2024_jul -> 2022_jul`, not termed future forecasting because training events `2023/2024` occur after the `2022_jul` target chronologically).
3. **Chronological Forward Temporal Validation** (`2020_aug + 2022_jul -> unseen future 2023_jul + 2024_jul`).
4. **Spatio-Temporal Cross-Basin Forecasting** (`East >= 81.77°E in 2020+2022 -> unseen West <= 81.73°E in 2023+2024`).

All ML imputation, scaling, and calibration fit strictly within training folds. Uncertainty is quantified via 5-block **Fold Mean ± SD**, **1,000-resample Bootstrap 95% CIs**, and **exact McNemar significance tests**.

---

## 7. Experimental Results & Comparative Analysis

### 7.1 Spatial Block CV, Statistical Reliability & Calibration
Table 1 (`table1_model_comparison_spatial_cv.csv`) summarizes full performance across all 13 models:

| Model | Family | Random AUC | Spatial Block AUC (95% CI) | Fold Mean ± SD | PR-AUC | F1 | MCC | Brier | ECE |
|---|---|---:|---|---|---|---|---|---|---|
| **`Hybrid_MCDM_Ensemble`** | Hybrid | `0.9933` | **`0.9865`** (`0.9846–0.9883`) | **`0.9815 ± 0.0112`** | **`0.9854`** | `0.9386` | `0.8768` | `0.0442` | **`0.0085`** |
| **`Random_Forest`** | ML | `0.9921` | `0.9864` (`0.9843–0.9883`) | `0.9811 ± 0.0125` | `0.9851` | **`0.9414`** | **`0.8828`** | **`0.0439`** | `0.0245` |
| **`XGBoost`** | ML | **`0.9934`** | `0.9856` (`0.9835–0.9875`) | `0.9810 ± 0.0106` | `0.9844` | `0.9384` | `0.8763` | `0.0473` | `0.0230` |
| **`LightGBM`** | ML | `0.9933` | `0.9854` (`0.9830–0.9874`) | `0.9803 ± 0.0110` | `0.9841` | `0.9400` | `0.8798` | `0.0472` | `0.0260` |
| `Hybrid_MCDM_XGB` | Hybrid | `0.9932` | `0.9848` (`0.9827–0.9867`) | `0.9795 ± 0.0118` | `0.9838` | `0.9357` | `0.8710` | `0.0488` | `0.0259` |
| `Logistic_Regression` | ML | `0.9854` | `0.9769` (`0.9735–0.9798`) | `0.9608 ± 0.0309` | `0.9679` | `0.9277` | `0.8537` | `0.0540` | `0.0128` |
| `Decision_Tree_NBTree` | ML | `0.9851` | `0.9759` (`0.9730–0.9789`) | `0.9645 ± 0.0094` | `0.9724` | `0.9265` | `0.8523` | `0.0565` | `0.0274` |
| `Naive_Bayes` | ML | `0.9659` | `0.9611` (`0.9568–0.9652`) | `0.9349 ± 0.0442` | `0.9397` | `0.9084` | `0.8116` | `0.0935` | `0.0937` |
| `AHP_5Factor` | MCDM | `0.9583` | `0.9583` (`0.9537–0.9626`) | `0.9318 ± 0.0439` | `0.9443` | `0.7594` | `0.4734` | `0.1892` | `0.2719` |
| `SAW` | MCDM | `0.9469` | `0.9469` (`0.9421–0.9521`) | `0.9146 ± 0.0588` | `0.9277` | `0.8402` | `0.6684` | `0.1480` | `0.2223` |
| `AHP` (8-Factor) | MCDM | `0.8857` | `0.8857` (`0.8788–0.8924`) | `0.8657 ± 0.0725` | `0.8559` | `0.6890` | `0.2261` | `0.2541` | `0.2495` |
| `TOPSIS` | MCDM | `0.8627` | `0.8627` (`0.8551–0.8701`) | `0.8401 ± 0.0829` | `0.8328` | `0.6796` | `0.1713` | `0.2949` | `0.2889` |
| `VIKOR` | MCDM | `0.7713` | `0.7713` (`0.7615–0.7816`) | `0.7768 ± 0.1234` | `0.7068` | `0.7025` | `0.2835` | `0.2463` | `0.1854` |

*(McNemar exact tests confirm `XGBoost` outperforms `AHP` [$p < 10^{-6}$] and `SAW` [$p < 10^{-6}$], whereas classification differences among top tree learners are statistically comparable: `XGBoost` vs. `Random_Forest` $p = 0.0520$, vs. `LightGBM` $p = 0.2232$, vs. `Hybrid_MCDM_Ensemble` $p = 0.9122$.)*

![Susceptibility Comparison Maps](figures/fig05_susceptibility_comparison_maps.png)
*Figure 5: Spatial susceptibility comparison across MCDM, ML, and Hybrid models.*

![ROC, PR & Calibration](figures/fig06_roc_pr_calibration.png)
*Figure 6: Spatial Block 5-Fold ROC, Precision–Recall, and Reliability/Calibration curves (`Hybrid_MCDM_Ensemble` `ECE = 0.0085`).*

### 7.2 Ablation, Multi-Regime Temporal Validation & Leakage Sensitivity
Feature ablation (`table2_ablation_study.csv`) shows systematic gain from terrain-only (`AUC=0.9600`, `MCC=0.8137`, `Brier=0.0717`) to terrain+hydro/LULC (`0.9836`) to all 16 physical predictors (`0.9856`, `Brier=0.0473`), while adding 4 linear MCDM features (`Hybrid_MCDM_XGB`, `0.9848`) does not outperform full physical `XGBoost`. Rather, **consensus blending (`Hybrid_MCDM_Ensemble`) lowers calibration error (ECE) by `63%` relative to standalone `XGBoost` (`0.0085` vs. `0.0230`)** without sacrificing discrimination.

Across temporal and spatio-temporal splits (`table3_temporal_validation.csv`):
- **Chronological Forward (`2020+2022 -> future 2023+2024`):** `Hybrid_MCDM_XGB` $\text{AUC}=0.9869$ (`MCC=0.8932`), `XGBoost` $0.9868$ (`MCC=0.8943`), `LightGBM` $0.9863$, `Random_Forest` $0.9861$.
- **Spatio-Temporal Cross-Basin (`East<=2022 -> unseen West>=2023`):** `Random_Forest` $\text{AUC}=0.9797$ (`MCC=0.8673`), `XGBoost` $0.9796$ (`MCC=0.8642`), `Hybrid_MCDM_XGB` $0.9793$, `LightGBM` $0.9784$.
- **Retrospective Held-Out-Event (`2020+2023+2024 -> 2022_jul`):** `XGBoost` $\text{AUC}=0.9663$ (`MCC=0.8228`), `Hybrid_MCDM_XGB` $0.9656$, `LightGBM` $0.9651$, `Random_Forest` $0.9623$.

Under severe leakage stress-tests (`audit_phase12_diagnostics.json`), enforcing flat terrain (`slope < 5°`) on *both* flood and non-flood classes (`XGBoost` pooled $\text{AUC}=0.9768$, fold `0.9741 ± 0.0096`) and further removing all optical/crop predictors (`ndvi_dry, mndwi_dry, crop_frac, built_frac`, post-2020 dry-season signatures) still retains strong physical skill (**pooled $\text{AUC}=0.9586$, fold `0.9463 ± 0.0179`**), proving that ~`0.027` AUC stems from steep-slope domain separation + dry agricultural moisture proxies while `0.9586` reflects pure hydro-geomorphic predictability.

### 7.3 Explainable AI (SHAP) & Upland MCDM Bias
TreeExplainer SHAP (`table4_shap_feature_importance.csv`, Figures 7–8) ranks physical drivers across 16 predictors: `elevation` ($21.96\%$, $r=-0.706$), `crop_frac` ($20.10\%$, $r=+0.985$), `mndwi_dry` ($10.67\%$, $r=+0.864$), `hand` ($10.51\%$, $r=-0.524$), `ndvi_dry` ($10.20\%$, $r=+0.660$), `slope` ($5.17\%$, $r=-0.430$), `rain_monsoon_mean_mm` ($4.56\%$, $r=+0.560$), `clay_pct` ($2.98\%$, $r=+0.481$), and `dist_river_m` ($2.67\%$, $r=-0.317$). Because Eastern Ghats uplands (`Addatigala`, `RampaChodavaram`) receive heavier orographic monsoon rainfall ($1,250\text{–}1,477\text{ mm}$) than delta lowlands ($700\text{–}950\text{ mm}$), linear $+1$ local rainfall weighting causes 8-factor `AHP` to over-predict susceptibility in mountainous `Addatigala` ($\text{AHP mean}=0.6124$ vs. $1.17\text{ km}^2$ recurrent SAR flood), whereas tree models learn non-linear lowland terrain interactions (`Addatigala = 0.0170`). Under $\pm 20\%$ OAT sensitivity perturbation, 8-factor `AHP` AUC remains within `0.8821–0.9042`.

![SHAP Beeswarm](figures/fig07_shap_beeswarm.png)
*Figure 7: SHAP Beeswarm summary across the 16 physical conditioning predictors.*

![SHAP Global Importance](figures/fig08_shap_global_bar.png)
*Figure 8: Global mean $|SHAP|$ importance ranking.*

![Spatial Leakage and Confusion Matrix](figures/fig09_spatial_leakage_and_cm.png)
*Figure 9: Spatial leakage inflation audit (Random CV vs. Spatial Block CV ROC-AUC) and Hybrid MCDM Ensemble confusion matrix.*

---

## 8. Infrastructure Exposure & Emergency Decision Support Integration

Overlaying `Hybrid_MCDM_XGB` susceptibility zones against aligned WorldPop demographics (`9,316,770` total), `1,542` mapped OSM facilities, and `8,749` OSM roads (`7,752.53 km`, `3,691` bridges) yields mandal-level exposure indicators (`table5_mandal_exposure_summary.csv`, Figure 10)—distinct from confirmed damage:
- **Highest Potential Population Exposure (High/Very High zones):** `Ramachandrapuram` (`502,579`), `Kakinada` (`444,937`), `Tanuku` (`425,728`), `Bhimavaram` (`390,513`), and `Narsapur` (`386,976`).
- **Critical Road & Bridge Exposure:** `Tanuku` ($280.82\text{ km}$, $139$ bridges), `Bhimavaram` ($263.31\text{ km}$, $267$ bridges), `Eluru` ($260.11\text{ km}$, $297$ bridges), and `Ramachandrapuram` ($258.26\text{ km}$, $47$ bridges).

![Mandal Exposure Roads & Population](figures/fig10_mandal_exposure_roads_pop.png)
*Figure 10: Top 12 Lower Godavari mandals ranked by estimated exposed population and high-susceptibility OSM road corridors.*

---

## 9. Limitations & Conclusion

Key methodological and operational limitations remain: (1) CHIRPS $0.05^\circ$ ($\approx 5.5\text{ km}$) coarse native precipitation resolution; (2) ISRIC SoilGrids $9.18\%$ native urban/water masking; (3) C-band SAR omission relative to clear-sky Sentinel-2 water (`IoU = 0.3597`, `Recall = 38.88%`, `61.12%` SAR omission driven `89.65%` by flooded/emergent monsoon paddy canopies at median `dVH = -1.93 dB`) paired with `37.74%` Sentinel-2 monsoon cloud omission (`62.26%` valid flat coverage); (4) distinction between retrospective held-out-event validation (`2020+2023+2024 -> 2022_jul`) and true forward chronological (`2020+2022 -> 2023+2024`) generalization; (5) conceptual separation between static terrain flood susceptibility, observed SAR flood inundation, WorldPop demographic/infrastructure exposure, and prospective future flood risk (with unconfigured `GOOGLE_WEATHER_API_KEY`, stored CWC/WRD gauge benchmarks rather than live telemetry, and prospective GloFAS forecasting); and (6) minor global transductive percentile bounds on the unsupervised MCDM scaling step.

Through symmetric permanent/seasonal water exclusion, verified multi-regime spatial, chronological, and cross-basin validation, statistically quantified bootstrap uncertainty (`Random_Forest AUC=0.9864`, `Hybrid_MCDM_Ensemble AUC=0.9865`, `ECE=0.0085`), and real-time TreeExplainer SHAP operationalization inside FastAPI and Leaflet, PRAVAH360 provides an empirically grounded, scientifically transparent flood intelligence benchmark.

---

## References

1. Adnan, M. S. G., Siam, Z. S., Kabir, I., Kabir, Z., Ahmed, M. R., Hassan, Q. K., Rahman, R. M., & Dewan, A. (2023). A novel framework for addressing uncertainties in machine learning-based geospatial approaches for flood prediction. *Journal of Environmental Management*, 326, 116813. https://doi.org/10.1016/j.jenvman.2022.116813
2. Amiri, A., Soltani, K., Ebtehaj, I., & Bonakdari, H. (2024). A novel machine learning tool for current and future flood susceptibility mapping by integrating remote sensing and geographic information systems. *Journal of Hydrology*, 632, 130936. https://doi.org/10.1016/j.jhydrol.2024.130936
3. Borowska-Stefańska, M., Kowalski, M., Wiśniewski, S., & Dulebenets, M. A. (2023). The impact of self-evacuation from flood hazard areas on the equilibrium of the road transport. *Safety Science*, 157, 105934. https://doi.org/10.1016/j.ssci.2022.105934
4. Debnath, J., Sahariah, D., Mazumdar, M., Lahon, D., Meraj, G., Hashimoto, S., Kumar, P., Singh, S. K., Kanga, S., Chand, K., & Saikia, A. (2023). Evaluating Flood Susceptibility in the Brahmaputra River Basin: An Insight into Asia's Eastern Himalayan Floodplains Using Machine Learning and Multi-Criteria Decision-Making. *Earth Systems and Environment*, 7(4), 733–760. https://doi.org/10.1007/s41748-023-00358-w
5. Efraimidou, E., & Spiliotis, M. (2024). A GIS-Based Flood Risk Assessment Using the Decision-Making Trial and Evaluation Laboratory Approach at a Regional Scale. *Environmental Processes*, 11(1), 9. https://doi.org/10.1007/s40710-024-00683-w
6. Hoang, D.-V., & Liou, Y.-A. (2024). Assessing the influence of human activities on flash flood susceptibility in mountainous regions of Vietnam. *Ecological Indicators*, 158, 111417. https://doi.org/10.1016/j.ecolind.2023.111417
7. Kara, R., & Singh, P. (2024). Flood assessment for Lower Godavari basin by using the application of GIS-based analytical hierarchy process. *International Journal of System Assurance Engineering and Management* (Advance online publication). https://doi.org/10.1007/s13198-024-02595-2
8. Khosravi, K., Shahabi, H., Pham, B. T., Adamowski, J., Shirzadi, A., Pradhan, B., Dou, J., Ly, H.-B., Gróf, G., Ho, H. L., Hong, H., Chapi, K., & Prakash, I. (2019). A comparative assessment of flood susceptibility modeling using Multi-Criteria Decision-Making Analysis and Machine Learning Methods. *Journal of Hydrology*, 573, 311–323. https://doi.org/10.1016/j.jhydrol.2019.03.073
9. Leta, B. M., & Adugna, D. (2023). Characterizing the level of urban Flood vulnerability using the social-ecological-technological systems framework, the case of Adama city, Ethiopia. *Heliyon*, 9(10), e20723. https://doi.org/10.1016/j.heliyon.2023.e20723
10. Mitra, R., & Das, J. (2022). A comparative assessment of flood susceptibility modelling of GIS-based TOPSIS, VIKOR, and EDAS techniques in the Sub-Himalayan foothills region of Eastern India. *Environmental Science and Pollution Research*, 30(6), 16036–16067. https://doi.org/10.1007/s11356-022-23168-5
11. Mitra, R., Saha, P., & Das, J. (2022). Assessment of the performance of GIS-based analytical hierarchical process (AHP) approach for flood modelling in Uttar Dinajpur district of West Bengal, India. *Geomatics, Natural Hazards and Risk*, 13(1), 2183–2226. https://doi.org/10.1080/19475705.2022.2112094
12. Mukherjee, J., & Ghosh, S. (2023). Decoding the Vitality of Earth Observation for Flood Monitoring in the Lower Godavari River Basin, India. *Journal of the Geological Society of India*, 99(6), 802–808. https://doi.org/10.1007/s12594-023-2387-9
13. Mukomberanwa, N. T., & Madamombe, H. K. (2025). Next generation data-driven flood susceptibility modelling with spatial machine learning. *Scientific African*, 30, e03082. https://doi.org/10.1016/j.sciaf.2025.e03082
14. Navarro, J. S., Zhuang, R., Albertini, C., & Manfreda, S. (2025). Mapping flood susceptibility using Random Forest exploiting satellite observations and geomorphic features. *Science of The Total Environment*, 1002, 180592. https://doi.org/10.1016/j.scitotenv.2025.180592
15. Penki, R., Basina, S. S., & Tanniru, S. R. (2022). Application of geographical information system-based analytical hierarchy process modeling for flood susceptibility mapping of Krishna District in Andhra Pradesh. *Environmental Science and Pollution Research*, 30(44), 99062–99075. https://doi.org/10.1007/s11356-022-22924-x
16. Rahimi, M., Malekmohammadi, B., Firozjaei, M. K., Kerachian, R., Arsanjani, J. J., Tan, M. L., Awange, J., Savic, D., Duan, Q., & AghaKouchak, A. (2026). Integrating geospatial intelligence and machine learning for flood susceptibility mapping. *Scientific Reports*, 16(1), 10228. https://doi.org/10.1038/s41598-026-41014-3
17. Ren, H., Pang, B., Bai, P., Zhao, G., Liu, S., Liu, Y., & Li, M. (2024). Flood Susceptibility Assessment with Random Sampling Strategy in Ensemble Learning (RF and XGBoost). *Remote Sensing*, 16(2), 320. https://doi.org/10.3390/rs16020320
18. Widya, L. K., Rezaie, F., Lee, W., Lee, C.-W., Nurwatik, N., & Lee, S. (2024). Flood susceptibility mapping of Cheongju, South Korea based on the integration of environmental factors using various machine learning approaches. *Journal of Environmental Management*, 364, 121291. https://doi.org/10.1016/j.jenvman.2024.121291
19. Zhao, J., Zhang, C., Wang, J., Abbas, Z., & Zhao, Y. (2024). Machine learning and SHAP-based susceptibility assessment of storm flood in rapidly urbanizing areas: a case study of Shenzhen, China. *Geomatics, Natural Hazards and Risk*, 15(1), 2311889. https://doi.org/10.1080/19475705.2024.2311889
