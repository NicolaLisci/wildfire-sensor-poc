"""Study area and optional terrain layers.

V1 ships one layer, the ignition risk raster, built from OSM features
(roads, buildings, agricultural land) or from a synthetic fallback. DEM,
slope, aspect, fuel and historical fire density are declared future
layers: the simulator must keep working without them.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Literal

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

from simulation.geo import LocalFrame, square_grid

FeatureKind = Literal["road", "building", "agri"]
Feature = tuple[str, np.ndarray]  # (kind, xy[k, 2] in local metres)


@dataclass(frozen=True)
class StudyArea:
    center_lat: float
    center_lon: float
    radius_m: float

    @property
    def frame(self) -> LocalFrame:
        return LocalFrame(self.center_lat, self.center_lon)

    @property
    def area_km2(self) -> float:
        return float(np.pi * self.radius_m**2 / 1e6)

    def contains(self, x, y) -> np.ndarray:
        return np.hypot(np.asarray(x), np.asarray(y)) <= self.radius_m


class RiskLayer:
    """Normalised ignition-risk raster on a square grid over the disc."""

    def __init__(self, xs: np.ndarray, ys: np.ndarray, values: np.ndarray, provenance: str):
        self.xs, self.ys, self.values, self.provenance = xs, ys, values, provenance
        self._cell = float(xs[1] - xs[0]) if len(xs) > 1 else 1.0

    @property
    def grid(self):
        return self.xs, self.ys, self.values

    def sample(self, x, y) -> np.ndarray:
        """Bilinear sample; outside the raster returns the background edge."""
        col = (np.asarray(x, dtype=float) - self.xs[0]) / self._cell
        row = (np.asarray(y, dtype=float) - self.ys[0]) / self._cell
        return map_coordinates(self.values, [row, col], order=1, mode="nearest")

    @classmethod
    def from_features(cls, area: StudyArea, features: list[Feature], weights: dict, scales: dict, cell_m: float = 25.0) -> "RiskLayer":
        xs, ys, _, _ = square_grid(area.radius_m, cell_m)
        gx, gy = np.meshgrid(xs, ys)
        pts = np.column_stack([gx.ravel(), gy.ravel()])
        acc = np.full(pts.shape[0], float(weights.get("background", 0.0)))
        for kind in ("road", "building", "agri", "fire"):
            w = float(weights.get(kind, 0.0))
            if w <= 0:
                continue
            xy = [_densify(f, cell_m / 2.0) for k, f in features if k == kind]
            if not xy:
                continue
            tree = cKDTree(np.vstack(xy))
            d, _ = tree.query(pts, k=1)
            acc += w * np.exp(-(d**2) / (2.0 * float(scales.get(kind, 150.0)) ** 2))
        values = acc.reshape(gy.shape)
        values = values / values.max() if values.max() > 0 else values
        return cls(xs, ys, values, "features")

    @classmethod
    def synthetic(cls, area: StudyArea, rng: np.random.Generator, cell_m: float = 25.0, weights: dict | None = None, scales: dict | None = None) -> "RiskLayer":
        """Two random tracks through the disc and one cluster of buildings.
        Declared assumption used only when no OSM file is available."""
        r = area.radius_m
        feats: list[Feature] = []
        for _ in range(2):
            a = rng.random() * np.pi
            off = rng.uniform(-0.4, 0.4) * r
            d = np.array([np.cos(a), np.sin(a)])
            n = np.array([-d[1], d[0]])
            feats.append(("road", np.array([-r * d + off * n, r * d + off * n])))
        c = rng.uniform(-0.5, 0.5, 2) * r
        feats.append(("building", c + rng.normal(0, 60, (10, 2))))
        layer = cls.from_features(area, feats, weights or {"road": 1.0, "building": 1.0, "background": 0.2}, scales or {"road": 150.0, "building": 150.0}, cell_m)
        layer.provenance = "assumed/synthetic"
        return layer


def _densify(xy: np.ndarray, step: float) -> np.ndarray:
    """Points along a polyline every ``step`` metres (plus the vertices)."""
    xy = np.asarray(xy, dtype=float)
    if len(xy) < 2:
        return xy
    out = [xy[0]]
    for a, b in zip(xy[:-1], xy[1:]):
        seg = np.hypot(*(b - a))
        n = max(int(seg // step), 1)
        out.extend(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.vstack(out)


def load_osm_features(path: str, frame: LocalFrame) -> list[Feature]:
    with open(path, encoding="utf-8") as fh:
        gj = json.load(fh)
    feats: list[Feature] = []
    for f in gj.get("features", []):
        kind = f.get("properties", {}).get("kind")
        geom = f.get("geometry", {})
        if kind not in ("road", "building", "agri"):
            continue
        coords = geom["coordinates"][0] if geom.get("type") == "Polygon" else geom.get("coordinates", [])
        if not coords:
            continue
        lon = np.array([c[0] for c in coords])
        lat = np.array([c[1] for c in coords])
        x, y = frame.to_xy(lat, lon)
        feats.append((kind, np.column_stack([x, y])))
    return feats


def osm_provenance(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh).get("provenance", {})


DEFAULT_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "sibiri")
OSM_CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "osm_cache")
DOWNLOAD_MARGIN_M = 500.0


def _bundled_covers(path: str, area: StudyArea) -> bool:
    """True when the bundled file's query disc contains the whole study disc."""
    prov = osm_provenance(path)
    c, r = prov.get("query_center"), prov.get("query_radius_m")
    if not c or not r:
        return False
    x, y = area.frame.to_xy(c[0], c[1])
    return float(np.hypot(x, y)) + area.radius_m <= float(r) + 1.0


def _cache_path(area: StudyArea, radius: float) -> str:
    return os.path.join(OSM_CACHE_DIR, f"{area.center_lat:.4f}_{area.center_lon:.4f}_{int(radius)}.geojson")


def osm_geojson_for(area: StudyArea, fetch=None) -> tuple[str | None, str]:
    """Path of a GeoJSON covering the area: bundled, cached or freshly downloaded.

    Returns ``(path, "")`` or ``(None, reason)`` when nothing could be obtained.
    """
    bundled = os.path.join(DEFAULT_DATA_DIR, "osm_features.geojson")
    if os.path.exists(bundled) and _bundled_covers(bundled, area):
        return bundled, ""
    radius = area.radius_m + DOWNLOAD_MARGIN_M
    cached = _cache_path(area, radius)
    if os.path.exists(cached):
        return cached, ""
    if fetch is None:
        from simulation.sources.osm import fetch_features as fetch
    try:
        gj = fetch(area.center_lat, area.center_lon, radius)
    except Exception as e:  # noqa: BLE001
        return None, f"OSM download failed: {e}"
    os.makedirs(OSM_CACHE_DIR, exist_ok=True)
    with open(cached, "w", encoding="utf-8") as fh:
        json.dump(gj, fh)
    return cached, ""


def build_risk_layer(area: StudyArea, cfg_values: dict, data_dir: str | None = None, rng: np.random.Generator | None = None, fetch=None, fires: list | None = None) -> RiskLayer:
    """Risk raster from OSM features (bundled, cached or downloaded), synthetic otherwise.

    ``data_dir`` forces a directory holding ``osm_features.geojson`` (tests);
    without it the location decides where the features come from.
    """
    ign = cfg_values.get("ignition", {})
    weights = ign.get("risk_weights", {"road": 1.0, "building": 1.0, "agri": 0.5, "background": 0.2})
    scales = ign.get("risk_scales", {"road": 150.0, "building": 150.0, "agri": 200.0})
    cell = float(cfg_values.get("area", {}).get("risk_cell_m", 25.0))
    if data_dir is not None:
        path = os.path.join(data_dir, "osm_features.geojson")
        path, reason = (path, "") if os.path.exists(path) else (None, "no OSM file in data_dir")
    else:
        path, reason = osm_geojson_for(area, fetch)
    fire_feats = []
    for fz in fires or []:
        for ring in fz["rings"]:
            lon = np.array([c[0] for c in ring]); lat = np.array([c[1] for c in ring])
            x, y = area.frame.to_xy(lat, lon)
            fire_feats.append(("fire", np.column_stack([np.atleast_1d(x), np.atleast_1d(y)])))
    if path:
        feats = load_osm_features(path, area.frame) + fire_feats
        if feats:
            layer = RiskLayer.from_features(area, feats, weights, scales, cell)
            layer.provenance = "OpenStreetMap features (" + str(osm_provenance(path).get("source_id", "OSM")) + ")" + (" + EFFIS burnt areas" if fire_feats else "")
            return layer
        reason = "no roads, buildings or farmland in OSM for this area"
    layer = RiskLayer.synthetic(area, rng or np.random.default_rng(0), cell, weights, scales)
    layer.provenance = f"assumed/synthetic ({reason})" if reason else "assumed/synthetic"
    return layer
