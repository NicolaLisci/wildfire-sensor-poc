"""Local climatology from ERA5-Land (weather model "era5").

Each simulated fire draws one real hour from the bundled table, filtered by
month and hour of day, so wind direction, speed, temperature and humidity
keep their joint distribution. Source ID ERA5-LAND-TS.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import os
from functools import lru_cache

import numpy as np

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "era5")
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cache", "era5")
MAX_DISTANCE_KM = 15.0
CDS_URL = "https://cds.climate.copernicus.eu/api"


def can_fetch() -> bool:
    """True when Copernicus CDS credentials are available (env or ~/.cdsapirc)."""
    return bool(os.environ.get("CDSAPI_KEY")) or os.path.exists(os.path.expanduser("~/.cdsapirc"))


def cds_client(url: str = CDS_URL, timeout: int = 300):
    import cdsapi

    key = os.environ.get("CDSAPI_KEY")
    return cdsapi.Client(url=url, key=key, quiet=True, timeout=timeout) if key else cdsapi.Client(url=url, quiet=True, timeout=timeout)


def fetch_climatology(lat: float, lon: float, name: str, out_dir: str, start: str | None = "2015-01-01", end: str | None = None, progress=None) -> dict:
    """One CDS request (ERA5-Land hourly point series) -> <name>.csv.gz + <name>.json."""
    import datetime as dt
    import io
    import tempfile
    import zipfile

    start = start or "2015-01-01"
    end = end or (dt.date.today() - dt.timedelta(days=6)).isoformat()
    os.makedirs(out_dir, exist_ok=True)
    req = {"variable": ["10m_u_component_of_wind", "10m_v_component_of_wind", "2m_temperature", "2m_dewpoint_temperature"],
           "location": {"longitude": float(lon), "latitude": float(lat)}, "date": [f"{start}/{end}"], "data_format": "csv"}
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "raw.zip")
        cds_client().retrieve("reanalysis-era5-land-timeseries", req, raw)
        rows, grid = {}, None
        z = zipfile.ZipFile(raw)
        for member in z.namelist():
            for r in csv.DictReader(io.StringIO(z.read(member).decode())):
                grid = grid or (float(r["latitude"]), float(r["longitude"]))
                d = rows.setdefault(r["valid_time"], {})
                for k in ("u10", "v10", "t2m", "d2m"):
                    if r.get(k, "") != "":
                        d[k] = float(r[k])
    out = []
    for t, d in sorted(rows.items()):
        if all(k in d for k in ("u10", "v10", "t2m", "d2m")):
            direction, speed = wind_from_uv(d["u10"], d["v10"])
            tc, dc = d["t2m"] - 273.15, d["d2m"] - 273.15
            out.append({"time": t, "wind_dir_deg": round(direction, 1), "wind_speed_ms": round(speed, 2), "temperature_c": round(tc, 2), "rh_pct": round(dewpoint_to_rh(tc, dc), 1)})
    if not out:
        raise ValueError("ERA5-Land returned no data for this point (sea or outside land coverage?)")
    with gzip.open(os.path.join(out_dir, f"{name}.csv.gz"), "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    meta = {"source_id": "ERA5-LAND-TS", "dataset": "reanalysis-era5-land-timeseries", "source": "Copernicus Climate Change Service (C3S), ERA5-Land hourly time series, via CDS API",
            "licence": "Licence to use Copernicus Products", "requested_point": [lat, lon], "grid_lat": grid[0], "grid_lon": grid[1], "period": [start, out[-1]["time"][:10]],
            "fetched": dt.date.today().isoformat(), "rows": len(out), "variables": ["u10", "v10", "t2m", "d2m"],
            "derived": "wind direction (from) and speed from u10/v10; RH from t2m and d2m with the Magnus formula (Alduchov & Eskridge 1996)"}
    json.dump(meta, open(os.path.join(out_dir, f"{name}.json"), "w", encoding="utf-8"), indent=2)
    return meta


def ensure_climatology(lat: float, lon: float, progress=None) -> dict:
    """Nearest climatology, downloading one into the cache if none is close enough."""
    m = find_climatology(lat, lon)
    if m is not None:
        return m
    if not can_fetch():
        raise PermissionError("no Copernicus CDS credentials on this server")
    name = f"era5_{lat:.3f}_{lon:.3f}".replace("-", "m")
    fetch_climatology(lat, lon, name, CACHE_DIR, progress=progress)
    load_table.cache_clear()
    m = find_climatology(lat, lon)
    if m is None:
        raise ValueError("the downloaded ERA5-Land grid point is farther than 15 km from the study centre")
    return m


def wind_from_uv(u: float, v: float) -> tuple[float, float]:
    """Meteorological direction (degrees the wind blows FROM, 0 = north) and speed."""
    speed = math.hypot(u, v)
    direction = (math.degrees(math.atan2(-u, -v)) + 360.0) % 360.0
    return direction, speed


def dewpoint_to_rh(t_c: float, td_c: float) -> float:
    """Relative humidity (%) from temperature and dew point, Magnus formula
    with Alduchov & Eskridge (1996) coefficients."""
    a, b = 17.625, 243.04
    rh = 100.0 * math.exp(a * td_c / (b + td_c) - a * t_c / (b + t_c))
    return max(0.0, min(100.0, rh))


def _haversine_km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(h))


def find_climatology(lat: float, lon: float, data_dir: str | None = None) -> dict | None:
    """Nearest bundled or cached climatology within MAX_DISTANCE_KM of the study centre."""
    best = None
    for d_dir in ([data_dir] if data_dir else [DATA_DIR, CACHE_DIR]):
        if not os.path.isdir(d_dir):
            continue
        for f in os.listdir(d_dir):
            if not f.endswith(".json"):
                continue
            meta = json.load(open(os.path.join(d_dir, f), encoding="utf-8"))
            d = _haversine_km(lat, lon, meta.get("grid_lat", 1e9), meta.get("grid_lon", 1e9))
            if d <= MAX_DISTANCE_KM and os.path.exists(os.path.join(d_dir, f[:-5] + ".csv.gz")) and (best is None or d < best["distance_km"]):
                best = {**meta, "name": f[:-5], "distance_km": round(d, 1), "table": os.path.join(d_dir, f[:-5] + ".csv.gz")}
    return best


@lru_cache(maxsize=8)
def load_table(path: str) -> dict[str, np.ndarray]:
    cols: dict[str, list] = {"month": [], "hour": [], "wind_dir_deg": [], "wind_speed_ms": [], "temperature_c": [], "rh_pct": []}
    with gzip.open(path, "rt") as fh:
        for r in csv.DictReader(fh):
            cols["month"].append(int(r["time"][5:7]))
            cols["hour"].append(int(r["time"][11:13]))
            for k in ("wind_dir_deg", "wind_speed_ms", "temperature_c", "rh_pct"):
                cols[k].append(float(r[k]))
    return {k: np.asarray(v) for k, v in cols.items()}


class Era5Weather:
    def __init__(self, table: dict[str, np.ndarray], months, hours):
        mask = np.isin(table["month"], list(months)) & np.isin(table["hour"], list(hours))
        if not mask.any():
            raise ValueError("no ERA5 hours match the selected months and hours")
        self.rows = {k: v[mask] for k, v in table.items()}
        self.size = int(mask.sum())

    def sample(self, n, rng):
        idx = rng.integers(0, self.size, n)
        return {k: self.rows[k][idx].astype(float) for k in ("wind_dir_deg", "wind_speed_ms", "temperature_c", "rh_pct")}
