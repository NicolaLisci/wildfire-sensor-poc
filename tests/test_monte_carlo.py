import json

import numpy as np

from simulation import MODEL_VERSION
from simulation.config import SimConfig
from simulation.core.monte_carlo import MonteCarloRunner, load_run, save_run
from simulation.optimization.placement import place
from simulation.core.terrain import StudyArea

BASE = {"monte_carlo": {"scenarios": 300, "chunk_size": 100}, "weather": {"model": "monte_carlo"}}


def _run(over=None, n_nodes=25):
    cfg = SimConfig.from_dict({**BASE, **(over or {})})
    v = cfg.values()
    area = StudyArea(v["area"]["center_lat"], v["area"]["center_lon"], v["area"]["radius_m"])
    nodes = place("hex", n_nodes, area, np.random.default_rng(0))
    return cfg, nodes, MonteCarloRunner(cfg, nodes, np.zeros(2)).run()


def test_metrics_shape_and_ranges():
    _, nodes, r = _run()
    m = r.metrics
    assert m["n_scenarios"] == 300
    assert 0.0 <= m["p_within"]["10"] <= m["p_within"]["30"] <= m["p_detection"] <= 1.0
    assert 0.0 <= m["p_alert"] <= m["p_detection"]
    assert len(r.node_contribution) == len(nodes)
    assert abs(sum(r.node_contribution) - (1.0 if m["p_detection"] > 0 else 0.0)) < 1e-9
    assert len(r.pdr_per_node) == len(nodes)
    assert r.heatmap["p"].shape == (len(r.heatmap["ys"]), len(r.heatmap["xs"]))


def test_same_seed_same_metrics():
    _, _, a = _run()
    _, _, b = _run()
    assert a.metrics == b.metrics


def test_different_seed_changes_scenarios():
    _, _, a = _run()
    _, _, b = _run({"seed": 43})
    assert a.ignitions["x"][:10] != b.ignitions["x"][:10]


def test_more_nodes_detect_more():
    _, _, few = _run(n_nodes=10)
    _, _, many = _run(n_nodes=60)
    assert many.metrics["p_within"]["10"] > few.metrics["p_within"]["10"]


def test_run_record_contains_provenance_and_version(tmp_path):
    cfg, nodes, r = _run()
    run_id = save_run(r, cfg, nodes, np.zeros(2), out_dir=str(tmp_path))
    rec = json.loads((tmp_path / run_id / "run.json").read_text())
    assert rec["model_version"] == MODEL_VERSION
    assert rec["seed"] == 42
    assert rec["config"]["fire"]["ef_pm25_g_per_kg"]["provenance"] == "literature"
    assert rec["git_sha"]
    assert {"python", "numpy", "scipy", "platform"} <= set(rec["environment"])
    assert "not a prediction" in rec["notice"]
    assert load_run(run_id, out_dir=str(tmp_path))["run_id"] == run_id
