"""Windowed reads of public cloud-optimised rasters (no account needed).

- Copernicus DEM GLO-30 (source ID COP-DEM-30), 1° tiles on AWS open data.
- ESA WorldCover 10 m v200 2021 (source ID ESA-WC-2021), 3° tiles on AWS open data.
"""
from __future__ import annotations

import math

import numpy as np

DEM_URL = "https://copernicus-dem-30m.s3.amazonaws.com"
WC_URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map"


def _ns(v: int, width: int) -> str:
    return f"{'N' if v >= 0 else 'S'}{abs(v):0{width}d}"


def _ew(v: int, width: int) -> str:
    return f"{'E' if v >= 0 else 'W'}{abs(v):0{width}d}"


def dem_tile(lat: float, lon: float) -> str:
    la, lo = math.floor(lat), math.floor(lon)
    name = f"Copernicus_DSM_COG_10_{_ns(la, 2)}_00_{_ew(lo, 3)}_00_DEM"
    return f"{DEM_URL}/{name}/{name}.tif"


def worldcover_tile(lat: float, lon: float) -> str:
    la, lo = math.floor(lat / 3) * 3, math.floor(lon / 3) * 3
    return f"{WC_URL}/ESA_WorldCover_10m_2021_v200_{_ns(la, 2)}{_ew(lo, 3)}_Map.tif"


def group_by_tile(lat: np.ndarray, lon: np.ndarray, tile_fn) -> dict[str, np.ndarray]:
    keys = np.array([tile_fn(a, b) for a, b in zip(lat, lon)])
    return {k: np.flatnonzero(keys == k) for k in np.unique(keys)}


def sample_points(lat: np.ndarray, lon: np.ndarray, tile_fn, fill: float = np.nan) -> np.ndarray:
    """Nearest-pixel values at the given points, reading one window per tile."""
    import rasterio
    from rasterio.windows import Window

    out = np.full(lat.shape, fill, dtype=float)
    env = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_MAX_RETRY="3", GDAL_HTTP_RETRY_DELAY="1")
    with rasterio.Env(**env):
        for url, idx in group_by_tile(lat, lon, tile_fn).items():
            try:
                ds = rasterio.open(f"/vsicurl/{url}")
            except Exception:  # noqa: BLE001  (missing tile: ocean for the DEM, etc.)
                continue
            with ds:
                rows, cols = rasterio.transform.rowcol(ds.transform, lon[idx], lat[idx])
                rows, cols = np.asarray(rows), np.asarray(cols)
                r0, r1 = max(rows.min(), 0), min(rows.max(), ds.height - 1)
                c0, c1 = max(cols.min(), 0), min(cols.max(), ds.width - 1)
                if r1 < r0 or c1 < c0:
                    continue
                a = ds.read(1, window=Window(c0, r0, c1 - c0 + 1, r1 - r0 + 1))
                ok = (rows >= r0) & (rows <= r1) & (cols >= c0) & (cols <= c1)
                vals = a[rows[ok] - r0, cols[ok] - c0].astype(float)
                if ds.nodata is not None:
                    vals[vals == ds.nodata] = fill
                out[idx[ok]] = vals
    return out
