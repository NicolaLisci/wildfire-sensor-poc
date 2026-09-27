import numpy as np
import pytest

from simulation.api import service


@pytest.mark.parametrize("cfg", [
    {"monte_carlo": {"scenarios": 600}},
    {"monte_carlo": {"scenarios": 600}, "radio": {"path_loss_exponent": 4.2}, "area": {"radius_m": 2000}, "placement": {"node_count": 30}},
])
def test_failure_shares_sum_to_the_missing_end_to_end_mass(cfg):
    r = service.montecarlo(cfg, save=False)["results"]
    m, f = r["metrics"], r["failures"]
    e2e = m["p_alert_within_target"]
    s = f["share"]
    assert s["no_detection"] + s["late"] + s["radio"] == pytest.approx(1.0 - e2e, abs=1e-9)
    assert s["no_detection"] == pytest.approx(1.0 - m["p_detection"], abs=1e-9)
    assert s["late"] == pytest.approx(m["p_detection"] - m["p_within"]["10"], abs=1e-9)
    if 1.0 - e2e > 0:
        assert sum(f["of_failures"].values()) == pytest.approx(1.0, abs=1e-9)
    fn = r["funnel"]
    assert fn["end_to_end"] == e2e and fn["detection_within_target"] == m["p_within"]["10"]


def test_weak_radio_shows_up_as_radio_failures():
    good = service.montecarlo({"monte_carlo": {"scenarios": 400}, "area": {"radius_m": 2500}, "placement": {"node_count": 40}}, save=False)["results"]["failures"]["share"]["radio"]
    bad = service.montecarlo({"monte_carlo": {"scenarios": 400}, "area": {"radius_m": 2500}, "placement": {"node_count": 40}, "radio": {"path_loss_exponent": 4.5}}, save=False)["results"]["failures"]["share"]["radio"]
    assert bad > good + 0.05


def test_failure_map_has_the_heatmap_grid():
    r = service.montecarlo({"monte_carlo": {"scenarios": 400}}, save=False)["results"]
    fm, hm = r["failure_map"], r["heatmap"]
    assert set(fm["causes"]) == {"no_detection", "late", "radio"}
    for c in fm["causes"]:
        assert np.array(fm["share"][c], dtype=float).shape == np.array(hm["p"], dtype=float).shape


def test_main_risks_follow_provenance():
    r = service.montecarlo({"monte_carlo": {"scenarios": 200}}, save=False)["results"]
    keys = [x["key"] for x in r["risks"]]
    assert "sensor_not_calibrated" in keys and "ground_fraction_assumed" in keys and "radio_flat_terrain" in keys
    measured = {"sensors": {"pms": {"gain": {"value": 1.0, "provenance": "measured", "source": "field test"},
                                    "noise_sigma_ug_m3": {"value": 3.0, "provenance": "measured", "source": "field test"}}},
                "plume": {"ground_fraction": {"value": 0.02, "provenance": "measured", "source": "burn test"}}}
    keys2 = [x["key"] for x in service.montecarlo({**measured, "monte_carlo": {"scenarios": 200}}, save=False)["results"]["risks"]]
    assert "sensor_not_calibrated" not in keys2 and "ground_fraction_assumed" not in keys2
