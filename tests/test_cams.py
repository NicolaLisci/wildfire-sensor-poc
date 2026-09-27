import json

import numpy as np
import pytest

from simulation.core import cams


def _fake(tmp_path, values, lat=39.48, lon=8.57, name="t"):
    meta = {"source_id": "CAMS-EAC4", "grid_lat": lat, "grid_lon": lon, "period": ["2025-06-01", "2025-09-30"], "fetched": "test", "pm25_ug_m3": list(map(float, values))}
    (tmp_path / f"{name}.json").write_text(json.dumps(meta))


def test_background_and_false_alert_share(tmp_path):
    vals = [5.0] * 90 + [60.0] * 10  # 10 % of hours with a strong dust episode
    _fake(tmp_path, vals)
    b = cams.find_background(39.48, 8.57, str(tmp_path))
    s = cams.background_stats(b, pm_threshold=25.0, gain=1.0)
    assert s["median"] == 5.0 and s["share_hours_over_alert"] == pytest.approx(0.10)
    assert cams.background_stats(b, pm_threshold=80.0, gain=1.0)["share_hours_over_alert"] == 0.0
    assert cams.background_stats(b, pm_threshold=25.0, gain=0.3)["share_hours_over_alert"] == 0.0  # gain scales the excess


def test_far_away_background_is_not_used(tmp_path):
    _fake(tmp_path, [5.0] * 10)
    assert cams.find_background(45.0, 12.0, str(tmp_path)) is None


def test_sibiri_bundled_background_sets_the_pm_baseline():
    from simulation.api import service

    b = cams.find_background(39.479912, 8.571033)
    assert b is not None and b["source_id"] == "CAMS-EAC4" and len(b["pm25_ug_m3"]) > 2000
    r = service.montecarlo({"sensors": {"pms": {"background_source": "cams"}}, "monte_carlo": {"scenarios": 200}}, save=False)["results"]
    bg = r["background"]
    assert 3 < bg["median"] < 20 and 0 <= bg["share_hours_over_alert"] <= 1
    assert any(d["source_id"] == "CAMS-EAC4" for d in r["data_sources"])
    assert "background_assumed" not in [x["key"] for x in r["risks"]]


def test_background_is_fetched_on_demand(tmp_path, monkeypatch):
    from simulation.api import service
    from simulation.core import era5

    def fake_fetch(lat, lon, name, out_dir, years=None):
        _fake(tmp_path, [7.0] * 95 + [50.0] * 5, lat=lat, lon=lon, name=name)

    monkeypatch.setattr(cams, "CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(cams, "fetch_background", fake_fetch)
    monkeypatch.setattr(era5, "can_fetch", lambda: True)
    r = service.montecarlo({"area": {"center_lat": 44.0, "center_lon": 10.0}, "sensors": {"pms": {"background_source": "cams"}}, "monte_carlo": {"scenarios": 100}}, save=False)["results"]
    assert r["background"]["median"] == 7.0 and r["background"]["share_hours_over_alert"] == pytest.approx(0.05)
