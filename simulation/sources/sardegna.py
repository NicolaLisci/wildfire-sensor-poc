"""Official Sardegna Geoportale / CFVA wildfire perimeters.

Source IDs:
- RAS-GEOPORTALE-CFVA-PERIMETERS

The raw annual ZIP archives are cached outside git under data/raw/.  We use
one representative point per burned-area polygon (the centre of its source
bounding box) for retrospective spatial coverage.  That point is NOT an
ignition coordinate and must never be presented as one.
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import urllib.request
import zipfile
from pathlib import Path

import shapefile
from rasterio.crs import CRS
from rasterio.warp import transform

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


def perimeter_url(year: int) -> str:
    if not 2005 <= int(year) <= 2025:
        raise ValueError("Sardegna CFVA perimeter data are available for 2005-2025")
    return _manifest()["datasets"]["fire_perimeters"]["url_template"].format(year=int(year))


def ensure_perimeters(year: int, force: bool = False, timeout: float = 120.0) -> Path:
    """Return the cached annual perimeter ZIP, downloading it when missing."""
    year = int(year)
    target = CACHE_DIR / "perimeters" / f"{year}.zip"
    if target.exists() and not force:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(perimeter_url(year), headers={"User-Agent": USER_AGENT})
    tmp = target.with_suffix(".zip.part")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response, tmp.open("wb") as out:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        os.replace(tmp, target)
    finally:
        if tmp.exists():
            tmp.unlink()
    return target


def _members(z: zipfile.ZipFile) -> tuple[str, str | None, str | None]:
    names = z.namelist()
    shp = next((n for n in names if n.lower().endswith(".shp")), None)
    if not shp:
        raise ValueError("archive contains no shapefile")
    stem = shp[:-4].lower()
    dbf = next((n for n in names if n.lower() == stem + ".dbf"), None)
    prj = next((n for n in names if n.lower() == stem + ".prj"), None)
    return shp, dbf, prj


def _source_crs(z: zipfile.ZipFile, prj: str | None) -> CRS:
    if prj:
        try:
            return CRS.from_wkt(z.read(prj).decode("utf-8", errors="ignore"))
        except Exception:  # noqa: BLE001
            pass
    # Current Geoportale exports use RDN2008 / UTM zone 32N.
    # Keep the fallback explicit in output provenance.
    return CRS.from_epsg(7791)


def _to_wgs84(xs: list[float], ys: list[float], crs: CRS) -> tuple[list[float], list[float]]:
    if crs == CRS.from_epsg(4326):
        return xs, ys
    lon, lat = transform(crs, CRS.from_epsg(4326), xs, ys)
    return list(lon), list(lat)


def parse_perimeters(path: str | Path, year: int) -> tuple[list[dict], dict]:
    """Parse one annual ZIP into lightweight representative-point events."""
    path = Path(path)
    with zipfile.ZipFile(path) as z:
        shp_name, dbf_name, prj_name = _members(z)
        shp = io.BytesIO(z.read(shp_name))
        dbf = io.BytesIO(z.read(dbf_name)) if dbf_name else None
        reader = shapefile.Reader(shp=shp, dbf=dbf) if dbf is not None else shapefile.Reader(shp=shp)
        fields = [f[0] for f in reader.fields[1:]]
        crs = _source_crs(z, prj_name)

        rows = []
        centers_x: list[float] = []
        centers_y: list[float] = []
        records = []
        for i, sr in enumerate(reader.iterShapeRecords()):
            bbox = sr.shape.bbox
            if not bbox or len(bbox) < 4:
                continue
            centers_x.append((float(bbox[0]) + float(bbox[2])) / 2.0)
            centers_y.append((float(bbox[1]) + float(bbox[3])) / 2.0)
            records.append((i, dict(zip(fields, list(sr.record)))))

        lons, lats = _to_wgs84(centers_x, centers_y, crs)
        for (idx, attrs), lon, lat in zip(records, lons, lats):
            # Keep only compact, JSON-safe identifiers useful for provenance.
            event_id = None
            for key in ("ID_INCE", "ID_INC", "ID", "OBJECTID", "FID"):
                if key in attrs and attrs[key] not in (None, ""):
                    event_id = str(attrs[key])
                    break
            rows.append({
                "id": event_id or f"{year}-{idx}",
                "year": int(year),
                "lat": float(lat),
                "lon": float(lon),
            })

    meta = {
        "source_id": "RAS-GEOPORTALE-CFVA-PERIMETERS",
        "year": int(year),
        "archive": path.name,
        "events": len(rows),
        "representative_point": "source polygon bounding-box centre (not ignition point)",
        "crs": crs.to_string(),
    }
    return rows, meta


def load_year(year: int, force: bool = False) -> tuple[list[dict], dict]:
    path = ensure_perimeters(year, force=force)
    events, meta = parse_perimeters(path, year)
    meta["fetched_or_cached"] = dt.date.today().isoformat()
    return events, meta


def load_range(start_year: int = 2005, end_year: int = 2025, progress=None) -> tuple[list[dict], list[dict]]:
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
        rows, meta = load_year(year)
        events.extend(rows)
        sources.append(meta)
    if progress:
        progress({"phase": "historical", "done": len(years), "total": len(years)})
    return events, sources
