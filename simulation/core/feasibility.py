"""Guided feasibility: from target, probability and budget to a network verdict
(spec 2026-09-27-decision-support §7)."""
from __future__ import annotations

import copy
import math


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = _merge(out.get(k, {}), v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def feasibility(partial: dict, target_minutes: float, required: float, budget_eur: float, node_type: str | None = None, gateway=None, progress=None) -> dict:
    from simulation.api import service
    from simulation.core.cost import CostModel

    if not service.optimizer_enabled():
        raise service.GuardError("feasibility needs the placement optimizer, which is disabled on this server")
    over = {"detection": {"target_minutes": float(target_minutes)}, "placement": {"strategy": "optimized", "optimized": {"target_probability": float(required)}}}
    if node_type:
        over["sensors"] = {"node_type": node_type}
    cfg_partial = _merge(partial or {}, over)
    cfg = service.make_config(cfg_partial)
    v = cfg.values()
    cost_model = CostModel(v["cost"], v["sensors"]["node_type"])
    per_node = cost_model.hardware_per_node() + float(v["cost"]["installation_eur"])
    gateway_cost = float(v["cost"].get("gateway_eur", 0.0))
    max_nodes = int(math.floor((float(budget_eur) - gateway_cost) / per_node)) if per_node > 0 else 0
    base = {"inputs": {"target_minutes": float(target_minutes), "required": float(required), "budget_eur": float(budget_eur), "node_type": v["sensors"]["node_type"]},
            "per_node_eur": per_node, "gateway_eur": gateway_cost, "max_nodes_in_budget": max(max_nodes, 0)}
    if max_nodes < 1:
        return {**base, "verdict": "not_feasible", "reason": "budget below one sensor plus the gateway", "network": {"sensors": 0, "cost_total": 0.0, "nodes": []},
                "outcome": None, "cost_curve": [], "limiting_factor": None}

    cfg_partial = _merge(cfg_partial, {"placement": {"optimized": {"max_nodes": max_nodes}}})

    def opt_progress(p):
        if not progress:
            return
        f = (p.get("done", 0) / max(p.get("total", 1), 1)) if p.get("phase") in ("training", "validation") else 1.0
        share = {"training": 0.45 * f, "validation": 0.45 + 0.45 * f}.get(p.get("phase"), 0.9)
        progress({"phase": "optimizing", "done": int(800 * share), "total": 1000})

    xy, trace = service.nodes_xy(service.make_config(cfg_partial), None, gateway, opt_progress)
    nodes = service.to_latlon(service.make_config(cfg_partial), xy)

    def val_progress(p):
        if progress:
            progress({"phase": "validating", "done": 800 + int(200 * p.get("done", 0) / max(p.get("total", 1), 1)), "total": 1000})

    val_cfg = _merge(cfg_partial, {"monte_carlo": {"mode": "adaptive", "target_half_width": 0.02}})
    res = service.montecarlo(val_cfg, nodes, gateway, label="feasibility", save=True, progress=val_progress)
    m = res["results"]["metrics"]
    e2e = m["p_alert_within_target"]
    ci = m["ci95"]["p_alert_within_target"]
    cost_total = len(nodes) * per_node + gateway_cost
    if ci[0] >= required and cost_total <= budget_eur:
        verdict = "feasible"
    elif e2e >= required and cost_total <= budget_eur:
        verdict = "borderline"
    else:
        verdict = "not_feasible"
    of = res["results"]["failures"]["of_failures"]
    limiting = max(of, key=of.get) if res["results"]["failures"]["total"] > 1e-9 else None
    curve, best = [], -1.0
    for t in trace or []:
        p = float(t["p_validation"])
        curve.append({"sensors": t["n"], "cost_total": t["n"] * per_node + gateway_cost, "p_validation": p, "non_dominated": p > best + 1e-12})
        best = max(best, p)
    return {**base, "verdict": verdict, "reason": None,
            "network": {"sensors": len(nodes), "gateways": 1, "cost_total": cost_total, "nodes": nodes},
            "outcome": {"end_to_end": e2e, "ci95": ci, "detection_within_target": m["p_within"][str(int(target_minutes))] if str(int(target_minutes)) in m["p_within"] else None,
                        "delivery_given_detection": res["results"]["funnel"]["delivery_given_detection"], "scenarios": m["n_scenarios"]},
            "failures": res["results"]["failures"], "limiting_factor": limiting, "cost_curve": curve, "run_id": res.get("run_id"),
            "note": "The optimizer maximises detection within the target on training fires; the verdict uses the end-to-end alert (detection and radio delivery) on independent validation fires."}
