"""OpenStreetMap features via the Overpass API (source ID OSM-OVERPASS).

Data © OpenStreetMap contributors, ODbL 1.0.
"""
from __future__ import annotations

import datetime as dt
import json
import urllib.parse
import urllib.request

ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
USER_AGENT = "wildfire-sensor-poc/1.0 (research simulator; github.com/NicolaLisci/wildfire-sensor-poc)"
AGRI = {"farmland", "farmyard", "orchard", "vineyard", "olive_grove", "meadow"}


def query(lat: float, lon: float, radius_m: float) -> str:
    r = int(round(radius_m))
    return f"""[out:json][timeout:60];
(
  way["highway"](around:{r},{lat},{lon});
  way["building"](around:{r},{lat},{lon});
  way["landuse"](around:{r},{lat},{lon});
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


def fetch_raw(lat: float, lon: float, radius_m: float, timeout: float = 90.0) -> dict:
    data = urllib.parse.urlencode({"data": query(lat, lon, radius_m)}).encode()
    last: Exception | None = None
    for url in ENDPOINTS:
        req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            last = e
    raise OSError(f"Overpass download failed: {last}")


def to_geojson(raw: dict, lat: float, lon: float, radius_m: float, source_id: str = "OSM-OVERPASS") -> dict:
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
            "source_id": source_id,
            "source": "OpenStreetMap contributors via Overpass API",
            "license": "ODbL 1.0",
            "query_center": [lat, lon],
            "query_radius_m": radius_m,
            "fetched": dt.date.today().isoformat(),
            "osm_base": raw.get("osm3s", {}).get("timestamp_osm_base"),
        },
        "features": feats,
    }


def fetch_features(lat: float, lon: float, radius_m: float) -> dict:
    return to_geojson(fetch_raw(lat, lon, radius_m), lat, lon, radius_m)
