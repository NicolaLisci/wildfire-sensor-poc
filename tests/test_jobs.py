"""Long placement optimisation runs as a background job with progress."""
import time

from fastapi.testclient import TestClient

from simulation.api.server import app

SMALL = {"area": {"radius_m": 400}, "placement": {"strategy": "optimized", "optimized": {"batch_scenarios": 150, "validation_scenarios": 150, "candidate_spacing_m": 100, "target_probability": 0.6}}}


def _wait(c, job_id, timeout=120):
    seen = []
    t0 = time.time()
    while time.time() - t0 < timeout:
        j = c.get(f"/api/jobs/{job_id}").json()
        seen.append(j["progress"])
        if j["status"] in ("done", "error", "cancelled"):
            return j, seen
        time.sleep(0.1)
    raise AssertionError("job did not finish")


def test_optimizer_job_reports_progress_and_result():
    c = TestClient(app)
    job_id = c.post("/api/jobs/placement", json={"config": SMALL}).json()["job_id"]
    j, seen = _wait(c, job_id)
    assert j["status"] == "done", j
    assert len(j["result"]["nodes"]) >= 1 and j["result"]["trace"]
    phases = {p.get("phase") for p in seen if p}
    assert "adding" in phases or "training" in phases


def test_second_run_with_new_target_reuses_candidate_scores():
    c = TestClient(app)
    j1, _ = _wait(c, c.post("/api/jobs/placement", json={"config": SMALL}).json()["job_id"])
    cfg = {**SMALL, "placement": {**SMALL["placement"], "optimized": {**SMALL["placement"]["optimized"], "target_probability": 0.7}}}
    t0 = time.time()
    j2, _ = _wait(c, c.post("/api/jobs/placement", json={"config": cfg}).json()["job_id"])
    assert j2["status"] == "done" and time.time() - t0 < 2.0
    assert j2["result"]["trace"][-1]["n"] >= j1["result"]["trace"][-1]["n"]


def test_job_can_be_cancelled():
    c = TestClient(app)
    big = {"placement": {"strategy": "optimized", "optimized": {"batch_scenarios": 3000, "validation_scenarios": 3000, "candidate_spacing_m": 60}}, "seed": 99}
    job_id = c.post("/api/jobs/placement", json={"config": big}).json()["job_id"]
    time.sleep(0.5)
    assert c.delete(f"/api/jobs/{job_id}").status_code == 200
    j, _ = _wait(c, job_id, timeout=60)
    assert j["status"] == "cancelled"


def test_unknown_job_is_404():
    assert TestClient(app).get("/api/jobs/nope").status_code == 404


def test_lattice_placement_is_not_blocked_by_a_running_optimizer():
    c = TestClient(app)
    big = {"placement": {"strategy": "optimized", "optimized": {"batch_scenarios": 3000, "validation_scenarios": 3000, "candidate_spacing_m": 60}}, "seed": 123}
    job_id = c.post("/api/jobs/placement", json={"config": big}).json()["job_id"]
    time.sleep(0.5)
    t0 = time.time()
    r = c.post("/api/placement", json={"config": {"placement": {"strategy": "hex", "node_count": 20}}})
    assert r.status_code == 200 and time.time() - t0 < 2.0
    c.delete(f"/api/jobs/{job_id}")


def test_montecarlo_job_reports_progress_and_matches_sync(tmp_path, monkeypatch):
    from simulation.api import service

    monkeypatch.setattr(service, "RESULTS_DIR", str(tmp_path))
    c = TestClient(app)
    body = {"config": {"monte_carlo": {"scenarios": 1500, "chunk_size": 250}}}
    j, seen = _wait(c, c.post("/api/jobs/montecarlo", json=body).json()["job_id"])
    assert j["status"] == "done", j
    done = [p["done"] for p in seen if p and p.get("phase") == "montecarlo"]
    assert done == sorted(done) and max(done) <= 1500
    sync = c.post("/api/simulate/montecarlo", json=body).json()
    assert j["result"]["results"]["metrics"] == sync["results"]["metrics"]
    assert j["result"]["run_id"]


def test_montecarlo_job_rejects_too_many_scenarios_before_queueing():
    r = TestClient(app).post("/api/jobs/montecarlo", json={"config": {"monte_carlo": {"scenarios": 100001}}})
    assert r.status_code == 400


def test_sensitivity_and_compare_jobs():
    c = TestClient(app)
    j, seen = _wait(c, c.post("/api/jobs/sensitivity", json={"config": {}, "parameter": "sensors.pms.pm_threshold_ug_m3", "values": [10, 40], "scenarios": 200}).json()["job_id"])
    assert j["status"] == "done" and len(j["result"]["rows"]) == 2
    assert any(p and p.get("total") == 400 for p in seen)
    body = {"scenarios": 200, "configs": [{"name": "A", "config": {}}, {"name": "B", "config": {"placement": {"node_count": 10}}}]}
    j, _ = _wait(c, c.post("/api/jobs/compare", json=body).json()["job_id"])
    assert j["status"] == "done" and [r["name"] for r in j["result"]["rows"]] == ["A", "B"]
