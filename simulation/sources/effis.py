"""EFFIS burnt areas (source ID EFFIS-BA): public WFS layer ms:modis.ba.poly.

EFFIS maps fires of roughly 30 ha and more; smaller fires are absent.
"""
from __future__ import annotations

import json
import math
import urllib.parse
import urllib.request

from simulation.sources.osm import USER_AGENT

WFS = "https://maps.effis.emergency.copernicus.eu/effis"


def fetch(lat: float, lon: float, radius_km: float = 25.0, timeout: float = 90.0) -> dict:
    dlat = radius_km / 111.32
    dlon = radius_km / (111.32 * max(math.cos(math.radians(lat)), 1e-6))
    q = {"service": "WFS", "request": "getfeature", "typename": "ms:modis.ba.poly", "version": "1.1.0", "outputformat": "geojson",
         "bbox": f"{lat - dlat},{lon - dlon},{lat + dlat},{lon + dlon},EPSG:4326"}
    req = urllib.request.Request(f"{WFS}?{urllib.parse.urlencode(q)}", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def parse(gj: dict) -> list[dict]:
    out = []
    for f in gj.get("features", []):
        p, g = f.get("properties", {}), f.get("geometry") or {}
        polys = g.get("coordinates", []) if g.get("type") == "MultiPolygon" else [g.get("coordinates", [])] if g.get("type") == "Polygon" else []
        rings = [poly[0] for poly in polys if poly]
        if not rings:
            continue
        date = str(p.get("FIREDATE", ""))
        out.append({"date": date[:10], "year": int(date[:4]) if date[:4].isdigit() else None, "area_ha": float(p.get("AREA_HA") or 0.0),
                    "commune": p.get("COMMUNE") or "", "rings": rings})
    return out


def summary(fires: list[dict], lat: float, lon: float) -> dict:
    years = sorted({f["year"] for f in fires if f["year"]})
    return {"count": len(fires), "total_ha": float(sum(f["area_ha"] for f in fires)), "years": years}
