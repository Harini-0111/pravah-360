"""
Generate publication-quality (300 DPI) scientific figures under docs/research/figures/
and crisp Leaflet RGBA PNG map overlays under frontend/overlays/research/
from actual harmonized rasters and experimental outputs.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import shap
import tifffile
from PIL import Image
from shapely.geometry import shape

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RASTER_DIR = os.path.join(BASE_DIR, "data", "research", "rasters")
S1_DIR = os.path.join(RASTER_DIR, "s1_events")
EXP_DIR = os.path.join(BASE_DIR, "data", "research", "experiments")
FIG_DIR = os.path.join(BASE_DIR, "docs", "research", "figures")
OVERLAY_DIR = os.path.join(BASE_DIR, "frontend", "overlays", "research")
MANDALS_GEOJSON = os.path.join(BASE_DIR, "data", "processed", "boundaries", "lower_godavari_mandals.geojson")

XMIN, YMAX, RES = 80.84, 18.02, 0.0015
HEIGHT, WIDTH = 1147, 1187
XMAX = XMIN + WIDTH * RES   # 82.6205
YMIN = YMAX - HEIGHT * RES  # 16.2995
EXTENT = [XMIN, XMAX, YMIN, YMAX]

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 10,
    "axes.titlesize": 11.5,
    "axes.titleweight": "bold",
    "figure.dpi": 300,
    "savefig.dpi": 300,
})


def load_mandal_boundaries():
    with open(MANDALS_GEOJSON, "r", encoding="utf-8") as f:
        return json.load(f)


def plot_mandal_outlines(ax, gj, lw=0.6, color="#1e293b", alpha=0.8):
    for feat in gj["features"]:
        g = feat["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for poly in polys:
            ring = np.array(poly[0])
            ax.plot(ring[:, 0], ring[:, 1], linewidth=lw, color=color, alpha=alpha)


def add_north_and_scale(ax, lon_bar=80.92, lat_bar=16.38, km_len=25):
    deg_len = km_len / 106.5
    ax.plot([lon_bar, lon_bar + deg_len], [lat_bar, lat_bar], color="#0f172a", lw=2.5)
    ax.text(lon_bar + deg_len * 0.5, lat_bar + 0.03, f"{km_len} km", ha="center", va="bottom", fontsize=8.5, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", alpha=0.8, edgecolor="none"))
    ax.annotate("N", xy=(XMAX - 0.12, YMAX - 0.12), xytext=(XMAX - 0.12, YMAX - 0.25),
                ha="center", va="center", fontsize=11, fontweight="bold",
                arrowprops=dict(facecolor="#0f172a", width=3, headwidth=8))


def save_rgba_overlay(arr_rgba: np.ndarray, out_name: str):
    Image.fromarray(arr_rgba, mode="RGBA").save(os.path.join(OVERLAY_DIR, out_name), optimize=True)


def fig1_study_area(th, mandal_mask, gj):
    dem = np.where(mandal_mask >= 0, th[:, :, 0], np.nan)
    fig, ax = plt.subplots(figsize=(7.5, 6.8))
    im = ax.imshow(dem, extent=EXTENT, cmap="terrain", vmin=0, vmax=650, origin="upper")
    plot_mandal_outlines(ax, gj, lw=0.75, color="#0f172a")
    for feat in gj["features"]:
        p = feat["properties"]
        name = p.get("NAME_3")
        cent = shape(feat["geometry"]).centroid
        cx, cy = float(cent.x), float(cent.y)
        ax.text(cx, cy, name, fontsize=6.2, ha="center", va="center", color="#0f172a", fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.1", fc="white", alpha=0.65, lw=0))
    cb = fig.colorbar(im, ax=ax, shrink=0.78, pad=0.02)
    cb.set_label("Elevation (m ASL, Copernicus GLO-30)")
    add_north_and_scale(ax)
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    ax.set_title("Study Area: Lower Godavari Basin (21 Mandals, Andhra Pradesh)")
    ax.set_xlim(XMIN, XMAX); ax.set_ylim(YMIN, YMAX)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig01_study_area_dem.png"), bbox_inches="tight")
    plt.close(fig)


def fig2_methodology_flowchart():
    fig, ax = plt.subplots(figsize=(10.5, 5.4))
    ax.axis("off")
    boxes = [
        (0.03, 0.62, 0.20, 0.30, "#eff6ff", "#1d4ed8", "1. Multi-Source Data\n• Copernicus GLO-30 DEM\n• MERIT Hydro (HAND/UPA)\n• SoilGrids & ESA WorldCover\n• CHIRPS Daily & Pentad\n• S2 SR & HydroRIVERS\n• OSM Roads/Bridges (8,749)"),
        (0.27, 0.62, 0.21, 0.30, "#f0fdf4", "#15803d", "2. Multi-Event S1 SAR\n• Same-Track DESC Trk19/92\n• Events: 2020, 2022, 2023,\n  2024 Jul & Sep\n• JRC Permanent Water Mask\n• 30m Speckle & Backscatter\n• S2 Optical Cross-Check"),
        (0.52, 0.62, 0.21, 0.30, "#fefce8", "#a16207", "3. Anti-Leakage Splits\n• VIF Screening (< 6.0)\n• 495 m Neg Sampling Buffer\n• Random vs. Spatial Block CV\n• Retrospective (22_jul) Test\n• Chronological (20/22->23/24)\n• Cross-Basin (East->West)"),
        (0.77, 0.62, 0.20, 0.30, "#fdf2f8", "#be185d", "4. Comparative Models\n• MCDM: AHP, SAW,\n  TOPSIS, VIKOR\n• ML: NB, LR, DT/NBTree,\n  RF, XGBoost, LightGBM\n• Hybrid MCDM+XGB & Ens.\n• Platt / Reliability Checks"),
        (0.15, 0.14, 0.32, 0.28, "#f5f3ff", "#6d28d9", "5. Explainable AI & Sensitivity\n• TreeExplainer SHAP Global Importance\n• Beeswarm Directional Contributions\n• Local Per-Coordinate & Per-Mandal XAI\n• +/-20% OAT Weight Sensitivity\n• Ablation (Terrain -> Hybrid)"),
        (0.54, 0.14, 0.34, 0.28, "#ecfeff", "#0e7490", "6. Impact & Decision Support\n• Cell-by-Cell WorldPop Exposure\n• OSM Critical Facilities & Road/Bridge Overlay\n• FastAPI + Leaflet Interactive Map\n• Bilingual En/Te Decision Dashboard\n• Validated vs Exploratory Clear Tagging"),
    ]
    for x, y, w, h, fc, ec, txt in boxes:
        rect = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.015", facecolor=fc, edgecolor=ec, lw=1.6)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=8.3, color="#0f172a", linespacing=1.35)
    arrows = [
        ((0.235, 0.77), (0.265, 0.77)),
        ((0.485, 0.77), (0.515, 0.77)),
        ((0.735, 0.77), (0.765, 0.77)),
        ((0.87, 0.61), (0.71, 0.43)),
        ((0.62, 0.61), (0.35, 0.43)),
        ((0.475, 0.28), (0.535, 0.28)),
    ]
    for p0, p1 in arrows:
        ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="->,head_width=0.35,head_length=0.35", lw=1.8, color="#334155"))
    ax.set_title("PRAVAH360 Explainable Multi-Source Flood Intelligence & Comparative Evaluation Pipeline", pad=8)
    fig.savefig(os.path.join(FIG_DIR, "fig02_methodology_flowchart.png"), bbox_inches="tight")
    plt.close(fig)


def fig3_conditioning_factors(th, lsw, rain, hd, s2, mandal_mask, gj):
    panels = [
        (th[:, :, 0], "Elevation (m)", "terrain", 0, 450),
        (th[:, :, 4], "HAND (m)", "YlGnBu_r", 0, 60),
        (th[:, :, 6], "TWI (ln As/tanβ)", "Blues", 5, 18),
        (hd[:, :, 0] / 1000.0, "River Proximity (km)", "viridis_r", 0, 5),
        (lsw[:, :, 2] * 100.0, "Cropland Cover (%)", "YlGn", 0, 100),
        (lsw[:, :, 5], "SoilGrids Clay (%)", "YlOrBr", 22, 35),
        (s2[:, :, 2], "Pre-Monsoon MNDWI", "BrBG", -0.7, 0.5),
        (rain[:, :, 1], "Monsoon Rainfall (mm)", "PuBu", 700, 1400),
    ]
    fig, axes = plt.subplots(2, 4, figsize=(13.5, 6.8))
    for ax, (arr, title, cmap, vmin, vmax) in zip(axes.flat, panels):
        masked = np.where(mandal_mask >= 0, arr, np.nan)
        im = ax.imshow(masked, extent=EXTENT, cmap=cmap, vmin=vmin, vmax=vmax, origin="upper")
        plot_mandal_outlines(ax, gj, lw=0.3, color="#334155", alpha=0.6)
        ax.set_title(title, fontsize=9.5)
        ax.set_xticks([]); ax.set_yticks([])
        fig.colorbar(im, ax=ax, shrink=0.75, pad=0.02)
    fig.suptitle("Flood Conditioning Factors Across Lower Godavari Basin (165 m Harmonized Grid)", fontsize=12.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig03_conditioning_factors.png"), bbox_inches="tight")
    plt.close(fig)


def fig4_multi_event_sar(th, lsw, mandal_mask, gj):
    perm = (lsw[:, :, 8] >= 50) | (lsw[:, :, 4] >= 0.5)
    slope = th[:, :, 1]
    events = [
        ("2020_aug", "Aug 2020 Flood (981.95 km²)", "#2563eb"),
        ("2022_jul", "Jul 2022 Major Flood (1,246.50 km²)", "#dc2626"),
        ("2023_jul", "Jul 2023 Flood (1,425.17 km²)", "#d97706"),
        ("2024_jul", "Jul 2024 Flood (1,864.34 km²)", "#7c3aed"),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(14.5, 4.2))
    freq = np.zeros((HEIGHT, WIDTH), dtype=np.int32)
    for ax, (ev_id, title, hx) in zip(axes, events):
        s1 = tifffile.imread(os.path.join(S1_DIR, f"s1_{ev_id}.tif"))
        vv_pre, vh_pre, vv_post, vh_post, dvv, dvh = [s1[:, :, i] for i in range(6)]
        mask = (mandal_mask >= 0) & (~perm) & (slope < 5.0) & (vh_post <= -19.0) & (vv_post <= -13.0) & ((dvh <= -2.0) | (dvv <= -2.0))
        freq += mask.astype(np.int32)

        # Save transparent PNG overlay for Leaflet map
        r_c, g_c, b_c = int(hx[1:3], 16), int(hx[3:5], 16), int(hx[5:7], 16)
        rgba = np.zeros((HEIGHT, WIDTH, 4), dtype=np.uint8)
        rgba[mask] = [r_c, g_c, b_c, 210]
        rgba[perm & (mandal_mask >= 0)] = [14, 165, 233, 120]
        save_rgba_overlay(rgba, f"sar_{ev_id}.png")

        bg = np.where(mandal_mask >= 0, 0.92, np.nan)
        ax.imshow(bg, extent=EXTENT, cmap="gray", vmin=0, vmax=1, origin="upper")
        ov = np.ma.masked_where(~mask, np.ones_like(mask, dtype=float))
        ax.imshow(ov, extent=EXTENT, cmap=matplotlib.colors.ListedColormap([hx]), origin="upper", alpha=0.88)
        pm = np.ma.masked_where(~(perm & (mandal_mask >= 0)), np.ones_like(perm, dtype=float))
        ax.imshow(pm, extent=EXTENT, cmap=matplotlib.colors.ListedColormap(["#38bdf8"]), origin="upper", alpha=0.6)
        plot_mandal_outlines(ax, gj, lw=0.45, color="#1e293b")
        ax.set_title(title, fontsize=9)
        ax.set_xticks([]); ax.set_yticks([])

    # Recurrent overlay (1-4 times flooded)
    rec_rgba = np.zeros((HEIGHT, WIDTH, 4), dtype=np.uint8)
    colors_freq = {1: (253, 224, 71, 185), 2: (249, 115, 22, 205), 3: (239, 68, 68, 225), 4: (127, 29, 29, 240)}
    for k, col in colors_freq.items():
        rec_rgba[freq == k] = col
    save_rgba_overlay(rec_rgba, "sar_recurrent_frequency.png")

    fig.suptitle("Multi-Event Same-Track Sentinel-1 Descending (Track 19 + Track 92) Flood Inundation (JRC Permanent Water Excluded)", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig04_multi_event_sar_inundation.png"), bbox_inches="tight")
    plt.close(fig)


def fig5_susceptibility_maps(mandal_mask, gj, report):
    stack = tifffile.imread(os.path.join(EXP_DIR, "susceptibility_models_stack.tif"))
    comp = {r["model"]: r["roc_auc"] for r in report["model_comparison_spatial_cv"]}
    # order: ["AHP", "TOPSIS", "VIKOR", "Random_Forest", "XGBoost", "Hybrid_MCDM_XGB"]
    panels = [
        (0, f"AHP (8-Factor MCDM, AUC={comp['AHP']:.3f})"),
        (1, f"TOPSIS (MCDM, AUC={comp['TOPSIS']:.3f})"),
        (2, f"VIKOR (MCDM, AUC={comp['VIKOR']:.3f})"),
        (3, f"Random Forest (Spatial AUC={comp['Random_Forest']:.3f})"),
        (4, f"XGBoost (Spatial AUC={comp['XGBoost']:.3f})"),
        (5, f"Hybrid MCDM+XGB (Spatial AUC={comp['Hybrid_MCDM_XGB']:.3f})"),
    ]
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("flood_risk", ["#16a34a", "#eab308", "#f97316", "#dc2626", "#7f1d1d"])
    fig, axes = plt.subplots(2, 3, figsize=(13, 8.2))
    for ax, (idx, title) in zip(axes.flat, panels):
        arr = np.where(mandal_mask >= 0, stack[:, :, idx], np.nan)
        im = ax.imshow(arr, extent=EXTENT, cmap=cmap, vmin=0, vmax=1, origin="upper")
        plot_mandal_outlines(ax, gj, lw=0.45, color="#0f172a")
        ax.set_title(title, fontsize=10)
        ax.set_xticks([]); ax.set_yticks([])
        fig.colorbar(im, ax=ax, shrink=0.78, pad=0.02)

    # Save crisp RGBA Leaflet overlays for Hybrid_MCDM_XGB and AHP & XGBoost
    for idx, fname in [(5, "hybrid_susceptibility.png"), (4, "xgboost_susceptibility.png"), (0, "ahp_8factor_susceptibility.png")]:
        sc = stack[:, :, idx]
        rgba_flt = cmap(np.clip(np.nan_to_num(sc, nan=0.0), 0.0, 1.0))
        rgba = (rgba_flt * 255).astype(np.uint8)
        rgba[mandal_mask < 0, 3] = 0
        rgba[mandal_mask >= 0, 3] = 200
        save_rgba_overlay(rgba, fname)

    fig.suptitle("Comparative Flood Susceptibility Maps: MCDM vs. Machine Learning vs. Hybrid MCDM+ML", fontsize=12.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig05_susceptibility_comparison_maps.png"), bbox_inches="tight")
    plt.close(fig)


def fig6_roc_pr_calibration(report):
    roc_c = report["roc_curves"]
    pr_c = report["pr_curves"]
    cal_c = report["calibration_curves"]
    palette = {
        "XGBoost": "#dc2626",
        "Hybrid_MCDM_Ensemble": "#7c3aed",
        "Random_Forest": "#2563eb",
        "LightGBM": "#059669",
        "Logistic_Regression": "#0891b2",
        "Decision_Tree_NBTree": "#d97706",
        "Naive_Bayes": "#9333ea",
        "AHP_5Factor": "#475569",
        "SAW": "#64748b",
        "AHP": "#0f172a",
        "TOPSIS": "#94a3b8",
        "VIKOR": "#cbd5e1",
    }
    comp = {r["model"]: r for r in report["model_comparison_spatial_cv"]}

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4))
    for m, col in palette.items():
        if m in roc_c:
            auc_v = comp[m]["roc_auc"]
            axes[0].plot(roc_c[m]["fpr"], roc_c[m]["tpr"], lw=1.8 if "XGB" in m or "Hybrid" in m else 1.2,
                         color=col, linestyle="-" if comp[m]["family"] != "MCDM" else "--",
                         label=f"{m.replace('_', ' ')} ({auc_v:.3f})")
    axes[0].plot([0, 1], [0, 1], "k:", lw=1)
    axes[0].set_title("Spatial Block 5-Fold ROC Curves")
    axes[0].set_xlabel("False Positive Rate"); axes[0].set_ylabel("True Positive Rate")
    axes[0].legend(fontsize=6.5, loc="lower right")
    axes[0].grid(alpha=0.25)

    for m, col in palette.items():
        if m in pr_c:
            ap_v = comp[m]["pr_auc"]
            axes[1].plot(pr_c[m]["recall"], pr_c[m]["precision"], lw=1.6,
                         color=col, linestyle="-" if comp[m]["family"] != "MCDM" else "--",
                         label=f"{m.replace('_', ' ')} ({ap_v:.3f})")
    axes[1].set_title("Precision-Recall Curves (Spatial CV)")
    axes[1].set_xlabel("Recall"); axes[1].set_ylabel("Precision")
    axes[1].legend(fontsize=6.5, loc="lower left")
    axes[1].grid(alpha=0.25)

    axes[2].plot([0, 1], [0, 1], "k--", lw=1.2, label="Perfect Calibration")
    for m in ["XGBoost", "Hybrid_MCDM_Ensemble", "Random_Forest", "AHP"]:
        if m in cal_c:
            pts = cal_c[m]
            axes[2].plot([p["mean_pred"] for p in pts], [p["frac_pos"] for p in pts],
                         "o-", lw=1.6, markersize=4, color=palette.get(m, "#333"),
                         label=f"{m.replace('_', ' ')} (ECE={comp[m]['ece']:.3f})")
    axes[2].set_title("Reliability & Probability Calibration")
    axes[2].set_xlabel("Predicted Probability"); axes[2].set_ylabel("Observed Flood Fraction")
    axes[2].legend(fontsize=7.5, loc="upper left")
    axes[2].grid(alpha=0.25)

    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig06_roc_pr_calibration.png"), bbox_inches="tight")
    plt.close(fig)


def fig7_shap_plots():
    npz = np.load(os.path.join(EXP_DIR, "shap_sample_arrays.npz"), allow_pickle=True)
    X_samp = npz["X_phys_sample"]
    sv = npz["shap_vals_phys"]
    feats = list(npz["physical_features"])

    plt.figure(figsize=(8.2, 5.4))
    shap.summary_plot(sv, X_samp, feature_names=feats, max_display=12, show=False)
    plt.title("SHAP Summary (Beeswarm): Feature Impact on XGBoost Flood Susceptibility", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig07_shap_beeswarm.png"), bbox_inches="tight", dpi=300)
    plt.close()

    plt.figure(figsize=(8.0, 5.0))
    shap.summary_plot(sv, X_samp, feature_names=feats, plot_type="bar", max_display=12, show=False)
    plt.title("Global Mean |SHAP| Importance Ranking Across 16 Physical Factors", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig08_shap_global_bar.png"), bbox_inches="tight", dpi=300)
    plt.close()


def fig9_spatial_vs_temporal_and_confusion(report):
    comp = pd.DataFrame(report["model_comparison_spatial_cv"])
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8))

    x = np.arange(len(comp))
    w = 0.36
    axes[0].bar(x - w/2, comp["random_cv_roc_auc"], width=w, label="Random 5-Fold CV", color="#94a3b8")
    axes[0].bar(x + w/2, comp["roc_auc"], width=w, label="Spatial Block 5-Fold CV", color="#1d4ed8")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([m.replace("_", "\n") for m in comp["model"]], fontsize=7.2, rotation=25, ha="right")
    axes[0].set_ylim(0.7, 1.02)
    axes[0].set_ylabel("ROC-AUC")
    axes[0].set_title("Spatial Leakage Audit: Random CV vs. Spatial Block CV")
    axes[0].legend(fontsize=8.5)
    axes[0].grid(axis="y", alpha=0.25)

    # Confusion Matrix of Hybrid_MCDM_Ensemble
    best = next(r for r in report["model_comparison_spatial_cv"] if r["model"] == "Hybrid_MCDM_Ensemble")
    cm = np.array([[best["tn"], best["fp"]], [best["fn"], best["tp"]]])
    axes[1].imshow(cm, cmap="Blues")
    labels = [["True Neg\n(Non-Flood)", "False Pos"], ["False Neg", "True Pos\n(Flood)"]]
    for i in range(2):
        for j in range(2):
            axes[1].text(j, i, f"{labels[i][j]}\n{cm[i, j]:,}", ha="center", va="center",
                         color="white" if cm[i, j] > cm.max() * 0.5 else "#0f172a", fontweight="bold", fontsize=10)
    axes[1].set_xticks([0, 1]); axes[1].set_xticklabels(["Predicted Non-Flood", "Predicted Flood"])
    axes[1].set_yticks([0, 1]); axes[1].set_yticklabels(["Observed Non-Flood", "Observed Flood"])
    axes[1].set_title(f"Confusion Matrix: Hybrid MCDM Ensemble (MCC={best['mcc']:.3f}, F1={best['f1']:.3f})")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig09_spatial_leakage_and_cm.png"), bbox_inches="tight")
    plt.close(fig)


def fig10_mandal_exposure(report):
    df = pd.DataFrame(report["mandal_exposure_hybrid"]).head(12).iloc[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.2))
    axes[0].barh(df["mandal"], df["potentially_exposed_pop_hyb"] / 1000.0, color="#dc2626", alpha=0.85, label="Exposed Pop (High+VH)")
    axes[0].set_xlabel("Potentially Exposed Population (Thousands, WorldPop)")
    axes[0].set_title("Top 12 Mandals by Hybrid ML+MCDM Exposure")
    axes[0].grid(axis="x", alpha=0.25)

    axes[1].barh(df["mandal"], df["roads_km_high_susceptibility"], color="#2563eb", alpha=0.85, label="High-Risk Roads (km)")
    axes[1].set_xlabel("High-Susceptibility Road Length (km, OSM)")
    axes[1].set_title("Road Corridor Exposure Across Top 12 Mandals")
    axes[1].grid(axis="x", alpha=0.25)

    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig10_mandal_exposure_roads_pop.png"), bbox_inches="tight")
    plt.close(fig)


def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    os.makedirs(OVERLAY_DIR, exist_ok=True)
    gj = load_mandal_boundaries()
    th = tifffile.imread(os.path.join(RASTER_DIR, "terrain_hydro.tif"))
    lsw = tifffile.imread(os.path.join(RASTER_DIR, "landcover_soil_water.tif"))
    rain = tifffile.imread(os.path.join(RASTER_DIR, "rainfall_chirps.tif"))
    hd = tifffile.imread(os.path.join(RASTER_DIR, "hydro_distance.tif"))
    s2 = tifffile.imread(os.path.join(RASTER_DIR, "sentinel2_optical.tif"))
    mandal_mask = tifffile.imread(os.path.join(RASTER_DIR, "mandal_mask.tif"))
    with open(os.path.join(EXP_DIR, "research_experiments_report.json"), "r", encoding="utf-8") as f:
        report = json.load(f)

    fig1_study_area(th, mandal_mask, gj)
    fig2_methodology_flowchart()
    fig3_conditioning_factors(th, lsw, rain, hd, s2, mandal_mask, gj)
    fig4_multi_event_sar(th, lsw, mandal_mask, gj)
    fig5_susceptibility_maps(mandal_mask, gj, report)
    fig6_roc_pr_calibration(report)
    fig7_shap_plots()
    fig9_spatial_vs_temporal_and_confusion(report)
    fig10_mandal_exposure(report)

    # Save Leaflet research overlay bounds metadata
    overlay_meta = {
        "bounds": [[round(YMIN, 4), round(XMIN, 4)], [round(YMAX, 4), round(XMAX, 4)]],
        "overlays": [
            "hybrid_susceptibility.png",
            "xgboost_susceptibility.png",
            "ahp_8factor_susceptibility.png",
            "sar_2020_aug.png",
            "sar_2022_jul.png",
            "sar_2023_jul.png",
            "sar_2024_jul.png",
            "sar_recurrent_frequency.png",
        ],
    }
    with open(os.path.join(OVERLAY_DIR, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(overlay_meta, f, indent=2)

    print(f"Generated 10 300-DPI figures in {FIG_DIR} and Leaflet overlays in {OVERLAY_DIR}")


if __name__ == "__main__":
    main()
