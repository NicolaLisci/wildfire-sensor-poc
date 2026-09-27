"""PM2.5 background from CAMS global reanalysis EAC4 (source ID CAMS-EAC4).

A fire-season series (3-hourly) at the grid point nearest the study centre
sets the PMS5003 background (median) and a background-only false-alert
indicator: the share of season hours in which the background alone would
exceed background + alert threshold on every node at once. EAC4 is coarse
(0.75°, ~80 km): a regional background, not the air of one slope.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import tempfile

import numpy as np

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cams")
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cache", "cams")
ADS_URL = "https://ads.atmosphere.copernicus.eu/api"
MAX_DISTANCE_KM = 60.0  # half a 0.75° cell at mid latitudes


def _km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(h))


def find_background(lat: float, lon: float, data_dir: str | None = None) -> dict | None:
    best = None
    for d in ([data_dir] if data_dir else [DATA_DIR, CACHE_DIR]):
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if f.endswith(".json"):
                m = json.load(open(os.path.join(d, f), encoding="utf-8"))
                km = _km(lat, lon, m.get("grid_lat", 1e9), m.get("grid_lon", 1e9))
                if km <= MAX_DISTANCE_KM and (best is None or km < best["distance_km"]):
                    best = {**m, "name": f[:-5], "distance_km": round(km, 1)}
    return best


def background_stats(b: dict, pm_threshold: float, gain: float = 1.0) -> dict:
    v = np.asarray(b["pm25_ug_m3"], dtype=float)
    med = float(np.median(v))
    over = (gain * (v - med)) > pm_threshold
    return {"median": med, "p90": float(np.percentile(v, 90)), "p99": float(np.percentile(v, 99)), "max": float(v.max()),
            "share_hours_over_alert": float(over.mean()), "hours_per_season_over_alert": float(over.mean() * 122 * 24),
            "samples": int(v.size), "period": b.get("period"), "source_id": "CAMS-EAC4"}


def _season_dates(years) -> list[str]:
    out = []
    for y in years:
        d = dt.date(y, 6, 1)
        while d <= dt.date(y, 9, 30):
            out.append(d.isoformat())
            d += dt.timedelta(days=1)
    return out


def fetch_background(lat: float, lon: float, name: str, out_dir: str, years=None) -> dict:
    """One ADS request: EAC4 surface PM2.5, June-September, 3-hourly, nearest grid point."""
    import netCDF4

    from simulation.core.era5 import cds_client

    years = years or [dt.date.today().year - 1 if dt.date.today().month < 12 else dt.date.today().year]
    area = [lat + 0.4, lon - 0.4, lat - 0.4, lon + 0.4]
    req = {"variable": ["particulate_matter_2.5um"], "date": _season_dates(years), "time": [f"{h:02d}:00" for h in range(0, 24, 3)], "area": area, "data_format": "netcdf"}
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "cams.nc")
        cds_client(url=ADS_URL).retrieve("cams-global-reanalysis-eac4", req, path)
        return write_background(path, lat, lon, name, out_dir, years)


def write_background(nc_path: str, lat: float, lon: float, name: str, out_dir: str, years) -> dict:
    import netCDF4

    d = netCDF4.Dataset(nc_path)
    lats, lons = np.asarray(d.variables["latitude"][:]), np.asarray(d.variables["longitude"][:])
    lons = (lons + 180.0) % 360.0 - 180.0
    i = int(np.argmin(np.abs(lats - lat)))
    j = int(np.argmin(np.abs(lons - lon)))
    series = np.asarray(d.variables["pm2p5"][:, i, j], dtype=float) * 1e9  # kg/m3 -> µg/m3
    t = d.variables["valid_time"]
    times = netCDF4.num2date(t[:], t.units)
    meta = {"source_id": "CAMS-EAC4", "dataset": "cams-global-reanalysis-eac4", "source": "Copernicus Atmosphere Monitoring Service (CAMS) global reanalysis EAC4, via ADS API",
            "licence": "Licence to use Copernicus Products", "requested_point": [lat, lon], "grid_lat": float(lats[i]), "grid_lon": float(lons[j]),
            "period": [str(times[0])[:10], str(times[-1])[:10]], "seasons": list(years), "months": [6, 7, 8, 9], "step_hours": 3,
            "fetched": dt.date.today().isoformat(), "pm25_ug_m3": [round(float(x), 2) for x in series]}
    os.makedirs(out_dir, exist_ok=True)
    json.dump(meta, open(os.path.join(out_dir, f"{name}.json"), "w", encoding="utf-8"))
    return meta


def ensure_background(lat: float, lon: float) -> dict:
    from simulation.core.era5 import can_fetch

    b = find_background(lat, lon)
    if b is not None:
        return b
    if not can_fetch():
        raise PermissionError("no Copernicus credentials on this server")
    fetch_background(lat, lon, f"cams_{lat:.2f}_{lon:.2f}".replace("-", "m"), CACHE_DIR)
    b = find_background(lat, lon)
    if b is None:
        raise ValueError("CAMS grid point too far from the study centre")
    return b
