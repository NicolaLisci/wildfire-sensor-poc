import numpy as np

from simulation.core.historical import evaluate
from simulation.core.terrain import StudyArea


def test_historical_proxy_coverage():
    area = StudyArea(39.48, 8.57, 3000.0)
    frame = area.frame
    lat0, lon0 = frame.to_latlon(np.array([0.0, 500.0, 1500.0]), np.array([0.0, 0.0, 0.0]))
    events = [
        {"id": str(i), "year": 2020 + i, "lat": float(lat0[i]), "lon": float(lon0[i])}
        for i in range(3)
    ]
    result = evaluate(events, area, np.array([[0.0, 0.0], [1000.0, 0.0]]), 550.0)
    assert result["events"] == 3
    assert result["covered"] == 3
    assert result["coverage_share"] == 1.0
    assert result["metric"] == "representative_point_proxy_coverage"


def test_historical_zero_nodes():
    area = StudyArea(39.48, 8.57, 3000.0)
    events = [{"id": "x", "year": 2025, "lat": 39.48, "lon": 8.57}]
    result = evaluate(events, area, np.zeros((0, 2)), 100.0)
    assert result["events"] == 1
    assert result["covered"] == 0
    assert result["median_nearest_node_m"] is None
