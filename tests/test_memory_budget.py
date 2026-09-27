"""Heavy computations stay under a fixed memory budget (Render free: 512 MB).

numpy reports its allocations to tracemalloc, so the peak measured here is
the working set of the simulation arrays.
"""
import tracemalloc

import numpy as np

from simulation.api import service

LIMIT_MB = 120


def _peak_mb(fn) -> float:
    tracemalloc.start()
    try:
        fn()
        return tracemalloc.get_traced_memory()[1] / 1e6
    finally:
        tracemalloc.stop()


def test_optimizer_peak_memory_is_bounded():
    cfg = service.make_config({"placement": {"strategy": "optimized", "optimized": {"batch_scenarios": 2000, "validation_scenarios": 2000, "target_probability": 0.5}}})
    peak = _peak_mb(lambda: service.nodes_xy(cfg))
    assert peak < LIMIT_MB, f"optimizer peak {peak:.0f} MB"


def test_montecarlo_peak_memory_is_bounded():
    peak = _peak_mb(lambda: service.montecarlo({"monte_carlo": {"scenarios": 20000}, "placement": {"node_count": 100}}, save=False))
    assert peak < LIMIT_MB, f"Monte Carlo peak {peak:.0f} MB"


def test_chunking_does_not_change_results():
    a = service.montecarlo({"monte_carlo": {"scenarios": 600}}, save=False)["results"]["metrics"]
    b = service.montecarlo({"monte_carlo": {"scenarios": 600, "chunk_size": 37}}, save=False)["results"]["metrics"]
    assert a["p_detection"] == b["p_detection"] and a["median_min"] == b["median_min"]
    assert np.isclose(a["p_within"]["10"], b["p_within"]["10"])
