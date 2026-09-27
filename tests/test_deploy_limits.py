"""Public deployment knobs come from the environment (spec §14, deploy)."""
from fastapi.testclient import TestClient

from simulation.api import service
from simulation.api.server import app


def test_max_scenarios_from_env(monkeypatch):
    monkeypatch.setenv("SIM_MAX_SCENARIOS", "500")
    c = TestClient(app)
    assert c.get("/api/config/default").json()["limits"]["max_scenarios"] == 500
    r = c.post("/api/simulate/montecarlo", json={"config": {"monte_carlo": {"scenarios": 501}}})
    assert r.status_code == 400 and "500" in r.json()["detail"]


def test_default_limit_is_100k(monkeypatch):
    monkeypatch.delenv("SIM_MAX_SCENARIOS", raising=False)
    assert service.max_scenarios() == 100_000


def test_results_dir_from_env(monkeypatch, tmp_path):
    monkeypatch.setenv("SIM_RESULTS_DIR", str(tmp_path))
    r = TestClient(app).post("/api/simulate/montecarlo", json={"config": {"monte_carlo": {"scenarios": 50}}})
    assert r.status_code == 200
    assert (tmp_path / r.json()["run_id"] / "run.json").exists()


def test_optimizer_can_be_switched_off(monkeypatch):
    monkeypatch.setenv("SIM_OPTIMIZER", "off")
    c = TestClient(app)
    assert c.get("/api/config/default").json()["limits"]["optimizer"] is False
    r = c.post("/api/jobs/placement", json={"config": {"placement": {"strategy": "optimized"}}})
    assert r.status_code == 400 and "disabled" in r.json()["detail"]
