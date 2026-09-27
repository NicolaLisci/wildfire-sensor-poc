"""V1 command line: run a YAML config, save the run record, print metrics.

    python simulation/simulator.py --config simulation/configs/sibiri_v1.yaml \\
        --scenarios 10000 --nodes 30 --placement hex --set weather.model=monte_carlo
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np
import yaml

from simulation.config import load_config
from simulation.core.factory import study_area
from simulation.core.monte_carlo import RESULTS_DIR, MonteCarloRunner, save_run
from simulation.core.terrain import build_risk_layer
from simulation.optimization.placement import STRATEGIES, optimize_greedy, place


def _set(d: dict, dotted: str, raw: str) -> None:
    keys = dotted.split(".")
    for k in keys[:-1]:
        d = d.setdefault(k, {})
    d[keys[-1]] = yaml.safe_load(raw)


def build_overrides(args) -> dict:
    o: dict = {}
    if args.scenarios:
        _set(o, "monte_carlo.scenarios", str(args.scenarios))
    if args.nodes:
        _set(o, "placement.node_count", str(args.nodes))
    if args.placement:
        _set(o, "placement.strategy", args.placement)
    if args.seed is not None:
        _set(o, "seed", str(args.seed))
    for item in args.set or []:
        k, _, v = item.partition("=")
        _set(o, k, v)
    return o


def _merge(base: dict, over: dict) -> dict:
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict) and not {"value", "provenance"} <= set(base[k]):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Wildfire sensor network simulator V1 (parametric models, not a prediction)")
    ap.add_argument("--config", default="simulation/configs/sibiri_v1.yaml")
    ap.add_argument("--scenarios", type=int)
    ap.add_argument("--nodes", type=int)
    ap.add_argument("--placement", choices=STRATEGIES)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--set", action="append", metavar="dotted.key=value", help="override any config value")
    ap.add_argument("--out", default=RESULTS_DIR)
    ap.add_argument("--label", default="cli")
    args = ap.parse_args(argv)

    base = load_config(args.config).resolved()
    cfg = type(load_config(args.config)).from_dict(_merge(base, build_overrides(args)))
    v = cfg.values()
    area = study_area(v)
    rng = np.random.default_rng(int(v["seed"]))
    need_risk = v["ignition"]["model"] == "risk_based" or v["placement"]["strategy"] == "risk_based"
    risk = build_risk_layer(area, v) if need_risk else None
    g = (v["radio"]["gateway_lat"], v["radio"]["gateway_lon"])
    gw = np.zeros(2) if None in g else np.array(area.frame.to_xy(*g))

    out_extra = {}
    strategy = v["placement"]["strategy"]
    if strategy == "optimized":
        nodes, trace = optimize_greedy(cfg, area, risk, gw, rng)
        out_extra["optimizer_trace"] = trace
    else:
        nodes = place(strategy, int(v["placement"]["node_count"]), area, rng, risk, v["placement"]["manual_nodes"], float(v["placement"]["min_distance_m"]))

    result = MonteCarloRunner(cfg, nodes, gw, risk).run()
    run_id = save_run(result, cfg, nodes, gw, out_dir=args.out, label=args.label)
    print(json.dumps({"run_id": run_id, "metrics": result.metrics, "cost": result.cost, **out_extra}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
