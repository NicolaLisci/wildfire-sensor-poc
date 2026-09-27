import numpy as np
import pytest

from simulation.config import SimConfig
from simulation.core.ignition import RiskBasedIgnition, UniformIgnition
from simulation.core.scenario import ScenarioBatch, make_scenarios
from simulation.core.terrain import RiskLayer, StudyArea
from simulation.core.weather import FixedWeather, MonteCarloWeather, draw


def _area():
    return StudyArea(39.479912, 8.571033, 1000.0)


def _road_layer(area):
    road = ("road", np.array([[-900.0, 0.0], [900.0, 0.0]]))
    return RiskLayer.from_features(area, [road], {"road": 1.0, "background": 0.05}, {"road": 100.0}, 25.0)


def test_uniform_ignitions_inside_disc():
    x, y = UniformIgnition(_area()).sample(5000, np.random.default_rng(0))
    assert np.hypot(x, y).max() <= 1000.0 and len(x) == 5000


def test_risk_based_ignitions_follow_layer():
    area = _area()
    x, y = RiskBasedIgnition(area, _road_layer(area)).sample(5000, np.random.default_rng(0))
    assert np.hypot(x, y).max() <= 1000.0
    near = (np.abs(y) < 150).mean()
    # uniform share of the band |y|<150 in the disc is ~0.19
    assert near > 0.45


def test_fixed_weather_repeats_values():
    w = FixedWeather(270.0, 8.0, 36.0, 20.0).sample(4, np.random.default_rng(0))
    assert w["wind_dir_deg"].tolist() == [270.0] * 4
    assert w["wind_speed_ms"].tolist() == [8.0] * 4


def test_vonmises_draw_in_degrees_range():
    v = draw({"type": "vonmises", "mu_deg": 350.0, "kappa": 4.0}, 5000, np.random.default_rng(0))
    assert v.min() >= 0.0 and v.max() < 360.0
    # mass concentrated around 350 (wraps around 0)
    d = (v - 350.0 + 180.0) % 360.0 - 180.0
    assert abs(np.median(d)) < 5.0


def test_distribution_clipping():
    mc = MonteCarloWeather(
        {"type": "uniform", "low": 0, "high": 360},
        {"type": "normal", "mu": 0.0, "sigma": 5.0},
        {"type": "normal", "mu": 30, "sigma": 4},
        {"type": "normal", "mu": 50, "sigma": 200},
    )
    w = mc.sample(2000, np.random.default_rng(0))
    assert w["wind_speed_ms"].min() >= 0.0
    assert w["rh_pct"].min() >= 0.0 and w["rh_pct"].max() <= 100.0


def test_unknown_distribution_rejected():
    with pytest.raises(ValueError):
        draw({"type": "cauchy"}, 3, np.random.default_rng(0))


def test_same_seed_same_batch():
    cfg = SimConfig.from_dict({"weather": {"model": "monte_carlo"}}).values()
    area = _area()
    a = make_scenarios(cfg, area, None, 100, np.random.default_rng(7))
    b = make_scenarios(cfg, area, None, 100, np.random.default_rng(7))
    assert isinstance(a, ScenarioBatch) and a.n == 100
    assert np.array_equal(a.ix, b.ix) and np.array_equal(a.wind_dir_deg, b.wind_dir_deg)


def test_risk_based_requires_layer():
    cfg = SimConfig.from_dict({"ignition": {"model": "risk_based"}}).values()
    area = _area()
    batch = make_scenarios(cfg, area, _road_layer(area), 50, np.random.default_rng(0))
    assert batch.n == 50
    with pytest.raises(ValueError):
        make_scenarios(cfg, area, None, 5, np.random.default_rng(0))
