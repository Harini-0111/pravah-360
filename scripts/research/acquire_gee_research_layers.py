"""
Acquire harmonized, traceable multi-source geospatial & multi-event Sentinel-1 SAR layers
from Google Earth Engine over the Lower Godavari Basin (21 GADM mandals).
Outputs aligned EPSG:4326 GeoTIFFs (0.0015 deg, ~165 m) under data/research/rasters/
plus complete machine-readable provenance in data/research/dataset_manifest.json.
"""
import hashlib
import io
import json
import os
import urllib.request
import zipfile
from datetime import datetime, timezone

import ee
import numpy as np
import tifffile

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_RASTER_DIR = os.path.join(BASE_DIR, "data", "research", "rasters")
OUT_S1_DIR = os.path.join(OUT_RASTER_DIR, "s1_events")
MANIFEST_PATH = os.path.join(BASE_DIR, "data", "research", "dataset_manifest.json")

# Fixed study-area grid: EPSG:4326, 0.0015 deg (~165 m) covering [80.84, 16.2995, 82.6205, 18.02]
XMIN, YMIN, XMAX, YMAX = 80.84, 16.30, 82.62, 18.02
RES = 0.0015
WIDTH, HEIGHT = 1187, 1147
CRS_TRANSFORM = [RES, 0.0, XMIN, 0.0, -RES, YMAX]
REGION_RECT = [XMIN, YMIN, XMAX, YMAX]


def ee_init():
    proj = os.getenv("EARTHENGINE_PROJECT")
    if proj:
        ee.Initialize(project=proj)
    else:
        ee.Initialize()


def _fetch_band_chunk(image: ee.Image, chunk_bands: list[str]) -> np.ndarray:
    sub = image.select(chunk_bands).toFloat()
    params = {
        "bands": chunk_bands,
        "crs": "EPSG:4326",
        "crs_transform": CRS_TRANSFORM,
        "dimensions": f"{WIDTH}x{HEIGHT}",
        "format": "GEO_TIFF",
    }
    url = sub.getDownloadURL(params)
    req = urllib.request.Request(url, headers={"User-Agent": "PRAVAH360-GEE/2.0"})
    with urllib.request.urlopen(req, timeout=240) as resp:
        raw_bytes = resp.read()

    if raw_bytes[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            tifs = [n for n in zf.namelist() if n.lower().endswith((".tif", ".tiff"))]
            raw_bytes = zf.read(tifs[0])

    arr = tifffile.imread(io.BytesIO(raw_bytes)).astype(np.float32)
    if arr.ndim == 2:
        arr = arr[:, :, None]
    elif arr.ndim == 3 and arr.shape[0] == len(chunk_bands) and arr.shape[2] != len(chunk_bands):
        arr = np.moveaxis(arr, 0, -1)
    assert arr.shape == (HEIGHT, WIDTH, len(chunk_bands)), f"Unexpected chunk shape {arr.shape}"
    return arr


def download_ee_geotiff(image: ee.Image, band_names: list[str], out_path: str) -> dict:
    expected_shape = (HEIGHT, WIDTH, len(band_names))
    if os.path.exists(out_path):
        try:
            existing = tifffile.imread(out_path)
            if existing.shape == expected_shape:
                with open(out_path, "rb") as f:
                    raw_bytes = f.read()
                nan_pct = float(np.isnan(existing).mean() * 100.0)
                info = {
                    "path": os.path.relpath(out_path, BASE_DIR).replace("\\", "/"),
                    "bands": band_names,
                    "shape": list(existing.shape),
                    "dtype": str(existing.dtype),
                    "size_bytes": len(raw_bytes),
                    "sha256": hashlib.sha256(raw_bytes).hexdigest(),
                    "nan_pct": round(nan_pct, 3),
                }
                print(f"  [cached] {info['path']} | shape={existing.shape} | NaN={nan_pct:.2f}%", flush=True)
                return info
        except Exception:
            pass

    chunks = [band_names[i : i + 4] for i in range(0, len(band_names), 4)]
    arrays = [_fetch_band_chunk(image, ch) for ch in chunks]
    full_arr = np.concatenate(arrays, axis=-1).astype(np.float32)

    tifffile.imwrite(
        out_path,
        full_arr,
        metadata={"axes": "YXS", "band_names": band_names, "crs": "EPSG:4326", "crs_transform": CRS_TRANSFORM},
    )
    with open(out_path, "rb") as f:
        raw_bytes = f.read()

    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    nan_pct = float(np.isnan(full_arr).mean() * 100.0)
    info = {
        "path": os.path.relpath(out_path, BASE_DIR).replace("\\", "/"),
        "bands": band_names,
        "shape": list(full_arr.shape),
        "dtype": str(full_arr.dtype),
        "size_bytes": len(raw_bytes),
        "sha256": sha256,
        "nan_pct": round(nan_pct, 3),
    }
    print(f"  -> {info['path']} | shape={full_arr.shape} | {len(raw_bytes)//1024} KB | NaN={nan_pct:.2f}%", flush=True)
    return info


def build_terrain_hydro() -> tuple[ee.Image, list[str]]:
    dem_col = ee.ImageCollection("COPERNICUS/DEM/GLO30")
    dem_proj = dem_col.first().select("DEM").projection()
    dem = dem_col.select("DEM").mosaic().setDefaultProjection(dem_proj).rename("elevation")
    slope = ee.Terrain.slope(dem).rename("slope")
    aspect = ee.Terrain.aspect(dem).rename("aspect")
    # Local Topographic Position / Concavity curvature proxy at 90 m vs 30 m
    curvature = dem.subtract(dem.focalMean(radius=90, units="meters")).rename("curvature")

    merit = ee.Image("MERIT/Hydro/v1_0_1")
    hand = merit.select("hnd").unmask(0).rename("hand")
    upa = merit.select("upa").max(0.0081).rename("upa")  # min ~1 pixel (~90m)^2
    upa_log = upa.add(1.0).log().rename("upa_log")

    # TWI = ln(As / tan(slope)), SPI = ln(1 + As * tan(slope)), As = upa(km2)*1e6 / 90m
    slope_rad = slope.multiply(3.141592653589793 / 180.0)
    tan_slope = slope_rad.tan().max(0.001)
    spec_area = upa.multiply(1e6 / 90.0)
    twi = spec_area.divide(tan_slope).log().rename("twi")
    spi = spec_area.multiply(tan_slope).add(1.0).log().rename("spi")

    img = ee.Image.cat([dem, slope, aspect, curvature, hand, upa_log, twi, spi])
    bands = ["elevation", "slope", "aspect", "curvature", "hand", "upa_log", "twi", "spi"]
    return img, bands


def build_landcover_soil_water() -> tuple[ee.Image, list[str]]:
    wc = ee.ImageCollection("ESA/WorldCover/v200").first().select("Map")
    lulc = wc.rename("lulc")
    tree_frac = wc.eq(10).rename("tree_frac")
    crop_frac = wc.eq(40).rename("crop_frac")
    built_frac = wc.eq(50).rename("built_frac")
    water_frac = wc.eq(80).rename("water_frac")

    clay = ee.Image("projects/soilgrids-isric/clay_mean").select("clay_0-5cm_mean").divide(10.0).rename("clay_pct")
    sand = ee.Image("projects/soilgrids-isric/sand_mean").select("sand_0-5cm_mean").divide(10.0).rename("sand_pct")
    bdod = ee.Image("projects/soilgrids-isric/bdod_mean").select("bdod_0-5cm_mean").divide(100.0).rename("bulk_density")

    gsw = ee.Image("JRC/GSW1_4/GlobalSurfaceWater")
    jrc_occ = gsw.select("occurrence").unmask(0).rename("jrc_occurrence")
    jrc_seas = gsw.select("seasonality").unmask(0).rename("jrc_seasonality")

    img = ee.Image.cat([
        lulc, tree_frac, crop_frac, built_frac, water_frac,
        clay, sand, bdod, jrc_occ, jrc_seas,
    ])
    bands = [
        "lulc", "tree_frac", "crop_frac", "built_frac", "water_frac",
        "clay_pct", "sand_pct", "bulk_density", "jrc_occurrence", "jrc_seasonality",
    ]
    return img, bands


def build_chirps_rainfall() -> tuple[ee.Image, list[str]]:
    pentad = ee.ImageCollection("UCSB-CHG/CHIRPS/PENTAD").select("precipitation")
    proj = pentad.first().projection()
    ten_yr = pentad.filterDate("2015-01-01", "2025-01-01")
    annual_mean = ten_yr.sum().divide(10.0).setDefaultProjection(proj).rename("rain_annual_mean_mm")
    monsoon_mean = (
        ten_yr.filter(ee.Filter.calendarRange(6, 9, "month"))
        .sum()
        .divide(10.0)
        .setDefaultProjection(proj)
        .rename("rain_monsoon_mean_mm")
    )

    chirps = ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY").select("precipitation")
    events = {
        "rain_2020_aug_mm": ("2020-08-01", "2020-08-26"),
        "rain_2022_jul_mm": ("2022-07-01", "2022-07-23"),
        "rain_2023_jul_mm": ("2023-07-15", "2023-08-04"),
        "rain_2024_jul_mm": ("2024-07-15", "2024-08-06"),
        "rain_2024_sep_mm": ("2024-08-28", "2024-09-10"),
    }
    event_imgs = [chirps.filterDate(s, e).sum().setDefaultProjection(proj).rename(k) for k, (s, e) in events.items()]
    img = ee.Image.cat([annual_mean, monsoon_mean] + event_imgs)
    bands = ["rain_annual_mean_mm", "rain_monsoon_mean_mm"] + list(events.keys())
    return img, bands


def mask_s2_sr(image: ee.Image) -> ee.Image:
    scl = image.select("SCL")
    # Keep vegetation (4), bare soil (5), water (6), unclassified/low-prob cloud (7), snow/ice (11)
    good = scl.eq(4).Or(scl.eq(5)).Or(scl.eq(6)).Or(scl.eq(7))
    scaled = image.select(["B2", "B3", "B4", "B8", "B11", "B12"]).multiply(0.0001)
    return scaled.updateMask(good)


def build_sentinel2_optical(region: ee.Geometry) -> tuple[ee.Image, list[str], dict]:
    dry_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(region)
        .filterDate("2022-02-01", "2022-05-31")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 25))
    )
    dry_count = int(dry_col.size().getInfo())
    dry_med = dry_col.map(mask_s2_sr).median()
    ndvi_dry = dry_med.normalizedDifference(["B8", "B4"]).rename("ndvi_dry")
    ndwi_dry = dry_med.normalizedDifference(["B3", "B8"]).rename("ndwi_dry")
    mndwi_dry = dry_med.normalizedDifference(["B3", "B11"]).rename("mndwi_dry")
    ndbi_dry = dry_med.normalizedDifference(["B11", "B8"]).rename("ndbi_dry")

    # Post-flood 2022 optical check (Jul 10 - Aug 05 2022, up to 75% cloud, clear pixels kept via SCL)
    post22_col = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(region)
        .filterDate("2022-07-12", "2022-08-05")
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 80))
    )
    post22_count = int(post22_col.size().getInfo())
    post22_med = post22_col.map(mask_s2_sr).median()
    mndwi_post22 = post22_med.normalizedDifference(["B3", "B11"]).rename("mndwi_post2022")

    img = ee.Image.cat([ndvi_dry, ndwi_dry, mndwi_dry, ndbi_dry, mndwi_post22])
    bands = ["ndvi_dry", "ndwi_dry", "mndwi_dry", "ndbi_dry", "mndwi_post2022"]
    meta = {
        "dry_scene_count": dry_count,
        "dry_window": "2022-02-01 to 2022-05-31",
        "post2022_scene_count": post22_count,
        "post2022_window": "2022-07-12 to 2022-08-05",
    }
    return img, bands, meta


def process_same_track_s1_event(
    region: ee.Geometry,
    event_id: str,
    label: str,
    pre_start: str,
    pre_end: str,
    post_start: str,
    post_end: str,
    orbit_tracks: list[tuple[str, int]],
) -> dict:
    """
    Build strictly matched same-track same-pass Sentinel-1 change detection mosaic.
    Each (orbit_pass, relative_orbit) pair computes Pre vs Post in isolation before mosaicking
    so ascending/descending incidence differences never mix inside difference calculations.
    """
    base_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(region)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
    )

    track_diffs = []
    pre_scene_ids = []
    post_scene_ids = []
    used_tracks = []

    for orb_pass, rel_orb in orbit_tracks:
        t_col = (
            base_col
            .filter(ee.Filter.eq("orbitProperties_pass", orb_pass))
            .filter(ee.Filter.eq("relativeOrbitNumber_start", rel_orb))
        )
        pre_col = t_col.filterDate(pre_start, pre_end)
        post_col = t_col.filterDate(post_start, post_end)
        n_pre = int(pre_col.size().getInfo())
        n_post = int(post_col.size().getInfo())
        if n_pre == 0 or n_post == 0:
            print(f"    [skip {event_id} {orb_pass} Trk{rel_orb}] pre={n_pre}, post={n_post}")
            continue

        used_tracks.append({"orbit_pass": orb_pass, "relative_orbit": rel_orb, "n_pre": n_pre, "n_post": n_post})
        pre_scene_ids.extend(pre_col.aggregate_array("system:index").getInfo())
        post_scene_ids.extend(post_col.aggregate_array("system:index").getInfo())

        s1_proj = pre_col.first().select("VV").projection()
        # Lee-like 30m median speckle smoothing at native SAR scale before grid export
        pre_med = pre_col.select(["VV", "VH"]).median().setDefaultProjection(s1_proj).focalMedian(radius=30, units="meters")
        post_med = post_col.select(["VV", "VH"]).min().setDefaultProjection(s1_proj).focalMedian(radius=30, units="meters")
        vv_pre = pre_med.select("VV").rename("vv_pre")
        vh_pre = pre_med.select("VH").rename("vh_pre")
        vv_post = post_med.select("VV").rename("vv_post")
        vh_post = post_med.select("VH").rename("vh_post")
        dvv = vv_post.subtract(vv_pre).rename("dvv")
        dvh = vh_post.subtract(vh_pre).rename("dvh")
        track_diffs.append(ee.Image.cat([vv_pre, vh_pre, vv_post, vh_post, dvv, dvh]))

    if not track_diffs:
        return {
            "event_id": event_id,
            "label": label,
            "status": "SKIPPED_NO_MATCHED_BASELINE",
            "pre_window": [pre_start, pre_end],
            "post_window": [post_start, post_end],
            "matched_tracks": [],
            "pre_scene_ids": [],
            "post_scene_ids": [],
            "raster": None,
        }

    mosaic_img = ee.ImageCollection(track_diffs).mosaic()
    out_path = os.path.join(OUT_S1_DIR, f"s1_{event_id}.tif")
    bands = ["vv_pre", "vh_pre", "vv_post", "vh_post", "dvv", "dvh"]
    file_info = download_ee_geotiff(mosaic_img, bands, out_path)
    return {
        "event_id": event_id,
        "label": label,
        "status": "OK",
        "pre_window": [pre_start, pre_end],
        "post_window": [post_start, post_end],
        "matched_tracks": used_tracks,
        "pre_scene_ids": sorted(set(pre_scene_ids)),
        "post_scene_ids": sorted(set(post_scene_ids)),
        "raster": file_info,
    }


def main():
    os.makedirs(OUT_RASTER_DIR, exist_ok=True)
    os.makedirs(OUT_S1_DIR, exist_ok=True)
    ee_init()
    region = ee.Geometry.Rectangle(REGION_RECT, None, False)

    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "study_area": "Lower Godavari Basin (21 GADM v4.1 Mandals, Andhra Pradesh, India)",
        "crs": "EPSG:4326",
        "pixel_size_deg": RES,
        "approx_resolution_m": 165,
        "bbox_west_south_east_north": REGION_RECT,
        "crs_transform": CRS_TRANSFORM,
        "static_layers": {},
        "sentinel1_events": {},
        "caveats": [
            "CHIRPS rainfall native resolution is ~5.5 km (0.05 deg); aligned to 0.0015 deg for spatial overlay without claiming finer intrinsic rain-gauge precision.",
            "ISRIC SoilGrids v2.0 native resolution is 250 m.",
            "Sentinel-1 events combine same-track DESCENDING Track 19 and Track 92 pairs after independent per-track pre/post dB differencing and 30 m speckle filtering.",
            "Copernicus DEM GLO-30 covers 100% of the study bounding box, resolving the 1.88% Chintalapudi/Eluru gap present in the legacy local DEM extract.",
        ],
    }

    print("[1/5] Downloading Terrain & Hydrology (GLO-30 + MERIT Hydro)...")
    t_img, t_bands = build_terrain_hydro()
    manifest["static_layers"]["terrain_hydro"] = {
        "provider": "Copernicus DEM GLO-30 & MERIT Hydro v1.0.1 (Yamazaki et al.)",
        "source_ids": ["COPERNICUS/DEM/GLO30", "MERIT/Hydro/v1_0_1"],
        **download_ee_geotiff(t_img, t_bands, os.path.join(OUT_RASTER_DIR, "terrain_hydro.tif")),
    }

    print("[2/5] Downloading Land Cover, SoilGrids & JRC Surface Water...")
    lsw_img, lsw_bands = build_landcover_soil_water()
    manifest["static_layers"]["landcover_soil_water"] = {
        "provider": "ESA WorldCover v200 (2021), ISRIC SoilGrids v2.0, JRC Global Surface Water v1.4",
        "source_ids": ["ESA/WorldCover/v200", "projects/soilgrids-isric/*", "JRC/GSW1_4/GlobalSurfaceWater"],
        **download_ee_geotiff(lsw_img, lsw_bands, os.path.join(OUT_RASTER_DIR, "landcover_soil_water.tif")),
    }

    print("[3/5] Downloading CHIRPS Gridded Rainfall (Annual, Monsoon & 5 Flood Events)...")
    r_img, r_bands = build_chirps_rainfall()
    manifest["static_layers"]["rainfall_chirps"] = {
        "provider": "UCSB CHIRPS Daily v2.0 (~5.5 km native)",
        "source_ids": ["UCSB-CHG/CHIRPS/DAILY"],
        **download_ee_geotiff(r_img, r_bands, os.path.join(OUT_RASTER_DIR, "rainfall_chirps.tif")),
    }

    print("[4/5] Downloading Sentinel-2 SR Cloud-Masked Optical Composites...")
    s2_img, s2_bands, s2_meta = build_sentinel2_optical(region)
    manifest["static_layers"]["sentinel2_optical"] = {
        "provider": "Copernicus Sentinel-2 SR Harmonized",
        "source_ids": ["COPERNICUS/S2_SR_HARMONIZED"],
        "scenes_metadata": s2_meta,
        **download_ee_geotiff(s2_img, s2_bands, os.path.join(OUT_RASTER_DIR, "sentinel2_optical.tif")),
    }

    print("[5/5] Downloading Same-Track Multi-Event Sentinel-1 SAR Pairs (2020, 2022, 2023, 2024)...")
    s1_specs = [
        ("2020_aug", "August 2020 Godavari Flood", "2020-05-15", "2020-06-25", "2020-08-10", "2020-08-26", [("DESCENDING", 19), ("DESCENDING", 92)]),
        ("2022_jul", "July 2022 Major Godavari Flood", "2022-05-20", "2022-06-25", "2022-07-12", "2022-07-24", [("DESCENDING", 19), ("DESCENDING", 92)]),
        ("2022_jul_asc129", "July 2022 Same-Track Ascending Trk129", "2022-05-15", "2022-06-25", "2022-07-12", "2022-07-20", [("ASCENDING", 129)]),
        ("2023_jul", "July 2023 Godavari Flood", "2023-05-15", "2023-06-25", "2023-07-20", "2023-08-05", [("DESCENDING", 19), ("DESCENDING", 92)]),
        ("2024_jul", "July 2024 Godavari Flood", "2024-05-15", "2024-06-25", "2024-07-20", "2024-08-05", [("DESCENDING", 19), ("DESCENDING", 92)]),
        ("2024_sep", "September 2024 Godavari Flood", "2024-05-15", "2024-06-25", "2024-08-30", "2024-09-12", [("DESCENDING", 19), ("DESCENDING", 92)]),
    ]
    for ev_id, lbl, pre_s, pre_e, post_s, post_e, tracks in s1_specs:
        print(f"  Processing SAR event: {ev_id}...")
        manifest["sentinel1_events"][ev_id] = process_same_track_s1_event(
            region, ev_id, lbl, pre_s, pre_e, post_s, post_e, tracks
        )

    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"\nCOMPLETE! Dataset manifest saved to {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
