import pytest

from simulation.api import service
from simulation.core.feasibility import feasibility

AREA = {"area": {"radius_m": 500}, "placement": {"optimized": {"batch_scenarios": 300, "validation_scenarios": 300, "candidate_spacing_m": 100}},
        "monte_carlo": {"min_scenarios": 200, "max_scenarios": 800}}


def test_generous_budget_is_feasible_or_borderline_and_within_budget():
    r = feasibility(AREA, target_minutes=15, required=0.6, budget_eur=5000)
    assert r["verdict"] in ("feasible", "borderline")
    assert r["network"]["cost_total"] <= 5000 and r["network"]["sensors"] >= 1
    e2e = r["outcome"]["end_to_end"]
    assert r["outcome"]["ci95"][0] <= e2e <= r["outcome"]["ci95"][1]
    assert r["cost_curve"] and all("cost_total" in p and "p_validation" in p for p in r["cost_curve"])
    assert r["limiting_factor"] in ("no_detection", "late", "radio", None)


def test_tiny_budget_is_not_feasible():
    r = feasibility(AREA, target_minutes=5, required=0.95, budget_eur=500)
    assert r["verdict"] == "not_feasible"
    assert r["network"]["cost_total"] <= 500 or r["network"]["sensors"] == 0


def test_budget_below_one_node():
    r = feasibility(AREA, target_minutes=10, required=0.5, budget_eur=100)
    assert r["verdict"] == "not_feasible" and r["network"]["sensors"] == 0 and r["reason"]


def test_disabled_optimizer_is_refused(monkeypatch):
    monkeypatch.setenv("SIM_OPTIMIZER", "off")
    with pytest.raises(service.GuardError):
        feasibility(AREA, target_minutes=10, required=0.5, budget_eur=5000)


def test_feasibility_job_endpoint():
    import time

    from fastapi.testclient import TestClient

    from simulation.api.server import app

    c = TestClient(app)
    jid = c.post("/api/jobs/feasibility", json={"config": AREA, "target_minutes": 15, "required": 0.6, "budget_eur": 5000}).json()["job_id"]
    for _ in range(600):
        j = c.get(f"/api/jobs/{jid}").json()
        if j["status"] in ("done", "error"):
            break
        time.sleep(0.2)
    assert j["status"] == "done" and j["result"]["verdict"] in ("feasible", "borderline", "not_feasible")
    assert c.post("/api/jobs/feasibility", json={"config": AREA, "required": 1.5}).status_code == 400
