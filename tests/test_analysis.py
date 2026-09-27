import time

from fastapi.testclient import TestClient

from simulation.api.server import app
from simulation.core.analysis import priority_level, robustness, tornado

SMALL = {"monte_carlo": {"scenarios": 300}}


def test_tornado_signs_and_ordering():
    out = tornado(SMALL, scenarios=300)
    rows = {r["parameter"]: r for r in out["rows"]}
    # a higher PM alert threshold can only delay or lose detections
    assert rows["sensors.pms.pm_threshold_ug_m3"]["effect"] <= 0
    # more smoke at ground level helps
    assert rows["plume.ground_fraction"]["effect"] >= 0
    effects = [abs(r["effect"]) for r in out["rows"]]
    assert effects == sorted(effects, reverse=True)
    assert out["metric"] == "p_alert_within_target" and 0 <= out["base"] <= 1
    for r in out["rows"]:
        assert r["priority"] in ("HIGH", "MEDIUM", "LOW") and r["experiment"]


def test_priority_weights_assumed_above_measured():
    assert priority_level(0.12, "assumed") == "HIGH"
    assert priority_level(0.12, "measured") == "LOW"
    assert priority_level(0.05, "assumed") == "MEDIUM"


def test_robustness_is_deterministic_and_ordered():
    a = robustness(SMALL, sets=6, scenarios=200)
    b = robustness(SMALL, sets=6, scenarios=200)
    assert a == b
    assert a["p10"] <= a["median"] <= a["p90"] and len(a["samples"]) == 6


def _wait(c, job_id, timeout=240):
    t0 = time.time()
    while time.time() - t0 < timeout:
        j = c.get(f"/api/jobs/{job_id}").json()
        if j["status"] in ("done", "error", "cancelled"):
            return j
        time.sleep(0.2)
    raise AssertionError("timeout")


def test_tornado_and_robustness_jobs():
    c = TestClient(app)
    j = _wait(c, c.post("/api/jobs/tornado", json={"config": SMALL, "scenarios": 200}).json()["job_id"])
    assert j["status"] == "done" and j["result"]["rows"]
    j = _wait(c, c.post("/api/jobs/robustness", json={"config": SMALL, "sets": 4, "scenarios": 200}).json()["job_id"])
    assert j["status"] == "done" and len(j["result"]["samples"]) == 4
