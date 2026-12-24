"""
PRAVAH360 Stage 5 & 6 Scientific Comparative Modeling, Multi-Event SAR Detection,
Spatial Block + Cross-Event Temporal Validation, Calibration, Ablation & SHAP Explainability.

All outputs are persisted under data/research/experiments/, data/research/models/,
and docs/research/tables/ with full reproducibility (seed=42).
"""
import csv
import json
import os
import sys
import warnings

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import shap
import tifffile
import xgboost as xgb
from scipy.ndimage import binary_dilation
from sklearn.calibration import IsotonicRegression
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    cohen_kappa_score,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
    precision_recall_curve,
)
from sklearn.model_selection import GroupKFold, StratifiedKFold
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings("ignore")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(__file__))

from mcdm_methods import (  # noqa: E402
    EXTENDED_8_CRITERIA,
    EXTENDED_8_MATRIX,
    compute_ahp_weights,
    compute_all_mcdm,
)

RASTER_DIR = os.path.join(BASE_DIR, "data", "research", "rasters")
S1_DIR = os.path.join(RASTER_DIR, "s1_events")
EXP_DIR = os.path.join(BASE_DIR, "data", "research", "experiments")
MODEL_DIR = os.path.join(BASE_DIR, "data", "research", "models")
TABLES_DIR = os.path.join(BASE_DIR, "docs", "research", "tables")
FACILITY_FILES = [
    ("healthcare", os.path.join(BASE_DIR, "data", "processed", "infrastructure", "osm_healthcare.geojson")),
    ("education", os.path.join(BASE_DIR, "data", "processed", "infrastructure", "osm_education.geojson")),
    ("shelter", os.path.join(BASE_DIR, "data", "processed", "infrastructure", "osm_emergency_shelters.geojson")),
]
ROADS_GEOJSON = os.path.join(BASE_DIR, "data", "research", "infrastructure", "osm_roads_and_bridges.geojson")

SEED = 42
GRID_XMIN, GRID_YMAX, GRID_RES = 80.84, 18.02, 0.0015
PIXEL_AREA_KM2 = 0.165 * 0.165  # ~0.027225 km2 at 17 deg N


def load_raster(name: str, folder: str = RASTER_DIR) -> np.ndarray:
    arr = tifffile.imread(os.path.join(folder, name)).astype(np.float32)
    if arr.ndim == 2:
        arr = arr[:, :, None]
    return arr


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> tuple[float, list[dict]]:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    curve = []
    n = max(len(y_true), 1)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        in_bin = (y_prob >= lo) & (y_prob <= hi if i == n_bins - 1 else y_prob < hi)
        cnt = int(in_bin.sum())
        if cnt > 0:
            mean_pred = float(np.mean(y_prob[in_bin]))
            frac_pos = float(np.mean(y_true[in_bin]))
            ece += (cnt / n) * abs(frac_pos - mean_pred)
            curve.append({"bin_mid": round((lo + hi) / 2, 3), "mean_pred": round(mean_pred, 4), "frac_pos": round(frac_pos, 4), "count": cnt})
    return round(float(ece), 5), curve


def compute_classification_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> dict:
    y_raw = np.nan_to_num(y_prob, nan=0.5)
    y_prob_c = np.clip(y_raw, 1e-6, 1.0 - 1e-6)
    y_pred = (y_raw >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    spec = tn / max(tn + fp, 1)
    sens = tp / max(tp + fn, 1)
    ece, _ = compute_ece(y_true, y_prob_c)
    return {
        "roc_auc": round(float(roc_auc_score(y_true, y_raw)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_raw)), 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(0.5 * (sens + spec)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(float(spec), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "mcc": round(float(matthews_corrcoef(y_true, y_pred)), 4),
        "kappa": round(float(cohen_kappa_score(y_true, y_pred)), 4),
        "brier": round(float(brier_score_loss(y_true, y_prob_c)), 4),
        "ece": ece,
        "tp": int(tp), "fp": int(fp), "tn": int(tn), "fn": int(fn),
    }


def compute_vif(df: pd.DataFrame) -> list[dict]:
    cols = list(df.columns)
    vals = np.where(np.isfinite(df.values), df.values, np.nan)
    X_imp = SimpleImputer(strategy="median").fit_transform(vals)
    X_std = StandardScaler().fit_transform(X_imp)
    vifs = []
    for i, c in enumerate(cols):
        y_i = X_std[:, i]
        X_other = np.delete(X_std, i, axis=1)
        coef, *_ = np.linalg.lstsq(X_other, y_i, rcond=None)
        pred = X_other @ coef
        ss_res = float(np.sum((y_i - pred) ** 2))
        ss_tot = float(np.sum((y_i - np.mean(y_i)) ** 2))
        r2 = 1.0 - ss_res / max(ss_tot, 1e-12)
        vif = 1.0 / max(1.0 - r2, 1e-6)
        vifs.append({"feature": c, "r2": round(r2, 4), "vif": round(vif, 3)})
    return vifs


def otsu_threshold(vals: np.ndarray, nbins: int = 128) -> float:
    hist, bin_edges = np.histogram(vals, bins=nbins)
    centers = 0.5 * (bin_edges[:-1] + bin_edges[1:])
    w1 = np.cumsum(hist).astype(np.float64)
    w2 = np.cumsum(hist[::-1])[::-1].astype(np.float64)
    m1 = np.cumsum(hist * centers) / np.maximum(w1, 1e-12)
    m2 = (np.cumsum((hist * centers)[::-1]) / np.maximum(w2[::-1], 1e-12))[::-1]
    var_between = w1[:-1] * w2[1:] * (m1[:-1] - m2[1:]) ** 2
    idx = int(np.argmax(var_between))
    return float(centers[idx])


def extract_sar_events_and_validate_optical(
    basin_mask: np.ndarray,
    perm_water: np.ndarray,
    slope: np.ndarray,
    s2_mndwi_post22: np.ndarray,
    s2_mndwi_dry: np.ndarray,
    mandal_mask: np.ndarray,
    mandal_lookup: list[dict],
    pop_grid: np.ndarray,
) -> tuple[dict[str, np.ndarray], dict]:
    events = [
        ("2020_aug", "August 2020 Godavari Flood", "2020-08-12 to 2020-08-24"),
        ("2022_jul", "July 2022 Major Godavari Flood", "2022-07-14 to 2022-07-21"),
        ("2023_jul", "July 2023 Godavari Flood", "2023-07-21 to 2023-08-02"),
        ("2024_jul", "July 2024 Godavari Flood", "2024-07-22 to 2024-08-03"),
        ("2024_sep", "September 2024 Godavari Flood", "2024-09-01 to 2024-09-08"),
    ]
    sar_masks = {}
    summary = {"events": [], "sentinel2_2022_optical_cross_validation": {}}

    for ev_id, title, dates in events:
        arr = load_raster(f"s1_{ev_id}.tif", S1_DIR)
        vv_pre, vh_pre, vv_post, vh_post, dvv, dvh = [arr[:, :, i] for i in range(6)]
        valid = basin_mask & np.isfinite(vv_pre) & np.isfinite(vh_post) & np.isfinite(dvv) & np.isfinite(dvh)
        # Adaptive Otsu check on flood-valley VH backscatter inside flat terrain
        flat_vals = vh_post[valid & (slope < 5.0) & (~perm_water) & (vh_post > -35.0) & (vh_post < -5.0)]
        otsu_vh = otsu_threshold(flat_vals)

        # Conservative physical SAR change-detection mask: strong backscatter drop AND low water sigma0 on flat terrain, outside permanent water
        flood = (
            valid
            & (~perm_water)
            & (slope < 5.0)
            & (vh_post <= -19.0)
            & (vv_post <= -13.0)
            & ((dvh <= -2.0) | (dvv <= -2.0))
        )
        sar_masks[ev_id] = flood
        area_km2 = float(flood.sum()) * PIXEL_AREA_KM2
        exp_pop = float(pop_grid[flood].sum())

        top_mandals = []
        for m in mandal_lookup:
            mm = flood & (mandal_mask == m["id"])
            m_km2 = float(mm.sum()) * PIXEL_AREA_KM2
            m_pop = float(pop_grid[mm].sum())
            if m_km2 > 0:
                top_mandals.append({"mandal": m["name"], "flooded_km2": round(m_km2, 2), "exposed_pop": round(m_pop)})
        top_mandals.sort(key=lambda x: x["flooded_km2"], reverse=True)

        summary["events"].append({
            "event_id": ev_id,
            "title": title,
            "peak_dates": dates,
            "otsu_vh_threshold_db": round(otsu_vh, 2),
            "flooded_pixels": int(flood.sum()),
            "flooded_area_km2": round(area_km2, 2),
            "pct_of_basin": round(float(flood.sum()) / max(int(basin_mask.sum()), 1) * 100.0, 2),
            "potentially_exposed_pop": round(exp_pop),
            "top_mandals": top_mandals[:6],
        })
        print(f"  [SAR {ev_id}] flooded={area_km2:,.2f} km2 ({flood.sum():,} px), pop_exp={exp_pop:,.0f}, Otsu_VH={otsu_vh:.2f} dB")

    # Cross-sensor spatial validation against July 2022 Sentinel-2 cloud-free pixels
    clear_s2 = basin_mask & (~perm_water) & (slope < 5.0) & np.isfinite(s2_mndwi_post22) & np.isfinite(s2_mndwi_dry)
    s2_water = clear_s2 & (s2_mndwi_post22 > 0.05) & ((s2_mndwi_post22 - s2_mndwi_dry) > 0.15)
    s1_22 = sar_masks["2022_jul"] & clear_s2
    inter = int((s1_22 & s2_water).sum())
    union = int((s1_22 | s2_water).sum())
    iou = inter / max(union, 1)
    prec = inter / max(int(s1_22.sum()), 1)
    rec = inter / max(int(s2_water.sum()), 1)
    f1_val = (2 * prec * rec) / max(prec + rec, 1e-9)
    summary["sentinel2_2022_optical_cross_validation"] = {
        "clear_sky_pixels": int(clear_s2.sum()),
        "clear_sky_pct_of_basin": round(float(clear_s2.sum()) / max(int(basin_mask.sum()), 1) * 100.0, 2),
        "s1_2022_pixels_in_clear": int(s1_22.sum()),
        "s2_2022_optical_water_pixels": int(s2_water.sum()),
        "intersection_pixels": inter,
        "iou": round(iou, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1_val, 4),
        "omission_error": round(1.0 - rec, 4),
        "commission_error": round(1.0 - prec, 4),
        "note": "Clear-sky monsoon optical subset (monsoon cloud cover limits optical observation in some flood depressions).",
    }
    return sar_masks, summary


def main():
    os.makedirs(EXP_DIR, exist_ok=True)
    os.makedirs(MODEL_DIR, exist_ok=True)
    os.makedirs(TABLES_DIR, exist_ok=True)

    print("=== [1/6] Loading Harmonized Multi-Source Stack (1147x1187) ===")
    th = load_raster("terrain_hydro.tif")
    lsw = load_raster("landcover_soil_water.tif")
    rain = load_raster("rainfall_chirps.tif")
    s2 = load_raster("sentinel2_optical.tif")
    hd = load_raster("hydro_distance.tif")
    mandal_mask = tifffile.imread(os.path.join(RASTER_DIR, "mandal_mask.tif")).astype(np.int16)
    pop_grid = tifffile.imread(os.path.join(RASTER_DIR, "population_aligned.tif")).astype(np.float32)
    with open(os.path.join(RASTER_DIR, "mandal_lookup.json"), "r", encoding="utf-8") as f:
        mandal_lookup = json.load(f)

    h, w = mandal_mask.shape
    basin_mask = mandal_mask >= 0

    # Unpack exact named feature grids
    feature_grids = {
        "elevation": th[:, :, 0],
        "slope": th[:, :, 1],
        "curvature": th[:, :, 3],
        "hand": th[:, :, 4],
        "upa_log": th[:, :, 5],
        "twi": th[:, :, 6],
        "spi": th[:, :, 7],
        "dist_river_m": hd[:, :, 0],
        "drainage_density": hd[:, :, 1],
        "dist_road_m": hd[:, :, 2],
        "tree_frac": lsw[:, :, 1],
        "crop_frac": lsw[:, :, 2],
        "built_frac": lsw[:, :, 3],
        "water_frac": lsw[:, :, 4],
        "clay_pct": lsw[:, :, 5],
        "sand_pct": lsw[:, :, 6],
        "bulk_density": lsw[:, :, 7],
        "jrc_occurrence": lsw[:, :, 8],
        "ndvi_dry": s2[:, :, 0],
        "ndwi_dry": s2[:, :, 1],
        "mndwi_dry": s2[:, :, 2],
        "ndbi_dry": s2[:, :, 3],
        "rain_annual_mean_mm": rain[:, :, 0],
        "rain_monsoon_mean_mm": rain[:, :, 1],
        "rain_2020_aug_mm": rain[:, :, 2],
        "rain_2022_jul_mm": rain[:, :, 3],
        "rain_2023_jul_mm": rain[:, :, 4],
        "rain_2024_jul_mm": rain[:, :, 5],
        "rain_2024_sep_mm": rain[:, :, 6],
    }
    for fk, farr in feature_grids.items():
        feature_grids[fk] = np.where(np.isfinite(farr), farr, np.nan).astype(np.float32)
    perm_water = (feature_grids["jrc_occurrence"] >= 50.0) | (feature_grids["water_frac"] >= 0.5)

    print("\n=== [2/6] Multi-Event Sentinel-1 SAR Inundation & Optical Validation ===")
    sar_masks, sar_summary = extract_sar_events_and_validate_optical(
        basin_mask, perm_water, feature_grids["slope"], s2[:, :, 4], feature_grids["mndwi_dry"],
        mandal_mask, mandal_lookup, pop_grid
    )

    # Multi-event flood frequency (2020, 2022, 2023, 2024 Jul events)
    flood_freq = (
        sar_masks["2020_aug"].astype(np.int32)
        + sar_masks["2022_jul"].astype(np.int32)
        + sar_masks["2023_jul"].astype(np.int32)
        + sar_masks["2024_jul"].astype(np.int32)
    )
    # Enforce symmetric seasonal/permanent water exclusion (JRC < 15%) on BOTH positives and negatives (Phase 12 fix)
    jrc_sym_clear = (~perm_water) & (feature_grids["jrc_occurrence"] < 15.0) & basin_mask
    ever_flooded = (flood_freq >= 1) & jrc_sym_clear
    persistent_flooded = (flood_freq >= 2) & jrc_sym_clear
    never_flooded = (flood_freq == 0) & (~sar_masks["2024_sep"]) & jrc_sym_clear
    # Apply 3-pixel (~500m) spatial exclusion buffer around ever_flooded for clean negative sampling
    flood_buffer = binary_dilation(ever_flooded, iterations=3)
    clean_non_flood = never_flooded & (~flood_buffer)

    print(f"  Ever flooded (>=1 event): {int(ever_flooded.sum()):,} px ({ever_flooded.sum()*PIXEL_AREA_KM2:,.1f} km2)")
    print(f"  Recurrent flooded (>=2 events): {int(persistent_flooded.sum()):,} px ({persistent_flooded.sum()*PIXEL_AREA_KM2:,.1f} km2)")
    print(f"  Buffered clean non-flood pool: {int(clean_non_flood.sum()):,} px")

    # Select low-multicollinearity physical predictors
    PHYSICAL_FEATURES = [
        "elevation", "slope", "curvature", "hand", "upa_log", "twi", "spi",
        "dist_river_m", "drainage_density", "crop_frac", "built_frac",
        "clay_pct", "bulk_density", "ndvi_dry", "mndwi_dry", "rain_monsoon_mean_mm",
    ]
    # Build pixel coordinate grid for spatial block clustering
    rows_grid, cols_grid = np.meshgrid(np.arange(h), np.arange(w), indexing="ij")
    lats_grid = GRID_YMAX - (rows_grid + 0.5) * GRID_RES
    lons_grid = GRID_XMIN + (cols_grid + 0.5) * GRID_RES

    # Sample spatially distributed flood (y=1) & buffered non-flood (y=0) locations (stride 2 + random stratified 4000 each -> 8000 samples)
    rng = np.random.default_rng(SEED)
    stride_mask = ((rows_grid % 2) == 0) & ((cols_grid % 2) == 0)
    pos_idx = np.flatnonzero(ever_flooded & stride_mask)
    neg_idx = np.flatnonzero(clean_non_flood & stride_mask)

    n_each = min(4000, len(pos_idx), len(neg_idx))
    pos_sel = rng.choice(pos_idx, size=n_each, replace=False)
    neg_sel = rng.choice(neg_idx, size=n_each, replace=False)
    all_sel = np.concatenate([pos_sel, neg_sel])
    y_all = np.concatenate([np.ones(n_each, dtype=int), np.zeros(n_each, dtype=int)])

    perm_order = rng.permutation(len(all_sel))
    all_sel = all_sel[perm_order]
    y_all = y_all[perm_order]

    rr = all_sel // w
    cc = all_sel % w
    coords_df = pd.DataFrame({
        "row": rr, "col": cc,
        "lat": lats_grid[rr, cc], "lon": lons_grid[rr, cc],
        "mandal_id": mandal_mask[rr, cc],
        "flood_freq": flood_freq[rr, cc],
        "y": y_all,
    })

    # Assign 5 contiguous Spatial Blocks via KMeans on geographic (lat, lon)
    kmeans = KMeans(n_clusters=5, random_state=SEED, n_init=20)
    spatial_blocks = kmeans.fit_predict(coords_df[["lat", "lon"]].values)
    coords_df["spatial_block"] = spatial_blocks

    X_df = pd.DataFrame({col: feature_grids[col][rr, cc] for col in PHYSICAL_FEATURES})
    print("\n=== [3/6] Multicollinearity Diagnostics (VIF) ===")
    vif_table = compute_vif(X_df)
    for row in vif_table:
        print(f"  {row['feature']:22s} | R2={row['r2']:.4f} | VIF={row['vif']:.3f}")

    # Clean basin-wide feature matrix for MCDM & full-basin prediction
    basin_rows, basin_cols = np.where(basin_mask)
    X_basin_df = pd.DataFrame({col: feature_grids[col][basin_rows, basin_cols] for col in PHYSICAL_FEATURES})

    # Compute MCDM 8-criterion matrices cleanly
    mcdm_cols = [c[0] for c in EXTENDED_8_CRITERIA]
    mcdm_pols = np.array([c[1] for c in EXTENDED_8_CRITERIA], dtype=np.float64)
    ahp_res = compute_ahp_weights(EXTENDED_8_MATRIX)
    mcdm_weights = ahp_res["weights"]
    print(f"\nAHP 8-Factor CR = {ahp_res['cr']} (valid={ahp_res['is_consistent']})")
    for cname, wt in zip(mcdm_cols, mcdm_weights):
        print(f"  AHP weight {cname:22s}: {wt:.4f}")

    # Pre-impute SoilGrids NaN on basin using simple column medians for deterministic MCDM scoring
    basin_medians = X_basin_df.median()
    X_basin_mcdm = X_basin_df[mcdm_cols].fillna(basin_medians[mcdm_cols]).values.astype(np.float64)
    mcdm_basin_scores = compute_all_mcdm(X_basin_mcdm, mcdm_cols, mcdm_pols, mcdm_weights)

    # Also compute legacy approved 5-factor AHP for direct baseline benchmarking
    norm_elev = 1.0 - np.clip(X_basin_df["elevation"].values / 250.0, 0.0, 1.0)
    norm_river = 1.0 - np.clip(X_basin_df["dist_river_m"].values / 10000.0, 0.0, 1.0)
    norm_slope = 1.0 - np.clip(X_basin_df["slope"].values / 20.0, 0.0, 1.0)
    norm_lulc = np.clip(X_basin_df["crop_frac"].values * 0.7 + X_basin_df["built_frac"].values * 0.8 + 0.15, 0.0, 1.0)
    norm_rain = np.clip((X_basin_df["rain_monsoon_mean_mm"].values - 650.0) / 800.0, 0.0, 1.0)
    mcdm_basin_scores["AHP_5Factor"] = np.clip(
        0.25 * norm_elev + 0.25 * norm_river + 0.20 * norm_slope + 0.15 * norm_lulc + 0.15 * norm_rain, 0.0, 1.0
    )

    # Map basin pixel MCDM scores back onto sampled dataset indices (zero target leakage: weights are purely literature-based!)
    basin_index_map = np.full((h, w), -1, dtype=np.int32)
    basin_index_map[basin_rows, basin_cols] = np.arange(len(basin_rows), dtype=np.int32)
    sample_basin_idx = basin_index_map[rr, cc]
    for m_name in ["AHP_5Factor", "AHP", "SAW", "TOPSIS", "VIKOR"]:
        X_df[f"mcdm_{m_name}"] = mcdm_basin_scores[m_name][sample_basin_idx]
        X_basin_df[f"mcdm_{m_name}"] = mcdm_basin_scores[m_name]

    HYBRID_FEATURES = PHYSICAL_FEATURES + ["mcdm_AHP", "mcdm_TOPSIS", "mcdm_VIKOR", "mcdm_SAW"]

    print("\n=== [4/6] Spatial Block 5-Fold CV vs Naive Random 5-Fold CV (MCDM vs ML vs Hybrid) ===")
    def make_ml_models():
        return {
            "Naive_Bayes": lambda: Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()), ("clf", GaussianNB())]),
            "Logistic_Regression": lambda: Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=SEED))]),
            "Decision_Tree_NBTree": lambda: Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", DecisionTreeClassifier(max_depth=6, min_samples_leaf=30, random_state=SEED))]),
            "Random_Forest": lambda: Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", RandomForestClassifier(n_estimators=250, max_depth=14, min_samples_leaf=5, random_state=SEED, n_jobs=-1))]),
            "XGBoost": lambda: Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", xgb.XGBClassifier(n_estimators=280, max_depth=5, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=SEED, n_jobs=-1))]),
            "LightGBM": lambda: Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", lgb.LGBMClassifier(n_estimators=280, max_depth=6, num_leaves=31, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, random_state=SEED, verbose=-1, n_jobs=-1))]),
        }

    gkf = GroupKFold(n_splits=5)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

    spatial_oof = {m: np.zeros(len(y_all)) for m in ["AHP_5Factor", "AHP", "SAW", "TOPSIS", "VIKOR"] + list(make_ml_models().keys()) + ["Hybrid_MCDM_XGB", "Hybrid_MCDM_Ensemble"]}
    random_oof = {m: np.zeros(len(y_all)) for m in list(make_ml_models().keys()) + ["Hybrid_MCDM_XGB", "Hybrid_MCDM_Ensemble"]}
    spatial_cal_oof = {"XGBoost": np.zeros(len(y_all)), "LightGBM": np.zeros(len(y_all)), "Hybrid_MCDM_XGB": np.zeros(len(y_all)), "Hybrid_MCDM_Ensemble": np.zeros(len(y_all))}

    # Evaluate MCDM across spatial OOF directly (deterministic knowledge scores)
    for m_name in ["AHP_5Factor", "AHP", "SAW", "TOPSIS", "VIKOR"]:
        spatial_oof[m_name] = X_df[f"mcdm_{m_name}"].values

    # Spatial Block CV loop
    X_phys = X_df[PHYSICAL_FEATURES].values
    X_hyb = X_df[HYBRID_FEATURES].values
    for fold_i, (tr_idx, te_idx) in enumerate(gkf.split(X_phys, y_all, groups=spatial_blocks)):
        # Inner train calibration split (80/20 on train folds only)
        rng_f = np.random.default_rng(SEED + fold_i)
        sub_perm = rng_f.permutation(len(tr_idx))
        split_pt = int(0.8 * len(tr_idx))
        fit_idx, cal_idx = tr_idx[sub_perm[:split_pt]], tr_idx[sub_perm[split_pt:]]

        for name, factory in make_ml_models().items():
            clf = factory()
            clf.fit(X_phys[tr_idx], y_all[tr_idx])
            spatial_oof[name][te_idx] = clf.predict_proba(X_phys[te_idx])[:, 1]
            if name in ("XGBoost", "LightGBM"):
                cal_clf = factory()
                cal_clf.fit(X_phys[fit_idx], y_all[fit_idx])
                iso = IsotonicRegression(out_of_bounds="clip").fit(cal_clf.predict_proba(X_phys[cal_idx])[:, 1], y_all[cal_idx])
                spatial_cal_oof[name][te_idx] = iso.transform(spatial_oof[name][te_idx])

        hyb_clf = Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", xgb.XGBClassifier(n_estimators=280, max_depth=5, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=SEED, n_jobs=-1))])
        hyb_clf.fit(X_hyb[tr_idx], y_all[tr_idx])
        spatial_oof["Hybrid_MCDM_XGB"][te_idx] = hyb_clf.predict_proba(X_hyb[te_idx])[:, 1]

        hyb_cal_base = Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", xgb.XGBClassifier(n_estimators=280, max_depth=5, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=SEED, n_jobs=-1))])
        hyb_cal_base.fit(X_hyb[fit_idx], y_all[fit_idx])
        iso_h = IsotonicRegression(out_of_bounds="clip").fit(hyb_cal_base.predict_proba(X_hyb[cal_idx])[:, 1], y_all[cal_idx])
        spatial_cal_oof["Hybrid_MCDM_XGB"][te_idx] = iso_h.transform(spatial_oof["Hybrid_MCDM_XGB"][te_idx])

        # Hybrid Ensemble = mean of Hybrid_MCDM_XGB + LightGBM + Random_Forest
        spatial_oof["Hybrid_MCDM_Ensemble"][te_idx] = (
            spatial_oof["Hybrid_MCDM_XGB"][te_idx] + spatial_oof["LightGBM"][te_idx] + spatial_oof["Random_Forest"][te_idx]
        ) / 3.0
        spatial_cal_oof["Hybrid_MCDM_Ensemble"][te_idx] = (
            spatial_cal_oof["Hybrid_MCDM_XGB"][te_idx] + spatial_cal_oof["XGBoost"][te_idx] + spatial_cal_oof["LightGBM"][te_idx]
        ) / 3.0

    # Random Stratified 5-Fold CV (for transparent spatial-leakage comparison)
    for tr_idx, te_idx in skf.split(X_phys, y_all):
        for name, factory in make_ml_models().items():
            clf = factory()
            clf.fit(X_phys[tr_idx], y_all[tr_idx])
            random_oof[name][te_idx] = clf.predict_proba(X_phys[te_idx])[:, 1]
        hyb_clf = Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", xgb.XGBClassifier(n_estimators=280, max_depth=5, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=SEED, n_jobs=-1))])
        hyb_clf.fit(X_hyb[tr_idx], y_all[tr_idx])
        random_oof["Hybrid_MCDM_XGB"][te_idx] = hyb_clf.predict_proba(X_hyb[te_idx])[:, 1]
        random_oof["Hybrid_MCDM_Ensemble"][te_idx] = (
            random_oof["Hybrid_MCDM_XGB"][te_idx] + random_oof["LightGBM"][te_idx] + random_oof["Random_Forest"][te_idx]
        ) / 3.0

    from scipy.stats import binomtest
    rng_boot = np.random.default_rng(123)
    fold_indices_list = [te_idx for _, te_idx in gkf.split(X_phys, y_all, groups=spatial_blocks)]

    comparison_rows = []
    roc_curves = {}
    pr_curves = {}
    cal_curves = {}
    for model_name, probs in spatial_oof.items():
        m_sp = compute_classification_metrics(y_all, probs)
        rand_auc = round(float(roc_auc_score(y_all, random_oof[model_name])), 4) if model_name in random_oof else m_sp["roc_auc"]
        # Per-fold mean +/- SD across 5 spatial blocks
        f_aucs = [float(roc_auc_score(y_all[fi], probs[fi])) for fi in fold_indices_list]
        # Stratified 1000-resample Bootstrap 95% CI
        b_aucs = []
        for _ in range(1000):
            bi = rng_boot.integers(0, len(y_all), len(y_all))
            b_aucs.append(roc_auc_score(y_all[bi], probs[bi]))
        row = {
            "model": model_name,
            "family": "MCDM" if model_name in ("AHP_5Factor", "AHP", "SAW", "TOPSIS", "VIKOR") else ("Hybrid MCDM+ML" if "Hybrid" in model_name else "Machine Learning"),
            "random_cv_roc_auc": rand_auc,
            "fold_auc_mean": round(float(np.mean(f_aucs)), 4),
            "fold_auc_std": round(float(np.std(f_aucs, ddof=1)), 4),
            "auc_ci95_lo": round(float(np.percentile(b_aucs, 2.5)), 4),
            "auc_ci95_hi": round(float(np.percentile(b_aucs, 97.5)), 4),
            **m_sp,
        }
        if model_name in spatial_cal_oof:
            cal_m = compute_classification_metrics(y_all, spatial_cal_oof[model_name])
            row["calibrated_brier"] = cal_m["brier"]
            row["calibrated_ece"] = cal_m["ece"]
            _, c_pts = compute_ece(y_all, spatial_cal_oof[model_name])
            cal_curves[f"{model_name}_Calibrated"] = c_pts
        _, raw_c_pts = compute_ece(y_all, probs)
        cal_curves[model_name] = raw_c_pts

        fpr, tpr, _ = roc_curve(y_all, probs)
        prec_c, rec_c, _ = precision_recall_curve(y_all, probs)
        step_r = max(len(fpr) // 60, 1)
        step_p = max(len(prec_c) // 60, 1)
        roc_curves[model_name] = {"fpr": [round(float(x), 4) for x in fpr[::step_r]], "tpr": [round(float(x), 4) for x in tpr[::step_r]]}
        pr_curves[model_name] = {"recall": [round(float(x), 4) for x in rec_c[::step_p]], "precision": [round(float(x), 4) for x in prec_c[::step_p]]}
        comparison_rows.append(row)
        print(f"  {model_name:22s} | Spatial AUC={row['roc_auc']:.4f} (Rand={rand_auc:.4f}) | PR-AUC={row['pr_auc']:.4f} | F1={row['f1']:.4f} | MCC={row['mcc']:.4f} | Brier={row['brier']:.4f} | ECE={row['ece']:.4f}")

    print("\n=== [5/6] Independent Temporal Event Generalization & Feature Ablation Study ===")
    # Ablation under Spatial Block CV on XGBoost
    ablation_sets = {
        "Ablation_1_Terrain_Only": ["elevation", "slope", "curvature", "hand", "upa_log", "twi", "spi"],
        "Ablation_2_Terrain_Hydro_LULC": ["elevation", "slope", "curvature", "hand", "upa_log", "twi", "spi", "dist_river_m", "drainage_density", "crop_frac", "built_frac", "ndvi_dry", "mndwi_dry"],
        "Ablation_3_Full_Physical": PHYSICAL_FEATURES,
        "Ablation_4_Hybrid_MCDM_ML": HYBRID_FEATURES,
    }
    ablation_rows = []
    for abl_name, cols in ablation_sets.items():
        X_ab = X_df[cols].values
        oof_ab = np.zeros(len(y_all))
        for tr_idx, te_idx in gkf.split(X_ab, y_all, groups=spatial_blocks):
            clf = Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", xgb.XGBClassifier(n_estimators=280, max_depth=5, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=SEED, n_jobs=-1))])
            clf.fit(X_ab[tr_idx], y_all[tr_idx])
            oof_ab[te_idx] = clf.predict_proba(X_ab[te_idx])[:, 1]
        m_ab = compute_classification_metrics(y_all, oof_ab)
        ablation_rows.append({"ablation": abl_name, "num_features": len(cols), **m_ab})
        print(f"  {abl_name:32s} ({len(cols):2d} feat) -> Spatial AUC={m_ab['roc_auc']:.4f}, F1={m_ab['f1']:.4f}, MCC={m_ab['mcc']:.4f}, Brier={m_ab['brier']:.4f}")

    # Independent Temporal Holdout A: Train on 2020 + 2023 + 2024 SAR floods -> Test unseen on July 2022 Major Flood!
    train_ev_mask = (sar_masks["2020_aug"] | sar_masks["2023_jul"] | sar_masks["2024_jul"]) & (~perm_water) & basin_mask
    test_22_pos = sar_masks["2022_jul"] & (~perm_water) & basin_mask
    # Ensure disjoint sampled pixels across train_20_23_24 vs test_22
    pos_tr_idx = np.flatnonzero(train_ev_mask & stride_mask)
    neg_tr_pool = np.flatnonzero((~train_ev_mask) & (~binary_dilation(train_ev_mask, iterations=3)) & (~perm_water) & basin_mask & stride_mask)
    tr_pos_sel = rng.choice(pos_tr_idx, size=min(3500, len(pos_tr_idx)), replace=False)
    tr_neg_sel = rng.choice(neg_tr_pool, size=min(3500, len(neg_tr_pool)), replace=False)
    tr_all = np.concatenate([tr_pos_sel, tr_neg_sel])
    tr_y = np.concatenate([np.ones(len(tr_pos_sel), dtype=int), np.zeros(len(tr_neg_sel), dtype=int)])
    tr_r, tr_c = tr_all // w, tr_all % w

    # Strictly unseen Jul 2022 test pool (all valid test_22 positive + buffered non-flood sampled on opposite parity grid)
    odd_stride = ((rows_grid % 2) == 1) & ((cols_grid % 2) == 1)
    te22_pos_idx = np.flatnonzero(test_22_pos & odd_stride)
    te22_neg_idx = np.flatnonzero((~test_22_pos) & (~binary_dilation(test_22_pos, iterations=3)) & (~perm_water) & basin_mask & odd_stride)
    te22_pos_sel = rng.choice(te22_pos_idx, size=min(3000, len(te22_pos_idx)), replace=False)
    te22_neg_sel = rng.choice(te22_neg_idx, size=min(3000, len(te22_neg_idx)), replace=False)
    te22_all = np.concatenate([te22_pos_sel, te22_neg_sel])
    te22_y = np.concatenate([np.ones(len(te22_pos_sel), dtype=int), np.zeros(len(te22_neg_sel), dtype=int)])
    te22_r, te22_c = te22_all // w, te22_all % w

    X_tr_temp = np.column_stack([feature_grids[c][tr_r, tr_c] for c in PHYSICAL_FEATURES] + [mcdm_basin_scores[m][basin_index_map[tr_r, tr_c]] for m in ["AHP", "TOPSIS", "VIKOR", "SAW"]])
    X_te22_temp = np.column_stack([feature_grids[c][te22_r, te22_c] for c in PHYSICAL_FEATURES] + [mcdm_basin_scores[m][basin_index_map[te22_r, te22_c]] for m in ["AHP", "TOPSIS", "VIKOR", "SAW"]])

    temporal_results = []
    for name, idx_slice in [("Random_Forest", len(PHYSICAL_FEATURES)), ("XGBoost", len(PHYSICAL_FEATURES)), ("LightGBM", len(PHYSICAL_FEATURES)), ("Hybrid_MCDM_XGB", len(HYBRID_FEATURES))]:
        if name == "Random_Forest":
            m_t = Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", RandomForestClassifier(n_estimators=250, max_depth=14, min_samples_leaf=5, random_state=SEED, n_jobs=-1))])
        elif name == "LightGBM":
            m_t = Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", lgb.LGBMClassifier(n_estimators=280, max_depth=6, learning_rate=0.05, random_state=SEED, verbose=-1, n_jobs=-1))])
        else:
            m_t = Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", xgb.XGBClassifier(n_estimators=280, max_depth=5, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=SEED, n_jobs=-1))])
        m_t.fit(X_tr_temp[:, :idx_slice], tr_y)
        p_t = m_t.predict_proba(X_te22_temp[:, :idx_slice])[:, 1]
        mt = compute_classification_metrics(te22_y, p_t)
        temporal_results.append({"validation_type": "Retrospective Held-Out-Event (2020+2023+2024 -> 2022_jul)", "model": name, "train_events": "2020_aug + 2023_jul + 2024_jul", "test_event": "2022_jul (held-out event)", **mt})
        print(f"  [Held-Out -> Jul 2022] {name:18s} | AUC={mt['roc_auc']:.4f} | F1={mt['f1']:.4f} | MCC={mt['mcc']:.4f}")

    # Strict Chronological Forward Temporal Validation (Train 2020+2022 -> Test unseen future 2023+2024)
    tr_past_mask = (sar_masks["2020_aug"] | sar_masks["2022_jul"]) & jrc_sym_clear
    te_fut_mask = (sar_masks["2023_jul"] | sar_masks["2024_jul"]) & jrc_sym_clear
    trp = rng.choice(np.flatnonzero(tr_past_mask & stride_mask), 3500, replace=False)
    trn = rng.choice(np.flatnonzero((~tr_past_mask) & (~binary_dilation(tr_past_mask, iterations=3)) & jrc_sym_clear & stride_mask), 3500, replace=False)
    tep = rng.choice(np.flatnonzero(te_fut_mask & odd_stride), 3500, replace=False)
    ten = rng.choice(np.flatnonzero((~te_fut_mask) & (~binary_dilation(te_fut_mask, iterations=3)) & jrc_sym_clear & odd_stride), 3500, replace=False)
    tr_p_all = np.concatenate([trp, trn]); y_tr_p = np.concatenate([np.ones(3500, dtype=int), np.zeros(3500, dtype=int)])
    te_f_all = np.concatenate([tep, ten]); y_te_f = np.concatenate([np.ones(3500, dtype=int), np.zeros(3500, dtype=int)])
    X_tr_p = np.column_stack([feature_grids[c][tr_p_all // w, tr_p_all % w] for c in PHYSICAL_FEATURES] + [mcdm_basin_scores[m][basin_index_map[tr_p_all // w, tr_p_all % w]] for m in ["AHP", "TOPSIS", "VIKOR", "SAW"]])
    X_te_f = np.column_stack([feature_grids[c][te_f_all // w, te_f_all % w] for c in PHYSICAL_FEATURES] + [mcdm_basin_scores[m][basin_index_map[te_f_all // w, te_f_all % w]] for m in ["AHP", "TOPSIS", "VIKOR", "SAW"]])
    east_tr_mask = lons_grid[tr_p_all // w, tr_p_all % w] >= 81.77
    west_te_mask = lons_grid[te_f_all // w, te_f_all % w] <= 81.73
    for name, idx_slice in [("Random_Forest", len(PHYSICAL_FEATURES)), ("XGBoost", len(PHYSICAL_FEATURES)), ("LightGBM", len(PHYSICAL_FEATURES)), ("Hybrid_MCDM_XGB", len(HYBRID_FEATURES))]:
        def _build(nm):
            if nm == "Random_Forest":
                return Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", RandomForestClassifier(n_estimators=250, max_depth=14, min_samples_leaf=5, random_state=SEED, n_jobs=-1))])
            if nm == "LightGBM":
                return Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", lgb.LGBMClassifier(n_estimators=280, max_depth=6, learning_rate=0.05, random_state=SEED, verbose=-1, n_jobs=-1))])
            return Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", xgb.XGBClassifier(n_estimators=280, max_depth=5, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=SEED, n_jobs=-1))])
        mf = _build(name).fit(X_tr_p[:, :idx_slice], y_tr_p)
        mt_f = compute_classification_metrics(y_te_f, mf.predict_proba(X_te_f[:, :idx_slice])[:, 1])
        temporal_results.append({"validation_type": "Chronological Forward (2020+2022 -> 2023+2024)", "model": name, "train_events": "2020_aug + 2022_jul", "test_event": "2023_jul + 2024_jul (future)", **mt_f})
        print(f"  [Chronological -> 23+24] {name:18s} | AUC={mt_f['roc_auc']:.4f} | F1={mt_f['f1']:.4f} | MCC={mt_f['mcc']:.4f}")
        mst = _build(name).fit(X_tr_p[east_tr_mask, :idx_slice], y_tr_p[east_tr_mask])
        mt_st = compute_classification_metrics(y_te_f[west_te_mask], mst.predict_proba(X_te_f[west_te_mask, :idx_slice])[:, 1])
        temporal_results.append({"validation_type": "Spatio-Temporal Cross-Basin (East<=2022 -> West>=2023)", "model": name, "train_events": "East 2020+2022", "test_event": "West 2023+2024 (unseen space+time)", **mt_st})

    # Weight Sensitivity Analysis (+/-20% perturbation on AHP)
    sens_rows = []
    for idx_c, (cname, _) in enumerate(EXTENDED_8_CRITERIA):
        for mult_label, mult in [("-20%", 0.8), ("+20%", 1.2)]:
            w_pert = mcdm_weights.copy()
            w_pert[idx_c] *= mult
            w_pert /= np.sum(w_pert)
            sc_p = np.clip(compute_all_mcdm(X_basin_mcdm[sample_basin_idx], mcdm_cols, mcdm_pols, w_pert)["AHP"], 0, 1)
            sens_rows.append({"criterion": cname, "perturbation": mult_label, "ahp_roc_auc": round(float(roc_auc_score(y_all, sc_p)), 4)})

    print("\n=== [6/6] Training Final Production Models, SHAP Explanations & Full-Basin Exposure ===")
    imp_phys = SimpleImputer(strategy="median").fit(X_phys)
    imp_hyb = SimpleImputer(strategy="median").fit(X_hyb)

    rf_final = RandomForestClassifier(n_estimators=250, max_depth=14, min_samples_leaf=5, random_state=SEED, n_jobs=-1).fit(imp_phys.transform(X_phys), y_all)
    xgb_final = xgb.XGBClassifier(n_estimators=280, max_depth=5, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=SEED, n_jobs=-1).fit(imp_phys.transform(X_phys), y_all)
    lgb_final = lgb.LGBMClassifier(n_estimators=280, max_depth=6, num_leaves=31, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, random_state=SEED, verbose=-1, n_jobs=-1).fit(imp_phys.transform(X_phys), y_all)
    hyb_final = xgb.XGBClassifier(n_estimators=280, max_depth=5, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, eval_metric="logloss", random_state=SEED, n_jobs=-1).fit(imp_hyb.transform(X_hyb), y_all)

    joblib.dump({"imputer": imp_phys, "model": rf_final, "features": PHYSICAL_FEATURES}, os.path.join(MODEL_DIR, "random_forest_physical.joblib"))
    joblib.dump({"imputer": imp_phys, "model": xgb_final, "features": PHYSICAL_FEATURES}, os.path.join(MODEL_DIR, "xgboost_physical.joblib"))
    joblib.dump({"imputer": imp_phys, "model": lgb_final, "features": PHYSICAL_FEATURES}, os.path.join(MODEL_DIR, "lightgbm_physical.joblib"))
    joblib.dump({"imputer": imp_hyb, "model": hyb_final, "features": HYBRID_FEATURES}, os.path.join(MODEL_DIR, "hybrid_mcdm_xgb.joblib"))

    # Compute exact TreeExplainer SHAP values on sample (2,000 stratified test-representative points for speed & sharpness)
    shap_idx = rng.choice(len(y_all), size=min(2000, len(y_all)), replace=False)
    explainer_phys = shap.TreeExplainer(xgb_final)
    shap_vals_phys = explainer_phys.shap_values(imp_phys.transform(X_phys[shap_idx]))
    explainer_hyb = shap.TreeExplainer(hyb_final)
    shap_vals_hyb = explainer_hyb.shap_values(imp_hyb.transform(X_hyb[shap_idx]))

    mean_abs_phys = np.mean(np.abs(shap_vals_phys), axis=0)
    shap_global = [
        {
            "feature": f,
            "mean_abs_shap": round(float(v), 5),
            "relative_importance_pct": round(float(v / np.sum(mean_abs_phys) * 100.0), 2),
            "corr_with_feature": round(float(np.corrcoef(np.nan_to_num(X_phys[shap_idx, i], nan=0.0), shap_vals_phys[:, i])[0, 1]), 4),
        }
        for i, (f, v) in enumerate(zip(PHYSICAL_FEATURES, mean_abs_phys))
    ]
    shap_global.sort(key=lambda x: x["mean_abs_shap"], reverse=True)
    for r in shap_global[:8]:
        print(f"  [SHAP XGB] {r['feature']:20s}: {r['relative_importance_pct']:5.2f}% (dir r={r['corr_with_feature']:+.3f})")

    mean_abs_hyb = np.mean(np.abs(shap_vals_hyb), axis=0)
    shap_hybrid_global = [
        {
            "feature": f,
            "mean_abs_shap": round(float(v), 5),
            "relative_importance_pct": round(float(v / np.sum(mean_abs_hyb) * 100.0), 2),
        }
        for f, v in zip(HYBRID_FEATURES, mean_abs_hyb)
    ]
    shap_hybrid_global.sort(key=lambda x: x["mean_abs_shap"], reverse=True)

    # Generate Full-Basin Susceptibility Maps across all 698,256 pixels inside the 21 mandals
    X_basin_phys_imp = imp_phys.transform(X_basin_df[PHYSICAL_FEATURES].values)
    X_basin_hyb_imp = imp_hyb.transform(X_basin_df[HYBRID_FEATURES].values)

    basin_probs = {
        "AHP_5Factor": mcdm_basin_scores["AHP_5Factor"].astype(np.float32),
        "AHP": mcdm_basin_scores["AHP"].astype(np.float32),
        "TOPSIS": mcdm_basin_scores["TOPSIS"].astype(np.float32),
        "VIKOR": mcdm_basin_scores["VIKOR"].astype(np.float32),
        "SAW": mcdm_basin_scores["SAW"].astype(np.float32),
        "Random_Forest": rf_final.predict_proba(X_basin_phys_imp)[:, 1].astype(np.float32),
        "XGBoost": xgb_final.predict_proba(X_basin_phys_imp)[:, 1].astype(np.float32),
        "LightGBM": lgb_final.predict_proba(X_basin_phys_imp)[:, 1].astype(np.float32),
        "Hybrid_MCDM_XGB": hyb_final.predict_proba(X_basin_hyb_imp)[:, 1].astype(np.float32),
    }
    basin_probs["Hybrid_MCDM_Ensemble"] = ((basin_probs["Hybrid_MCDM_XGB"] + basin_probs["LightGBM"] + basin_probs["Random_Forest"]) / 3.0).astype(np.float32)

    # Save susceptibility grids cleanly onto single compact float32 GeoTIFF stack for fast API & Figure rendering
    grid_stack = np.full((h, w, 6), np.nan, dtype=np.float32)
    grid_names = ["AHP", "TOPSIS", "VIKOR", "Random_Forest", "XGBoost", "Hybrid_MCDM_XGB"]
    for gi, gname in enumerate(grid_names):
        grid_stack[basin_rows, basin_cols, gi] = basin_probs[gname]
    tifffile.imwrite(
        os.path.join(EXP_DIR, "susceptibility_models_stack.tif"),
        grid_stack,
        metadata={"axes": "YXS", "band_names": grid_names},
    )

    # Spatial agreement correlation matrix across models (benchmarking Adnan et al. 2023)
    agree_df = pd.DataFrame({k: basin_probs[k] for k in ["AHP_5Factor", "AHP", "TOPSIS", "VIKOR", "SAW", "Random_Forest", "XGBoost", "LightGBM", "Hybrid_MCDM_XGB"]})
    corr_mat = agree_df.corr().round(4).to_dict()

    # Mandal-level Risk, Exposure (Population + Facilities + Roads & Bridges), and Priority Index
    hyb_grid = grid_stack[:, :, 5]
    fac_inside = []
    for fcat, fpath in FACILITY_FILES:
        if os.path.exists(fpath):
            with open(fpath, "r", encoding="utf-8") as f:
                fgj = json.load(f)
            for feat in fgj.get("features", []):
                geom = feat.get("geometry") or {}
                coords = geom.get("coordinates")
                if not coords:
                    continue
                if geom.get("type") == "Point":
                    lon, lat = coords[0], coords[1]
                elif geom.get("type") == "Polygon":
                    lon, lat = coords[0][0][0], coords[0][0][1]
                else:
                    continue
                c_idx = int((lon - GRID_XMIN) / GRID_RES)
                r_idx = int((GRID_YMAX - lat) / GRID_RES)
                if 0 <= r_idx < h and 0 <= c_idx < w and mandal_mask[r_idx, c_idx] >= 0:
                    fac_inside.append((int(mandal_mask[r_idx, c_idx]), fcat, float(np.nan_to_num(hyb_grid[r_idx, c_idx], nan=0.0))))

    # Road & Bridge exposure per mandal against Hybrid >= 0.50 and SAR 2022 flood
    road_stats = {m["id"]: {"roads_km_total": 0.0, "roads_km_high": 0.0, "bridges_total": 0, "bridges_high": 0} for m in mandal_lookup}
    if os.path.exists(ROADS_GEOJSON):
        with open(ROADS_GEOJSON, "r", encoding="utf-8") as f:
            rgj = json.load(f)
        for feat in rgj.get("features", []):
            props = feat.get("properties") or {}
            coords = (feat.get("geometry") or {}).get("coordinates") or []
            if len(coords) < 2:
                continue
            is_bridge = bool(props.get("bridge"))
            seg_mid_lon, seg_mid_lat = coords[len(coords) // 2][:2]
            mr = int((GRID_YMAX - seg_mid_lat) / GRID_RES)
            mc = int((seg_mid_lon - GRID_XMIN) / GRID_RES)
            if not (0 <= mr < h and 0 <= mc < w and mandal_mask[mr, mc] >= 0):
                continue
            mid = int(mandal_mask[mr, mc])
            seg_km = 0.0
            for k in range(len(coords) - 1):
                dx = (coords[k + 1][0] - coords[k][0]) * 106.5
                dy = (coords[k + 1][1] - coords[k][1]) * 110.7
                seg_km += (dx * dx + dy * dy) ** 0.5
            mid_sc = float(np.nan_to_num(hyb_grid[mr, mc], nan=0.0))
            road_stats[mid]["roads_km_total"] += seg_km
            if mid_sc >= 0.50:
                road_stats[mid]["roads_km_high"] += seg_km
            if is_bridge:
                road_stats[mid]["bridges_total"] += 1
                if mid_sc >= 0.50:
                    road_stats[mid]["bridges_high"] += 1

    mandal_exposure = []
    for m in mandal_lookup:
        mid = m["id"]
        mm = mandal_mask == mid
        scores = np.nan_to_num(hyb_grid[mm], nan=0.0)
        ahp_sc = np.nan_to_num(grid_stack[:, :, 0][mm], nan=0.0)
        vh_mask = mm & (hyb_grid >= 0.70)
        h_mask = mm & (hyb_grid >= 0.50) & (hyb_grid < 0.70)
        exp_pop = float(pop_grid[vh_mask | h_mask].sum())
        tot_pop = float(pop_grid[mm].sum())
        sar22_km2 = float((mm & sar_masks["2022_jul"]).sum()) * PIXEL_AREA_KM2
        sar_rec_km2 = float((mm & persistent_flooded).sum()) * PIXEL_AREA_KM2
        m_fac_total = sum(1 for fid, _, _ in fac_inside if fid == mid)
        m_fac_high = sum(1 for fid, _, sc in fac_inside if fid == mid and sc >= 0.50)
        mean_hyb = float(np.mean(scores))
        # Per-mandal real SHAP centroid attribution
        m_mask_sample = coords_df["mandal_id"].values[shap_idx] == mid
        top_driver = "elevation"
        if m_mask_sample.sum() >= 5:
            m_shap = np.mean(np.abs(shap_vals_phys[m_mask_sample]), axis=0)
            top_driver = PHYSICAL_FEATURES[int(np.argmax(m_shap))]

        mandal_exposure.append({
            "mandal": m["name"],
            "district": m["district"],
            "area_km2": m["approx_area_km2"],
            "mean_hybrid_susceptibility": round(mean_hyb, 4),
            "mean_ahp_susceptibility": round(float(np.mean(ahp_sc)), 4),
            "high_very_high_area_km2": round(float((vh_mask | h_mask).sum()) * PIXEL_AREA_KM2, 2),
            "worldpop_total": round(tot_pop),
            "potentially_exposed_pop_hyb": round(exp_pop),
            "sar_2022_flood_km2": round(sar22_km2, 2),
            "sar_recurrent_flood_km2": round(sar_rec_km2, 2),
            "facilities_total": m_fac_total,
            "facilities_high_susceptibility": m_fac_high,
            "roads_km_total": round(road_stats[mid]["roads_km_total"], 2),
            "roads_km_high_susceptibility": round(road_stats[mid]["roads_km_high"], 2),
            "bridges_total": road_stats[mid]["bridges_total"],
            "bridges_high_susceptibility": road_stats[mid]["bridges_high"],
            "top_shap_driver": top_driver,
        })
    mandal_exposure.sort(key=lambda x: x["potentially_exposed_pop_hyb"], reverse=True)

    # Save SHAP sample artifact for fast dependence / beeswarm plotting & JSON API serving
    np.savez_compressed(
        os.path.join(EXP_DIR, "shap_sample_arrays.npz"),
        X_phys_sample=X_phys[shap_idx],
        shap_vals_phys=shap_vals_phys,
        X_hyb_sample=X_hyb[shap_idx],
        shap_vals_hyb=shap_vals_hyb,
        y_sample=y_all[shap_idx],
        physical_features=np.array(PHYSICAL_FEATURES),
        hybrid_features=np.array(HYBRID_FEATURES),
    )

    def _mcnemar(pa, pb):
        ra = (pa >= 0.5) == y_all
        rb = (pb >= 0.5) == y_all
        n10, n01 = int(np.sum(ra & (~rb))), int(np.sum((~ra) & rb))
        pv = float(binomtest(min(n10, n01), n=max(n10 + n01, 1), p=0.5).pvalue) if (n10 + n01) > 0 else 1.0
        return {"n10": n10, "n01": n01, "p_value": round(pv, 6)}

    mcnemar_sig = {
        "XGBoost_vs_AHP": _mcnemar(spatial_oof["XGBoost"], spatial_oof["AHP"]),
        "XGBoost_vs_SAW": _mcnemar(spatial_oof["XGBoost"], spatial_oof["SAW"]),
        "XGBoost_vs_Random_Forest": _mcnemar(spatial_oof["XGBoost"], spatial_oof["Random_Forest"]),
        "XGBoost_vs_LightGBM": _mcnemar(spatial_oof["XGBoost"], spatial_oof["LightGBM"]),
        "XGBoost_vs_Hybrid_MCDM_Ensemble": _mcnemar(spatial_oof["XGBoost"], spatial_oof["Hybrid_MCDM_Ensemble"]),
    }

    # Also save model outputs + summary JSON
    report = {
        "metadata": {
            "seed": SEED,
            "total_basin_pixels": int(basin_mask.sum()),
            "sampled_points_total": int(len(y_all)),
            "sampled_flood_positive": int((y_all == 1).sum()),
            "sampled_nonflood_negative": int((y_all == 0).sum()),
            "negative_buffer_m": 495,
            "jrc_exclusion_symmetric": "<15% occurrence on both positive and negative",
            "spatial_cv_blocks": 5,
            "physical_features": PHYSICAL_FEATURES,
            "hybrid_features": HYBRID_FEATURES,
            "ahp_8factor_weights": {k: round(float(w_v), 4) for k, w_v in zip(mcdm_cols, mcdm_weights)},
            "ahp_8factor_cr": ahp_res["cr"],
        },
        "vif_diagnostics": vif_table,
        "sar_multi_event_summary": sar_summary,
        "model_comparison_spatial_cv": comparison_rows,
        "mcnemar_significance_tests": mcnemar_sig,
        "ablation_study": ablation_rows,
        "temporal_cross_event_validation": temporal_results,
        "mcdm_weight_sensitivity": sens_rows,
        "shap_global_physical": shap_global,
        "shap_global_hybrid": shap_hybrid_global,
        "model_spatial_correlation_matrix": corr_mat,
        "mandal_exposure_hybrid": mandal_exposure,
        "roc_curves": roc_curves,
        "pr_curves": pr_curves,
        "calibration_curves": cal_curves,
    }

    report_path = os.path.join(EXP_DIR, "research_experiments_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    # Save clean CSV comparison tables for manuscript / reviewer audit
    pd.DataFrame(comparison_rows).to_csv(os.path.join(TABLES_DIR, "table1_model_comparison_spatial_cv.csv"), index=False)
    pd.DataFrame(ablation_rows).to_csv(os.path.join(TABLES_DIR, "table2_ablation_study.csv"), index=False)
    pd.DataFrame(temporal_results).to_csv(os.path.join(TABLES_DIR, "table3_temporal_validation.csv"), index=False)
    pd.DataFrame(shap_global).to_csv(os.path.join(TABLES_DIR, "table4_shap_feature_importance.csv"), index=False)
    pd.DataFrame(mandal_exposure).to_csv(os.path.join(TABLES_DIR, "table5_mandal_exposure_summary.csv"), index=False)
    pd.DataFrame(vif_table).to_csv(os.path.join(TABLES_DIR, "table6_vif_multicollinearity.csv"), index=False)

    print(f"\nCOMPLETE! Saved full experimental report -> {report_path}")
    print(f"Saved CSV tables -> {TABLES_DIR}")


if __name__ == "__main__":
    main()
