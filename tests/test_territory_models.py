import numpy as np
import pytest

from simulation.config import SimConfig
from simulation.core.fire import SimpleSpreadModel
from simulation.core.radio import SimpleLoRaLink, TerrainLoRaLink, knife_edge_loss_db
from simulation.core.scenario import ScenarioBatch, make_scenarios
from simulation.core.site import Site, SiteLayer
from simulation.core.terrain import StudyArea

AREA = StudyArea(39.479912, 8.571033, 1000.0)


def _batch(n=2, factor=None):
    b = ScenarioBatch(np.zeros(n), np.zeros(n), np.full(n, 270.0), np.full(n, 5.0), np.full(n, 30.0), np.full(n, 30.0), factor)
    return b


def test_ros_factor_speeds_up_emission_and_one_is_neutral():
    fire = SimpleSpreadModel(0.05, 1.5, 12.0, 600.0, 20000.0)
    t = np.array([0.0, 300.0, 600.0])
    base = fire.emission_rate(t, _batch())
    same = fire.emission_rate(t, _batch(factor=np.ones(2)))
    fast = fire.emission_rate(t, _batch(factor=np.array([1.0, 2.0])))
    assert np.array_equal(base, same)
    assert fast[1, 1] > fast[0, 1] and fire.radius_m(t, _batch(factor=np.array([2.0, 2.0]))).max() >= fire.radius_m(t).max()


def _landcover(value_left, value_right):
    xs = np.arange(-1200.0, 1201.0, 20.0)
    gx, _ = np.meshgrid(xs, xs)
    return SiteLayer(xs, xs, np.where(gx < 0, value_left, value_right).astype(np.int16), "test")


def test_ignitions_only_on_burnable_land_and_class_factors():
    v = SimConfig.from_dict({"fire": {"fuel_model": "landcover"}}).values()
    site = Site(landcover=_landcover(80, 30))  # water west, grassland east
    b = make_scenarios(v, AREA, None, 400, np.random.default_rng(0), site=site)
    assert (b.ix > -10.0 - 1e-9).all()  # the grassland pixel centred on x = 0 spans [-10, 10] m
    assert np.allclose(b.ros_factor, v["fire"]["fuel_ros_factor"]["grassland"])


def test_slope_effect_uses_dem():
    v = SimConfig.from_dict({"fire": {"slope_effect": True}}).values()
    xs = np.arange(-1500.0, 1501.0, 30.0)
    gx, gy = np.meshgrid(xs, xs)
    flat = make_scenarios(v, AREA, None, 100, np.random.default_rng(0), site=Site(dem=SiteLayer(xs, xs, np.zeros_like(gx), "t")))
    steep = make_scenarios(v, AREA, None, 100, np.random.default_rng(0), site=Site(dem=SiteLayer(xs, xs, 0.3 * gx, "t")))
    assert np.allclose(flat.ros_factor, 1.0) and (steep.ros_factor > 2.0).all()


def test_knife_edge_loss_reference_values():
    assert knife_edge_loss_db(np.array([-1.0]))[0] == 0.0
    assert knife_edge_loss_db(np.array([0.0]))[0] == pytest.approx(6.03, abs=0.05)
    l = knife_edge_loss_db(np.array([0.0, 1.0, 2.0, 5.0]))
    assert np.all(np.diff(l) > 0)


def test_terrain_radio_equals_simple_on_flat_ground_and_drops_behind_a_ridge():
    r = SimConfig.from_dict({}).values()["radio"]
    xs = np.arange(-3000.0, 3001.0, 30.0)
    gx, gy = np.meshgrid(xs, xs)
    nodes = np.array([[1500.0, 0.0], [-800.0, 0.0]])
    gw = np.zeros(2)
    simple = SimpleLoRaLink(**r).delivery_probability(nodes, gw)
    flat = TerrainLoRaLink(SiteLayer(xs, xs, np.zeros_like(gx), "t"), **r).delivery_probability(nodes, gw)
    assert np.allclose(flat, simple)
    ridge = np.where(np.abs(gx - 700.0) < 60.0, 120.0, 0.0)  # 120 m wall between gateway and node 0
    blocked = TerrainLoRaLink(SiteLayer(xs, xs, ridge, "t"), **r).delivery_probability(nodes, gw)
    assert blocked[0] < simple[0] - 0.2 and blocked[1] == pytest.approx(simple[1])


def test_sibiri_run_with_all_territory_data_reports_its_sources():
    from simulation.api import service

    cfg = {"fire": {"fuel_model": "landcover", "slope_effect": True}, "radio": {"model": "terrain_lora"}, "ignition": {"model": "risk_based", "fire_history": True},
           "weather": {"model": "era5"}, "monte_carlo": {"scenarios": 300}}
    r = service.montecarlo(cfg, save=False)["results"]
    ids = {d["source_id"] for d in r["data_sources"]}
    assert {"COP-DEM-30", "ESA-WC-2021", "EFFIS-BA", "ERA5-LAND-TS"} <= ids
    assert "radio_flat_terrain" not in [x["key"] for x in r["risks"]]
