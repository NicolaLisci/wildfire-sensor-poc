"""Official Sardegna Geoportale / CFVA wildfire perimeters via WFS.

Source ID:
- RAS-GEOPORTALE-CFVA-PERIMETERS

The historical validation uses the official GeoServer WFS rather than the
download ZIP endpoint.  The latter has changed packaging over time; WFS gives
us the published layer directly as GeoJSON.

For each burned-area polygon we keep one representative point: the centre of
its geometry bounding box.  This is NOT an ignition coordinate.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import urllib.parse
import urllib.request
from pathlib import Path

SIMULATION_DIR = Path(__file__).resolve().parents[1]
MANIFEST = SIMULATION_DIR / "data" / "sardegna_open_data_manifest.json"
CACHE_DIR = Path(
    os.environ.get(
        "SARDEGNA_OPEN_DATA_DIR",
        Path(os.environ.get("TMPDIR", "/tmp")) / "wildfire-sensor-poc" / "sardegna_geoportale",
    )
)
USER_AGENT = "wildfire-sensor-poc/1.0"


def _manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _dataset() -> dict:
    return _manifest()["datasets"]["fire_perimeters"]


def type_name(year: int) -> str:
    year = int(year)
    if not 2005 <= year <= 2025:
        raise ValueError("Sardegna CFVA perimeter data are available for 2005-2025")
    return _dataset()["type_name_template"].format(year=year)


def study_bbox(center_lat: float, center_lon: float, radius_m: float, margin_m: float = 250.0) -> tuple[float, float, float, float]:
    """Approximate WGS84 bbox around the circular study area."""
    r = float(radius_m) + float(margin_m)
    dlat = r / 111_320.0
    cos_lat = max(math.cos(math.radians(float(center_lat))), 0.01)
    dlon = r / (111_320.0 * cos_lat)
    return (
        float(center_lon) - dlon,
        float(center_lat) - dlat,
        float(center_lon) + dlon,
        float(center_lat) + dlat,
    )


def wfs_url(year: int, bbox: tuple[float, float, float, float] | None = None) -> str:
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeNames": type_name(year),
        "outputFormat": "application/json",
        "srsName": "EPSG:4326",
    }
    if bbox is not None:
        params["bbox"] = ",".join(f"{float(v):.7f}" for v in bbox) + ",EPSG:4326"
    return _dataset()["wfs_url"] + "?" + urllib.parse.urlencode(params)


def _cache_path(year: int, bbox: tuple[float, float, float, float] | None) -> Path:
    if bbox is None:
        suffix = "all"
    else:
        suffix = "_".join(f"{v:.4f}" for v in bbox)
    return CACHE_DIR / "perimeters" / f"{int(year)}_{suffix}.geojson"


def fetch_year(
    year: int,
    bbox: tuple[float, float, float, float] | None = None,
    force: bool = False,
    timeout: float = 120.0,
) -> tuple[dict, Path]:
    """Fetch/cache one official annual WFS layer as GeoJSON."""
    target = _cache_path(year, bbox)
    if target.exists() and not force:
        return json.loads(target.read_text(encoding="utf-8")), target

    target.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(wfs_url(year, bbox), headers={"User-Agent": USER_AGENT})
    tmp = target.with_suffix(".geojson.part")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            ctype = (response.headers.get("content-type") or "").lower()
            payload = response.read()
        try:
            data = json.loads(payload.decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            preview = payload[:200].decode("utf-8", errors="replace")
            raise ValueError(f"CFVA WFS returned non-JSON data ({ctype}): {preview}") from exc
        if data.get("type") != "FeatureCollection":
            raise ValueError(f"CFVA WFS returned unexpected payload: {data.get('type') or list(data)[:5]}")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        os.replace(tmp, target)
        return data, target
    finally:
        if tmp.exists():
            tmp.unlink()


def _iter_positions(coords):
    if not isinstance(coords, (list, tuple)):
        return
    if len(coords) >= 2 and isinstance(coords[0], (int, float)) and isinstance(coords[1], (int, float)):
        yield float(coords[0]), float(coords[1])
        return
    for item in coords:
        yield from _iter_positions(item)


def _representative_point(geometry: dict) -> tuple[float, float] | None:
    coords = geometry.get("coordinates") if geometry else None
    pts = list(_iter_positions(coords))
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0


def parse_geojson(data: dict, year: int) -> tuple[list[dict], dict]:
    rows: list[dict] = []
    for i, feature in enumerate(data.get("features", [])):
        point = _representative_point(feature.get("geometry") or {})
        if point is None:
            continue
        lon, lat = point
        props = feature.get("properties") or {}
        event_id = None
        for key in ("ID_INCE", "id_ince", "ID_INC", "id_inc", "ID", "id", "OBJECTID", "FID"):
            if props.get(key) not in (None, ""):
                event_id = str(props[key])
                break
        rows.append({
            "id": event_id or str(feature.get("id") or f"{int(year)}-{i}"),
            "year": int(year),
            "lat": float(lat),
            "lon": float(lon),
        })
    meta = {
        "source_id": "RAS-GEOPORTALE-CFVA-PERIMETERS",
        "year": int(year),
        "layer": type_name(year),
        "events": len(rows),
        "representative_point": "geometry bounding-box centre (not ignition point)",
        "crs": "EPSG:4326",
        "transport": "OGC WFS 2.0 / GeoJSON",
    }
    return rows, meta


def load_year(
    year: int,
    bbox: tuple[float, float, float, float] | None = None,
    force: bool = False,
) -> tuple[list[dict], dict]:
    data, path = fetch_year(year, bbox=bbox, force=force)
    events, meta = parse_geojson(data, year)
    meta["cache"] = path.name
    meta["fetched_or_cached"] = dt.date.today().isoformat()
    return events, meta


def load_range(
    start_year: int = 2005,
    end_year: int = 2025,
    *,
    bbox: tuple[float, float, float, float] | None = None,
    progress=None,
) -> tuple[list[dict], list[dict]]:
    start_year, end_year = int(start_year), int(end_year)
    if start_year > end_year:
        raise ValueError("start_year must be <= end_year")
    if start_year < 2005 or end_year > 2025:
        raise ValueError("Sardegna CFVA perimeter data are available for 2005-2025")

    years = list(range(start_year, end_year + 1))
    events: list[dict] = []
    sources: list[dict] = []
    for i, year in enumerate(years, 1):
        if progress:
            progress({"phase": "historical", "done": i - 1, "total": len(years), "year": year})
        rows, meta = load_year(year, bbox=bbox)
        events.extend(rows)
        sources.append(meta)
    if progress:
        progress({"phase": "historical", "done": len(years), "total": len(years)})
    return events, sources
