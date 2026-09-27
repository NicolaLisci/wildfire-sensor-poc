"""Decision-support analyses: tornado sensitivity, validation priorities,
parameter-uncertainty propagation (spec 2026-09-27-decision-support §6)."""
from __future__ import annotations

import copy

import numpy as np

METRIC = "p_alert_within_target"
WEIGHT = {"assumed": 1.0, "literature": 0.5, "simulated": 0.5, "measured": 0.2}

# what to measure to replace each assumption (English keys, translated in the UI)
EXPERIMENTS = {
    "plume.ground_fraction": "Measure ground-level smoke next to controlled burns at several distances",
    "sensors.pms.gain": "Co-locate PMS5003 with a reference PM2.5 monitor in real smoke",
    "sensors.pms.pm_threshold_ug_m3": "Record outdoor PM2.5 background and variability over a season",
    "sensors.bme.voc_threshold": "Log BME688 gas readings in smoke and in clean air",
    "fire.ros_ms": "Use local fire reports or fire-behaviour tables for the fuel type",
    "radio.path_loss_exponent": "Run a LoRa range test across the study area",
    "radio.shadowing_sigma_db": "Repeat the LoRa range test at many points to estimate variability",
}


def _set(d: dict, dotted: str, value) -> dict:
    d = copy.deepcopy(d)
    cur = d
    keys = dotted.split(".")
    for k in keys[:-1]:
        cur = cur.setdefault(k, {})
    cur[keys[-1]] = value
    return d


def _provenance(resolved: dict, dotted: str) -> str:
    cur = resolved
    for k in dotted.split("."):
        cur = cur[k]
    return cur.get("provenance", "assumed")


def priority_level(effect: float, provenance: str) -> str:
    score = abs(effect) * WEIGHT.get(provenance, 1.0)
    return "HIGH" if score >= 0.10 else "MEDIUM" if score >= 0.03 else "LOW"


def _metric(partial, nodes, gateway, scenarios, progress=None) -> float:
    from simulation.api import service

    return service.montecarlo(partial, nodes, gateway, save=False, n_scenarios=int(scenarios), progress=progress)["results"]["metrics"][METRIC]


def _step(progress, i, steps, per):
    if not progress:
        return None
    return lambda p: progress({"phase": "analysis", "step": i + 1, "steps": steps, "done": i * per + p.get("done", 0), "total": steps * per})


def tornado(partial: dict, nodes=None, gateway=None, scenarios: int = 1000, progress=None) -> dict:
    """Effect of each uncertain assumption (low vs high, others at base) on the
    end-to-end alert metric, with common random numbers (same seed)."""
    from simulation.api import service

    cfg = service.make_config(partial)
    ranges = cfg.values()["uncertainty"]["ranges"]
    resolved = cfg.resolved()
    steps = 1 + 2 * len(ranges)
    base = _metric(partial, nodes, gateway, scenarios, _step(progress, 0, steps, scenarios))
    rows = []
    for i, (param, rg) in enumerate(ranges.items()):
        lo = _metric(_set(partial, param, rg["low"]), nodes, gateway, scenarios, _step(progress, 1 + 2 * i, steps, scenarios))
        hi = _metric(_set(partial, param, rg["high"]), nodes, gateway, scenarios, _step(progress, 2 + 2 * i, steps, scenarios))
        prov = _provenance(resolved, param)
        effect = hi - lo
        rows.append({"parameter": param, "low": rg["low"], "high": rg["high"], "metric_low": lo, "metric_high": hi, "effect": effect,
                     "provenance": prov, "priority": priority_level(effect, prov), "experiment": EXPERIMENTS.get(param, "Measure this parameter in the field")})
    rows.sort(key=lambda r: -abs(r["effect"]))
    return {"metric": METRIC, "base": base, "scenarios": int(scenarios), "rows": rows}


def robustness(partial: dict, nodes=None, gateway=None, sets: int = 16, scenarios: int = 500, progress=None) -> dict:
    """Outer parameter sets (Latin-hypercube in the declared ranges) x inner
    scenario Monte Carlo with the same scenario seed."""
    from simulation.api import service

    cfg = service.make_config(partial)
    v = cfg.values()
    ranges = v["uncertainty"]["ranges"]
    rng = np.random.default_rng([int(v["seed"]), 0x0B0B])
    k = int(sets)
    u = {p: (rng.permutation(k) + rng.random(k)) / k for p in ranges}
    samples = []
    for i in range(k):
        values = {p: float(rg["low"] + u[p][i] * (rg["high"] - rg["low"])) for p, rg in ranges.items()}
        cfg_i = partial
        for p, val in values.items():
            cfg_i = _set(cfg_i, p, val)
        samples.append({"values": values, "metric": _metric(cfg_i, nodes, gateway, scenarios, _step(progress, i, k, scenarios))})
    m = np.array([s["metric"] for s in samples])
    return {"metric": METRIC, "sets": k, "scenarios": int(scenarios), "median": float(np.median(m)), "p10": float(np.percentile(m, 10)), "p90": float(np.percentile(m, 90)), "samples": samples}
