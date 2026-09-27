"""Territory layers on the local frame: elevation, land cover, fire history.

Fetched on demand from public sources and cached on disk; every layer
carries its provenance. See docs/superpowers/specs/2026-09-27-copernicus-data-design.md.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from dataclasses import dataclass, field

import numpy as np
from scipy.ndimage import map_coordinates

CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cache")
BUNDLED_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "sibiri")

# ESA WorldCover classes
WC_CLASSES = {10: "tree_cover", 20: "shrubland", 30: "grassland", 40: "cropland", 50: "built_up", 60: "bare", 70: "snow_ice", 80: "water", 90: "herbaceous_wetland", 95: "mangroves", 100: "moss_lichen"}


def slope_factor(slope_deg: np.ndarray, cap: float = 5.0) -> np.ndarray:
    """Rate-of-spread multiplier for slope, Forestry Canada (1992) FBP: exp(3.533 tan(θ)^1.2), capped."""
    t = np.tan(np.radians(np.clip(np.asarray(slope_deg, dtype=float), 0.0, 89.0)))
    return np.minimum(np.exp(3.533 * t**1.2), cap)


class SiteLayer:
    """A raster on the local frame (cell centres xs, ys; rows = ys from south)."""

    def __init__(self, xs: np.ndarray, ys: np.ndarray, values: np.ndarray, provenance: str, meta: dict | None = None):
        self.xs, self.ys, self.values, self.provenance, self.meta = xs, ys, values, provenance, meta or {}
        self.cell = float(xs[1] - xs[0]) if len(xs) > 1 else 1.0

    def _rc(self, x, y):
        return (np.asarray(y, dtype=float) - self.ys[0]) / self.cell, (np.asarray(x, dtype=float) - self.xs[0]) / self.cell

    def sample(self, x, y, order: int = 1) -> np.ndarray:
        r, c = self._rc(x, y)
        return map_coordinates(self.values, [r, c], order=order, mode="nearest")

    def slope_deg(self, x, y) -> np.ndarray:
        gy, gx = np.gradient(self.values, self.cell)
        r, c = self._rc(x, y)
        sx = map_coordinates(gx, [r, c], order=1, mode="nearest")
        sy = map_coordinates(gy, [r, c], order=1, mode="nearest")
        return np.degrees(np.arctan(np.hypot(sx, sy)))


@dataclass
class Site:
    dem: SiteLayer | None = None
    landcover: SiteLayer | None = None
    fires: list = field(default_factory=list)
    sources: dict = field(default_factory=dict)


MAX_RADIUS_M = 3000.0  # layers always cover the largest study radius: changing the radius needs no new download


def _grid(area, cell: float, margin: float):
    r = max(area.radius_m, MAX_RADIUS_M) + margin
    xs = np.arange(-r + cell / 2.0, r, cell)
    return xs, xs.copy()


def _key(area, kind: str, extra: str = "") -> str:
    return f"{kind}_{area.center_lat:.4f}_{area.center_lon:.4f}{extra}"


def _load_or_build(path: str, build):
    if os.path.exists(path):
        z = np.load(path, allow_pickle=False)
        meta = json.loads(str(z["meta"]))
        return SiteLayer(z["xs"], z["ys"], z["values"], meta["provenance"], meta)
    layer = build()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez_compressed(path, xs=layer.xs, ys=layer.ys, values=layer.values, meta=json.dumps({**layer.meta, "provenance": layer.provenance}))
    return layer


def _find(area, kind: str) -> str:
    name = _key(area, kind) + ".npz"
    bundled = os.path.join(BUNDLED_DIR, name)
    return bundled if os.path.exists(bundled) else os.path.join(CACHE_DIR, name)


def dem_layer(area, margin: float = 1000.0) -> SiteLayer:
    from simulation.sources import rasters

    def build():
        xs, ys = _grid(area, 30.0, margin)
        gx, gy = np.meshgrid(xs, ys)
        lat, lon = area.frame.to_latlon(gx.ravel(), gy.ravel())
        v = rasters.sample_points(np.atleast_1d(lat), np.atleast_1d(lon), rasters.dem_tile, fill=0.0).reshape(gx.shape)
        v = np.nan_to_num(v, nan=0.0)
        return SiteLayer(xs, ys, v, "Copernicus DEM GLO-30 (COP-DEM-30)", {"source_id": "COP-DEM-30", "fetched": dt.date.today().isoformat(), "cell_m": 30.0})

    return _load_or_build(_find(area, "dem"), build)


def landcover_layer(area, margin: float = 200.0) -> SiteLayer:
    from simulation.sources import rasters

    def build():
        xs, ys = _grid(area, 20.0, margin)
        gx, gy = np.meshgrid(xs, ys)
        lat, lon = area.frame.to_latlon(gx.ravel(), gy.ravel())
        v = rasters.sample_points(np.atleast_1d(lat), np.atleast_1d(lon), rasters.worldcover_tile, fill=0.0).reshape(gx.shape)
        return SiteLayer(xs, ys, np.nan_to_num(v, nan=0.0).astype(np.int16), "ESA WorldCover 10 m 2021 v200 (ESA-WC-2021)", {"source_id": "ESA-WC-2021", "fetched": dt.date.today().isoformat(), "cell_m": 20.0})

    return _load_or_build(_find(area, "landcover"), build)


def fire_history(area, radius_km: float = 25.0) -> tuple[list, dict]:
    from simulation.sources import effis

    name = _key(area, "effis", f"_{int(radius_km)}km") + ".json"
    bundled = os.path.join(BUNDLED_DIR, name)
    path = bundled if os.path.exists(bundled) else os.path.join(CACHE_DIR, name)
    if os.path.exists(path):
        gj = json.load(open(path, encoding="utf-8"))
    else:
        gj = effis.fetch(area.center_lat, area.center_lon, radius_km)
        gj["provenance"] = {"source_id": "EFFIS-BA", "fetched": dt.date.today().isoformat(), "radius_km": radius_km}
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump(gj, open(path, "w", encoding="utf-8"))
    fires = effis.parse(gj)
    return fires, {"source_id": "EFFIS-BA", "fetched": gj.get("provenance", {}).get("fetched"), "radius_km": radius_km, **effis.summary(fires, area.center_lat, area.center_lon)}
