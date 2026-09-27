import json
import subprocess
import sys

from simulation.cli_v1 import main


def test_cli_runs_small_config(tmp_path, capsys):
    rc = main(["--config", "simulation/configs/sibiri_v1.yaml", "--scenarios", "200", "--nodes", "15", "--out", str(tmp_path)])
    assert rc == 0
    runs = list(tmp_path.iterdir())
    assert len(runs) == 1
    rec = json.loads((runs[0] / "run.json").read_text())
    assert rec["model_version"] and rec["results"]["metrics"]["n_nodes"] == 15
    out = json.loads(capsys.readouterr().out)
    assert out["run_id"] == runs[0].name


def test_cli_optimized(tmp_path, capsys):
    rc = main(["--config", "simulation/configs/sibiri_v1.yaml", "--placement", "optimized", "--scenarios", "200", "--set", "placement.optimized.batch_scenarios=100",
               "--set", "placement.optimized.validation_scenarios=100", "--set", "placement.optimized.target_probability=0.3", "--out", str(tmp_path)])
    assert rc == 0
    assert "optimizer_trace" in json.loads(capsys.readouterr().out)


def test_entry_point_dispatches_yaml_and_json(tmp_path):
    y = subprocess.run([sys.executable, "simulation/simulator.py", "--config", "simulation/configs/sibiri_v1.yaml", "--scenarios", "100", "--out", str(tmp_path)], capture_output=True, text=True)
    assert y.returncode == 0, y.stderr
    j = subprocess.run([sys.executable, "simulation/simulator.py", "--config", "simulation/configs/sibiri_v0.json", "--scenarios", "100"], capture_output=True, text=True)
    assert j.returncode == 0 and "within_10_min_pct" in j.stdout
