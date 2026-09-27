"""Local East-North frame in metres and disc / grid helpers.

The only module that converts between lat/lon and metres. Equirectangular
approximation: error below 0.1 % within a few kilometres of the centre.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

M_PER_DEG_LAT = 111_320.0
MAX_ABS_LAT = 80.0


def check_latitude(lat: float) -> None:
    if abs(float(lat)) > MAX_ABS_LAT:
        raise ValueError(f"study centre latitude must be within ±{MAX_ABS_LAT:.0f}° (equirectangular frame)")


@dataclass(frozen=True)
class LocalFrame:
    center_lat: float
    center_lon: float

    @property
    def m_per_deg_lon(self) -> float:
        return M_PER_DEG_LAT * math.cos(math.radians(self.center_lat))

    def to_xy(self, lat, lon):
        dlon = (np.asarray(lon, dtype=float) - self.center_lon + 180.0) % 360.0 - 180.0  # wrap at the antimeridian
        x = dlon * self.m_per_deg_lon
        y = (np.asarray(lat, dtype=float) - self.center_lat) * M_PER_DEG_LAT
        return _unwrap(x), _unwrap(y)

    def to_latlon(self, x, y):
        lat = self.center_lat + np.asarray(y, dtype=float) / M_PER_DEG_LAT
        lon = (self.center_lon + np.asarray(x, dtype=float) / self.m_per_deg_lon + 180.0) % 360.0 - 180.0
        return _unwrap(lat), _unwrap(lon)


def _unwrap(a: np.ndarray):
    return float(a) if a.ndim == 0 else a


def sample_disc(rng: np.random.Generator, n: int, radius: float):
    """Uniform points in a disc of the given radius centred on the origin."""
    r = radius * np.sqrt(rng.random(n))
    a = rng.random(n) * 2.0 * np.pi
    return r * np.cos(a), r * np.sin(a)


def square_grid(radius: float, cell: float):
    """Axis coordinates of a square raster covering the disc and the cell
    centres that fall inside it.

    Returns ``(xs, ys, cx, cy)``: ``xs``/``ys`` are the 1-D cell-centre axes
    of the full bounding square, ``cx``/``cy`` the centres inside the disc.
    """
    xs = np.arange(-radius + cell / 2.0, radius, cell)
    ys = xs.copy()
    gx, gy = np.meshgrid(xs, ys)
    inside = np.hypot(gx, gy) <= radius
    return xs, ys, gx[inside], gy[inside]
