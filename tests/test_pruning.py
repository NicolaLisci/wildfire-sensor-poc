"""Skipping fire-sensor pairs that cannot alert must not change results."""
import numpy as np
import pytest

from simulation.api import service
from simulation.config import SimConfig
from simulation.core.detection import score_upper_bound
from simulation.core.factory import build_models, study_area
from simulation.core.scenario import make_scenarios
from simulation.core.noise import scenario_rng
from simulation.optimization.placement import place

CASES = [
    {"monte_carlo": {"scenarios": 600}},
    {"monte_carlo": {"scenarios": 600}, "weather": {"model": "monte_carlo"}, "area": {"radius_m": 3000}, "placement": {"node_count": 60}},
    {"monte_carlo": {"scenarios": 400}, "weather": {"model": "monte_carlo"}, "sensors": {"node_type": "pms5003", "fusion": {"persistence_samples": 1}}},
    {"monte_carlo": {"scenarios": 400}, "sensors": {"node_type": "bme688"}, "weather": {"wind_speed_ms": 0.2}},
    {"monte_carlo": {"scenarios": 400}, "fire": {"fuel_model": "landcover", "slope_effect": True}, "radio": {"model": "terrain_lora"}, "weather": {"model": "era5"}, "area": {"radius_m": 2500}, "placement": {"node_count": 50}},
]


@pytest.mark.parametrize("cfg", CASES)
def test_results_identical_with_and_without_pruning(cfg, monkeypatch):
    monkeypatch.setenv("SIM_PRUNE", "off")
    full = service.montecarlo(cfg, save=False)["results"]
    monkeypatch.setenv("SIM_PRUNE", "on")
    pruned = service.montecarlo(cfg, save=False)["results"]
    assert pruned["metrics"] == full["metrics"]
    assert pruned["node_contribution"] == full["node_contribution"]
    assert pruned["latency_hist"] == full["latency_hist"]


def test_bound_is_above_the_noise_free_score():
    v = SimConfig.from_dict({"weather": {"model": "monte_carlo"}, "area": {"radius_m": 2000}, "sensors": {"pms": {"noise_sigma_ug_m3": 0.0}, "bme": {"noise_sigma": 0.0}}}).values()
    area = study_area(v)
    models = build_models(v, area)
    batch = make_scenarios(v, area, None, 150, scenario_rng(1))
    nodes = place("hex", 40, area, np.random.default_rng(0))
    conc = models.smoke.concentration(batch, nodes, models.t, models.fire)
    score = models.sensor.anomaly_score(models.sensor.readings(conc, models.t, np.random.default_rng(0)), models.t)
    bound = score_upper_bound(v, models, batch, nodes)
    assert np.all(score.max(axis=-1) <= bound + 1e-9)
    assert (bound < 0.3).mean() > 0.3  # the bound is tight enough to skip many pairs on a 2 km area
