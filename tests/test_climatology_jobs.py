"""ERA5 climatology fetched on demand for any study area (download mocked)."""
import csv
import gzip
import json
import time

from fastapi.testclient import TestClient

from simulation.api.server import app
from simulation.core import era5


def _fake_fetch(lat, lon, name, out_dir, start=None, end=None, progress=None):
    rows = [{"time": f"2025-07-{d:02d} {h:02d}:00:00", "wind_dir_deg": 300, "wind_speed_ms": 4, "temperature_c": 30, "rh_pct": 30} for d in range(1, 29) for h in range(24)]
    with gzip.open(f"{out_dir}/{name}.csv.gz", "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    json.dump({"source_id": "ERA5-LAND-TS", "grid_lat": round(lat, 1), "grid_lon": round(lon, 1), "period": ["2025-07-01", "2025-07-28"], "fetched": "test"}, open(f"{out_dir}/{name}.json", "w"))


def test_climatology_is_fetched_on_demand_and_then_used(tmp_path, monkeypatch):
    monkeypatch.setattr(era5, "CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(era5, "fetch_climatology", _fake_fetch)
    monkeypatch.setattr(era5, "can_fetch", lambda: True)
    c = TestClient(app)
    lat, lon = 44.1, -120.3
    info = c.get("/api/climatology", params={"lat": lat, "lon": lon}).json()
    assert info["climatology"] is None and info["can_fetch"] is True
    jid = c.post("/api/jobs/climatology", json={"lat": lat, "lon": lon}).json()["job_id"]
    for _ in range(100):
        j = c.get(f"/api/jobs/{jid}").json()
        if j["status"] in ("done", "error"):
            break
        time.sleep(0.05)
    assert j["status"] == "done", j
    assert c.get("/api/climatology", params={"lat": lat, "lon": lon}).json()["climatology"]["source_id"] == "ERA5-LAND-TS"
    r = c.post("/api/simulate/montecarlo", json={"config": {"area": {"center_lat": lat, "center_lon": lon}, "weather": {"model": "era5"}, "monte_carlo": {"scenarios": 100}}})
    assert r.status_code == 200, r.text


def test_climatology_job_is_refused_without_credentials(monkeypatch):
    monkeypatch.setattr(era5, "can_fetch", lambda: False)
    assert TestClient(app).post("/api/jobs/climatology", json={"lat": 10.0, "lon": 10.0}).status_code == 400


def test_montecarlo_job_fetches_a_missing_climatology_first(tmp_path, monkeypatch):
    monkeypatch.setattr(era5, "CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(era5, "fetch_climatology", _fake_fetch)
    monkeypatch.setattr(era5, "can_fetch", lambda: True)
    c = TestClient(app)
    body = {"config": {"area": {"center_lat": 44.3, "center_lon": -120.1}, "weather": {"model": "era5"}, "monte_carlo": {"scenarios": 100}}}
    r = c.post("/api/jobs/montecarlo", json=body)
    assert r.status_code == 200, r.text
    for _ in range(200):
        j = c.get(f"/api/jobs/{r.json()['job_id']}").json()
        if j["status"] in ("done", "error"):
            break
        time.sleep(0.05)
    assert j["status"] == "done", j
    assert any(d["source_id"] == "ERA5-LAND-TS" for d in j["result"]["results"]["data_sources"])
