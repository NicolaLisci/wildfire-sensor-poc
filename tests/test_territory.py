"""Territory data: tiles, sampling, slope, EFFIS parsing (no network)."""
import json

import numpy as np
import pytest

from simulation.core.site import SiteLayer, slope_factor
from simulation.sources import effis, rasters


def test_tile_names():
    assert rasters.dem_tile(39.48, 8.57).endswith("Copernicus_DSM_COG_10_N39_00_E008_00_DEM/Copernicus_DSM_COG_10_N39_00_E008_00_DEM.tif")
    assert rasters.dem_tile(-33.9, -70.6).endswith("Copernicus_DSM_COG_10_S34_00_W071_00_DEM/Copernicus_DSM_COG_10_S34_00_W071_00_DEM.tif")
    assert rasters.worldcover_tile(39.48, 8.57).endswith("ESA_WorldCover_10m_2021_v200_N39E006_Map.tif")
    assert rasters.worldcover_tile(-1.2, -60.1).endswith("ESA_WorldCover_10m_2021_v200_S03W063_Map.tif")


def test_points_are_grouped_by_tile():
    lat = np.array([38.99, 39.01, 39.5, 40.2])
    lon = np.array([8.5, 8.5, 9.1, 8.9])
    groups = rasters.group_by_tile(lat, lon, rasters.dem_tile)
    assert sum(len(i) for i in groups.values()) == 4 and len(groups) == 4


def test_slope_and_elevation_on_a_synthetic_plane():
    xs = np.arange(-500.0, 501.0, 30.0)
    gx, gy = np.meshgrid(xs, xs)
    layer = SiteLayer(xs, xs, 100.0 + 0.1 * gx, "test")  # 10 % grade towards east
    assert layer.sample(np.array([0.0]), np.array([0.0]))[0] == pytest.approx(100.0, abs=1e-6)
    s = layer.slope_deg(np.array([0.0, 200.0]), np.array([0.0, -100.0]))
    assert np.allclose(s, np.degrees(np.arctan(0.1)), atol=0.2)


def test_slope_factor_follows_fbp_and_is_capped():
    assert slope_factor(np.array([0.0]))[0] == 1.0
    assert slope_factor(np.array([20.0]))[0] == pytest.approx(np.exp(3.533 * np.tan(np.radians(20.0)) ** 1.2))
    assert slope_factor(np.array([60.0]))[0] == 5.0


def test_effis_parsing(tmp_path):
    gj = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"FIREDATE": "2021-07-24 00:00:00", "AREA_HA": "1250", "COMMUNE": "Arbus"},
         "geometry": {"type": "Polygon", "coordinates": [[[8.5, 39.4], [8.6, 39.4], [8.6, 39.5], [8.5, 39.4]]]}},
        {"type": "Feature", "properties": {"FIREDATE": "2019-08-01 00:00:00", "AREA_HA": "40", "COMMUNE": "Gonnosfanadiga"},
         "geometry": {"type": "MultiPolygon", "coordinates": [[[[8.7, 39.5], [8.72, 39.5], [8.72, 39.52], [8.7, 39.5]]]]}}]}
    fires = effis.parse(gj)
    assert [f["year"] for f in fires] == [2021, 2019] and fires[0]["area_ha"] == 1250.0
    assert len(fires[1]["rings"][0]) == 4
    s = effis.summary(fires, 39.45, 8.55)
    assert s["count"] == 2 and s["total_ha"] == 1290.0 and s["years"] == [2019, 2021]
