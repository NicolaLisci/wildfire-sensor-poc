"""Golden values computed on macOS arm64 (2026-09-27, MODEL_VERSION 1.2.0).

CI runs them on Linux x86_64: they pin that the same config and seed give
the same numbers on different machines (spec §18). If a model change moves
them, bump MODEL_VERSION and regenerate on purpose.
"""
import pytest

from simulation.api import service

GOLDEN = [
    ({"monte_carlo": {"scenarios": 400}}, (0.995, 0.585, 8.0)),
    ({"monte_carlo": {"scenarios": 400}, "weather": {"model": "monte_carlo"}, "sensors": {"node_type": "pms5003"}}, (0.9525, 0.66, 6.0)),
]


@pytest.mark.parametrize("cfg,expected", GOLDEN)
def test_same_numbers_on_every_platform(cfg, expected):
    m = service.montecarlo(cfg, save=False)["results"]["metrics"]
    assert (m["p_detection"], m["p_within"]["10"], m["median_min"]) == expected
