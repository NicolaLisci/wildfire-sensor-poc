import pytest
from fastapi.testclient import TestClient

from simulation.api.server import app

client = TestClient(app)
SMALL = {"monte_carlo": {"scenarios": 200, "chunk_size": 100}}


def test_default_config_has_provenance():
    r = client.get("/api/config/default")
    assert r.status_code == 200
    body = r.json()
    assert body["config"]["fire"]["ef_pm25_g_per_kg"]["provenance"] == "literature"
    assert "not a prediction" in body["notice"]


def test_placement_hex_count():
    r = client.post("/api/placement", json={"config": {"placement": {"strategy": "hex", "node_count": 27}}})
    assert r.status_code == 200
    assert len(r.json()["nodes"]) == 27
    lat, lon = r.json()["nodes"][0]
    assert 39.4 < lat < 39.6 and 8.5 < lon < 8.7


def test_placement_optimized_returns_trace():
    cfg = {"area": {"radius_m": 300}, "placement": {"strategy": "optimized", "optimized": {"batch_scenarios": 100, "validation_scenarios": 100, "target_probability": 0.3, "candidate_spacing_m": 100}}}
    r = client.post("/api/placement", json={"config": cfg})
    assert r.status_code == 200 and r.json()["trace"]


def test_montecarlo_returns_metrics_and_saves(tmp_path, monkeypatch):
    monkeypatch.setattr("simulation.api.service.RESULTS_DIR", str(tmp_path))
    r = client.post("/api/simulate/montecarlo", json={"config": SMALL})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["run_id"] and "p_detection" in body["results"]["metrics"]
    assert (tmp_path / body["run_id"] / "run.json").exists()
    runs = client.get("/api/runs").json()
    assert runs[0]["run_id"] == body["run_id"]
    assert client.get(f"/api/runs/{body['run_id']}").json()["run_id"] == body["run_id"]


def test_montecarlo_with_manual_nodes_and_gateway(tmp_path, monkeypatch):
    monkeypatch.setattr("simulation.api.service.RESULTS_DIR", str(tmp_path))
    nodes = [[39.4799, 8.5710], [39.4830, 8.5750]]
    r = client.post("/api/simulate/montecarlo", json={"config": SMALL, "nodes": nodes, "gateway": [39.479912, 8.571033]})
    assert r.status_code == 200 and r.json()["results"]["metrics"]["n_nodes"] == 2


def test_single_scenario_timeline():
    body = {"config": {}, "ignition": [39.4799, 8.5680], "frame_every_s": 120, "grid_cell_m": 50}
    r = client.post("/api/simulate/single", json=body)
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["frames"] and len(b["frames"][0]["conc"]) == len(b["grid"]["ys"])
    assert len(b["readings"]) == len(b["nodes"])
    assert "alert_time_s" in b


def test_sensitivity_three_values():
    r = client.post("/api/sensitivity", json={"config": SMALL, "parameter": "sensors.pms.pm_threshold_ug_m3", "values": [10, 25, 60], "scenarios": 200})
    assert r.status_code == 200, r.text
    rows = r.json()["rows"]
    assert [row["value"] for row in rows] == [10, 25, 60]
    assert rows[0]["p_within_target"] >= rows[-1]["p_within_target"]


def test_sensitivity_node_count_replaces():
    r = client.post("/api/sensitivity", json={"config": SMALL, "parameter": "placement.node_count", "values": [5, 40], "scenarios": 200})
    assert r.status_code == 200
    rows = r.json()["rows"]
    assert rows[1]["p_within_target"] > rows[0]["p_within_target"]


def test_compare_two_configs():
    body = {"scenarios": 200, "configs": [
        {"name": "A", "config": {"placement": {"strategy": "hex", "node_count": 25}}},
        {"name": "B", "config": {"placement": {"strategy": "random", "node_count": 18}}},
    ]}
    r = client.post("/api/compare", json=body)
    assert r.status_code == 200, r.text
    rows = r.json()["rows"]
    assert [x["name"] for x in rows] == ["A", "B"] and rows[1]["nodes"] == 18
    assert {"cost_total", "p_detection", "p_within_target", "median_min", "p_alert", "coverage_share"} <= set(rows[0])


def test_layers():
    risk = client.post("/api/layers/risk", json={"config": {}}).json()
    assert risk["provenance"] and len(risk["values"]) == len(risk["ys"])
    radio = client.post("/api/layers/radio", json={"config": {}}).json()
    assert len(radio["pdr"]) == len(radio["ys"])


def test_hysplit_returns_501():
    r = client.post("/api/simulate/montecarlo", json={"config": {**SMALL, "plume": {"model": "hysplit"}}})
    assert r.status_code == 501 and "HysplitAdapter" in r.json()["detail"]


def test_scenario_guard():
    r = client.post("/api/simulate/montecarlo", json={"config": {"monte_carlo": {"scenarios": 100001}}})
    assert r.status_code == 400


def test_invalid_config_is_422():
    r = client.post("/api/simulate/montecarlo", json={"config": {"area": {"radius_m": {"value": 1, "provenance": "guess"}}}})
    assert r.status_code == 422


@pytest.mark.parametrize("bad", ["../etc", "a/b"])
def test_run_id_traversal_rejected(bad):
    assert client.get(f"/api/runs/{bad}").status_code in (400, 404)
