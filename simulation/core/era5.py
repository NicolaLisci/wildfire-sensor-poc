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
MAX_DISTANCE_KM = 15.0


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


def find_climatology(lat: float, lon: float, data_dir: str = DATA_DIR) -> dict | None:
    """Nearest bundled climatology within MAX_DISTANCE_KM of the study centre."""
    if not os.path.isdir(data_dir):
        return None
    best = None
    for f in os.listdir(data_dir):
        if not f.endswith(".json"):
            continue
        meta = json.load(open(os.path.join(data_dir, f), encoding="utf-8"))
        d = _haversine_km(lat, lon, meta.get("grid_lat", 1e9), meta.get("grid_lon", 1e9))
        if d <= MAX_DISTANCE_KM and (best is None or d < best["distance_km"]):
            best = {**meta, "name": f[:-5], "distance_km": round(d, 1), "table": os.path.join(data_dir, f[:-5] + ".csv.gz")}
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
