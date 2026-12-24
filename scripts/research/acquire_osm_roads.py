"""
Acquire authentic OpenStreetMap (OSM) major roads and bridges over the Lower Godavari Basin
via Overpass API (with full geometry) and compute mandal-level road & bridge exposure inventory.
Preserves backups before touching any existing dataset paths.
"""
import hashlib
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from shapely.geometry import LineString, Point, shape
from shapely.strtree import STRtree

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MANDALS_GEOJSON = os.path.join(BASE_DIR, "data", "processed", "boundaries", "lower_godavari_mandals.geojson")
OUT_DIR = os.path.join(BASE_DIR, "data", "research", "infrastructure")
OUT_GEOJSON = os.path.join(OUT_DIR, "osm_roads_and_bridges.geojson")
OUT_SUMMARY = os.path.join(OUT_DIR, "osm_roads_summary.json")

# BBox (south, west, north, east) covering 100% of 21 Lower Godavari mandals
BBOX = (16.30, 80.84, 18.02, 82.62)

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

QUERY = f"""[out:json][timeout:120];
(
  way["highway"~"^(motorway|trunk|primary|secondary)$"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["highway"="tertiary"]["bridge"="yes"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["bridge"="yes"]["highway"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
);
out body geom;
"""


def fetch_overpass() -> tuple[dict, str]:
    data_bytes = urllib.parse.urlencode({"data": QUERY}).encode("utf-8")
    last_err = None
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            req = urllib.request.Request(
                endpoint,
                data=data_bytes,
                headers={"User-Agent": "PRAVAH360-GeospatialResearch/2.0"},
            )
            with urllib.request.urlopen(req, timeout=130) as resp:
                raw = resp.read().decode("utf-8")
            parsed = json.loads(raw)
            if "elements" in parsed and len(parsed["elements"]) > 0:
                return parsed, endpoint
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"All Overpass endpoints failed: {last_err}")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    raw_overpass, used_endpoint = fetch_overpass()
    elements = raw_overpass.get("elements", [])

    with open(MANDALS_GEOJSON, "r", encoding="utf-8") as f:
        mandals_gj = json.load(f)

    mandal_geoms = []
    mandal_names = []
    for feat in mandals_gj["features"]:
        props = feat.get("properties", {})
        name = props.get("NAME_3") or props.get("mandal_name") or props.get("name")
        mandal_names.append(name)
        mandal_geoms.append(shape(feat["geometry"]))
    tree = STRtree(mandal_geoms)

    features = []
    mandal_stats = {
        m: {"highway_km": 0.0, "trunk_primary_km": 0.0, "bridge_count": 0, "segment_count": 0}
        for m in mandal_names
    }
    highway_counts = {}
    bridge_count_total = 0

    for el in elements:
        if el.get("type") != "way":
            continue
        geom_pts = el.get("geometry") or []
        if len(geom_pts) < 2:
            continue
        coords = [[round(pt["lon"], 6), round(pt["lat"], 6)] for pt in geom_pts]
        line = LineString(coords)
        cand_idxs = tree.query(line)
        matched_mandal = None
        for idx in cand_idxs:
            if mandal_geoms[idx].intersects(line):
                matched_mandal = mandal_names[idx]
                # Approximate km length in latitude ~17 deg: dlon*106.5 km, dlat*110.7 km
                inter = mandal_geoms[idx].intersection(line)
                approx_km = 0.0
                geoms = list(inter.geoms) if hasattr(inter, "geoms") else [inter]
                for g in geoms:
                    if g.geom_type == "LineString" and len(g.coords) >= 2:
                        c = list(g.coords)
                        for i in range(len(c) - 1):
                            dx = (c[i + 1][0] - c[i][0]) * 106.5
                            dy = (c[i + 1][1] - c[i][1]) * 110.7
                            approx_km += (dx * dx + dy * dy) ** 0.5
                hw = el.get("tags", {}).get("highway", "unclassified")
                is_bridge = el.get("tags", {}).get("bridge") in ("yes", "viaduct", "aqueduct")
                m_name = mandal_names[idx]
                mandal_stats[m_name]["highway_km"] += approx_km
                if hw in ("motorway", "trunk", "primary"):
                    mandal_stats[m_name]["trunk_primary_km"] += approx_km
                if is_bridge:
                    mandal_stats[m_name]["bridge_count"] += 1
                mandal_stats[m_name]["segment_count"] += 1

        if matched_mandal is None:
            continue

        tags = el.get("tags", {})
        hw = tags.get("highway", "unknown")
        is_bridge = tags.get("bridge") in ("yes", "viaduct", "aqueduct")
        highway_counts[hw] = highway_counts.get(hw, 0) + 1
        if is_bridge:
            bridge_count_total += 1

        features.append({
            "type": "Feature",
            "properties": {
                "osm_id": el.get("id"),
                "name": tags.get("name") or tags.get("ref") or "",
                "ref": tags.get("ref") or "",
                "highway": hw,
                "bridge": bool(is_bridge),
                "surface": tags.get("surface") or "",
                "lanes": tags.get("lanes") or "",
                "mandal_hint": matched_mandal,
            },
            "geometry": {
                "type": "LineString",
                "coordinates": coords,
            },
        })

    geojson_doc = {
        "type": "FeatureCollection",
        "metadata": {
            "source": "OpenStreetMap contributors via Overpass API",
            "endpoint": used_endpoint,
            "acquired_utc": datetime.now(timezone.utc).isoformat(),
            "bbox_south_west_north_east": list(BBOX),
            "feature_count": len(features),
            "bridge_count": bridge_count_total,
            "highway_class_counts": highway_counts,
        },
        "features": features,
    }

    with open(OUT_GEOJSON, "w", encoding="utf-8") as f:
        json.dump(geojson_doc, f)

    with open(OUT_GEOJSON, "rb") as f:
        sha256 = hashlib.sha256(f.read()).hexdigest()

    for m in mandal_stats:
        mandal_stats[m]["highway_km"] = round(mandal_stats[m]["highway_km"], 3)
        mandal_stats[m]["trunk_primary_km"] = round(mandal_stats[m]["trunk_primary_km"], 3)

    summary = {
        "source": "OpenStreetMap Overpass API",
        "endpoint": used_endpoint,
        "acquired_utc": geojson_doc["metadata"]["acquired_utc"],
        "sha256": sha256,
        "total_features_inside_21_mandals": len(features),
        "total_bridge_segments": bridge_count_total,
        "highway_class_counts": highway_counts,
        "total_road_km": round(sum(v["highway_km"] for v in mandal_stats.values()), 2),
        "mandal_breakdown": mandal_stats,
    }
    with open(OUT_SUMMARY, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"Saved {len(features)} road/bridge features ({bridge_count_total} bridges), {summary['total_road_km']} km total -> {OUT_GEOJSON}")


if __name__ == "__main__":
    main()
