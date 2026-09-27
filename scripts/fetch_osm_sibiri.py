"""Download roads, buildings and land use around the Sibiri study centre
from OpenStreetMap (Overpass API) into simulation/data/sibiri/osm_features.geojson.

Data © OpenStreetMap contributors, ODbL. Source ID: OSM-OVERPASS-SIBIRI in
docs/data-sources.md.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

CENTER_LAT, CENTER_LON, RADIUS_M = 39.479912, 8.571033, 1500
OUT = Path(__file__).resolve().parents[1] / "simulation" / "data" / "sibiri" / "osm_features.geojson"
ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
AGRI = {"farmland", "farmyard", "orchard", "vineyard", "olive_grove", "meadow"}

QUERY = f"""[out:json][timeout:60];
(
  way["highway"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
  way["building"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
  way["landuse"](around:{RADIUS_M},{CENTER_LAT},{CENTER_LON});
);
out tags geom;"""


def classify(tags: dict) -> str | None:
    if "highway" in tags:
        return "road"
    if "building" in tags:
        return "building"
    if tags.get("landuse") in AGRI:
        return "agri"
    return None


def fetch() -> dict:
    data = urllib.parse.urlencode({"data": QUERY}).encode()
    last = None
    for url in ENDPOINTS:
        req = urllib.request.Request(url, data=data, headers={"User-Agent": "wildfire-sensor-poc/1.0 (research)", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            last = e
    raise SystemExit(f"Overpass download failed: {last}")


def to_geojson(raw: dict) -> dict:
    feats = []
    for el in raw.get("elements", []):
        kind = classify(el.get("tags", {}))
        if kind is None or "geometry" not in el:
            continue
        coords = [[p["lon"], p["lat"]] for p in el["geometry"]]
        closed = len(coords) > 2 and coords[0] == coords[-1]
        geom = {"type": "Polygon", "coordinates": [coords]} if closed and kind != "road" else {"type": "LineString", "coordinates": coords}
        feats.append({"type": "Feature", "properties": {"kind": kind, "osm_id": el.get("id"), "tags": el.get("tags", {})}, "geometry": geom})
    return {
        "type": "FeatureCollection",
        "provenance": {
            "source_id": "OSM-OVERPASS-SIBIRI",
            "source": "OpenStreetMap contributors via Overpass API",
            "license": "ODbL 1.0",
            "query_center": [CENTER_LAT, CENTER_LON],
            "query_radius_m": RADIUS_M,
            "fetched": dt.date.today().isoformat(),
            "osm_base": raw.get("osm3s", {}).get("timestamp_osm_base"),
        },
        "features": feats,
    }


def main() -> int:
    gj = to_geojson(fetch())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(gj))
    kinds = {}
    for f in gj["features"]:
        kinds[f["properties"]["kind"]] = kinds.get(f["properties"]["kind"], 0) + 1
    print(f"wrote {OUT} with {len(gj['features'])} features: {kinds}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
