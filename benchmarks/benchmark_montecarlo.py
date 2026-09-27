"""Reproducible Monte Carlo benchmark with a per-stage time breakdown.

    .venv/bin/python benchmarks/benchmark_montecarlo.py            # all cases
    .venv/bin/python benchmarks/benchmark_montecarlo.py --case worst --profile

Stages are timed by wrapping the pipeline functions (no code changes in the
simulator); the wrappers add negligible overhead at this granularity.
"""
from __future__ import annotations

import argparse
import cProfile
import json
import pstats
import resource
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from simulation.api import service  # noqa: E402

CASES = {
    "small": {"monte_carlo": {"scenarios": 1000}, "placement": {"node_count": 25}},
    "medium": {"monte_carlo": {"scenarios": 10000}, "placement": {"node_count": 25}},
    "worst": {"monte_carlo": {"scenarios": 10000}, "placement": {"node_count": 100}, "area": {"radius_m": 3000}, "weather": {"model": "monte_carlo"}},
}

TIMES: dict[str, float] = defaultdict(float)


def _wrap(obj, name, label):
    fn = getattr(obj, name)

    def timed(*a, **kw):
        t0 = time.perf_counter()
        try:
            return fn(*a, **kw)
        finally:
            TIMES[label] += time.perf_counter() - t0

    setattr(obj, name, timed)


def instrument():
    from simulation.core import detection, monte_carlo, noise, plume, scenario, sensors

    _wrap(plume.ParametricPlumeModel, "concentration", "plume concentration")
    _wrap(noise.NoiseSource, "normal", "noise")
    _wrap(sensors, "first_order_response", "sensor lag (first_order_response)")
    _wrap(sensors, "sample_and_hold", "sample and hold")
    _wrap(sensors.NodeSensorModel, "readings", "sensor readings (total, incl. noise/lag)")
    _wrap(sensors.NodeSensorModel, "anomaly_score", "anomaly score")
    _wrap(detection, "first_detection_time", "first detection")
    _wrap(monte_carlo.MonteCarloRunner, "_aggregate", "aggregate")
    _wrap(scenario, "make_scenarios", "scenario generation")
    monte_carlo.make_scenarios = scenario.make_scenarios  # the runner imported it by name
    detection.first_detection_time = detection.first_detection_time


def run(case: str) -> dict:
    TIMES.clear()
    t0 = time.perf_counter()
    res = service.montecarlo(CASES[case], save=False)["results"]
    total = time.perf_counter() - t0
    m = res["metrics"]
    return {"case": case, "total_s": round(total, 3), "p_within_10": m["p_within"]["10"], "p_detection": m["p_detection"], "median_min": m["median_min"],
            "stages_s": {k: round(v, 3) for k, v in sorted(TIMES.items(), key=lambda kv: -kv[1])},
            "max_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1e6 if sys.platform == "darwin" else 1e3), 1)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", choices=list(CASES) + ["all"], default="all")
    ap.add_argument("--profile", action="store_true", help="cProfile the case and print the top functions")
    ap.add_argument("--no-stages", action="store_true", help="skip the stage wrappers (pure timing)")
    args = ap.parse_args()
    if not args.no_stages:
        instrument()
    cases = list(CASES) if args.case == "all" else [args.case]
    for c in cases:
        if args.profile:
            pr = cProfile.Profile()
            pr.enable()
            out = run(c)
            pr.disable()
            print(json.dumps(out, indent=2))
            pstats.Stats(pr).sort_stats("tottime").print_stats(15)
        else:
            print(json.dumps(run(c), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
