import numpy as np
import pytest

from simulation.core.stats import mean_ci, wilson


def test_wilson_known_values():
    # Wilson 95 % for 84/100: 0.7549 - 0.9000 (standard reference values)
    lo, hi = wilson(84, 100)
    assert lo == pytest.approx(0.7549, abs=1e-3) and hi == pytest.approx(0.9000, abs=1e-3)
    lo, hi = wilson(0, 50)
    assert lo == 0.0 and hi == pytest.approx(0.0714, abs=1e-3)
    assert wilson(0, 0) == (0.0, 1.0)


def test_interval_contains_estimate_and_shrinks():
    w1 = wilson(300, 1000)
    w2 = wilson(3000, 10000)
    assert w1[0] < 0.3 < w1[1] and (w2[1] - w2[0]) < (w1[1] - w1[0])


def test_mean_ci_uses_wilson_for_binary_and_normal_otherwise():
    x = np.array([1.0] * 84 + [0.0] * 16)
    assert mean_ci(x) == pytest.approx(wilson(84, 100))
    y = np.array([0.9, 0.95, 0.85, 1.0, 0.8] * 40)
    lo, hi = mean_ci(y)
    assert lo < y.mean() < hi and 0.0 <= lo and hi <= 1.0


def test_montecarlo_reports_ci95():
    from simulation.api import service

    m = service.montecarlo({"monte_carlo": {"scenarios": 400}}, save=False)["results"]["metrics"]
    ci = m["ci95"]
    lo, hi = ci["p_within"]["10"]
    assert lo <= m["p_within"]["10"] <= hi
    assert ci["p_detection"][0] <= m["p_detection"] <= ci["p_detection"][1]
    assert ci["p_alert_within_target"][0] <= m["p_alert_within_target"] <= ci["p_alert_within_target"][1]
