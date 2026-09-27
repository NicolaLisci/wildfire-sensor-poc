import csv
import gzip
import json

import numpy as np
import pytest

from simulation.core.era5 import Era5Weather, dewpoint_to_rh, find_climatology, load_table, wind_from_uv


def test_wind_from_uv_is_meteorological():
    assert wind_from_uv(0.0, -5.0) == pytest.approx((0.0, 5.0))  # blowing to the south = from the north
    assert wind_from_uv(5.0, 0.0) == pytest.approx((270.0, 5.0))  # blowing to the east = from the west
    assert wind_from_uv(-3.0, -3.0)[0] == pytest.approx(45.0)


def test_dewpoint_to_rh():
    assert dewpoint_to_rh(20.0, 20.0) == pytest.approx(100.0)
    assert dewpoint_to_rh(30.0, 10.0) == pytest.approx(28.9, abs=0.3)


def _fake(tmp_path, lat=39.5, lon=8.6):
    rows = [{"time": f"2020-{m:02d}-01 {h:02d}:00:00", "wind_dir_deg": 10 * h, "wind_speed_ms": m, "temperature_c": 20 + h, "rh_pct": 50} for m in (1, 7) for h in range(24)]
    with gzip.open(tmp_path / "test.csv.gz", "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    (tmp_path / "test.json").write_text(json.dumps({"source_id": "ERA5-LAND-TS", "grid_lat": lat, "grid_lon": lon, "period": ["2020-01-01", "2020-12-31"]}))


def test_sampling_respects_months_and_hours(tmp_path):
    _fake(tmp_path)
    meta = find_climatology(39.48, 8.57, str(tmp_path))
    assert meta and meta["distance_km"] < 5 and find_climatology(45.0, 10.0, str(tmp_path)) is None
    w = Era5Weather(load_table(meta["table"]), months=[7], hours=range(10, 21))
    s = w.sample(500, np.random.default_rng(0))
    assert set(np.unique(s["wind_speed_ms"])) == {7.0}  # July only
    assert s["temperature_c"].min() >= 30 and s["temperature_c"].max() <= 40  # hours 10-20
    s2 = w.sample(500, np.random.default_rng(0))
    assert np.array_equal(s["wind_dir_deg"], s2["wind_dir_deg"])
    with pytest.raises(ValueError):
        Era5Weather(load_table(meta["table"]), months=[3], hours=[0])


def test_bundled_sibiri_climatology_drives_the_monte_carlo():
    from simulation.api import service

    meta = find_climatology(39.479912, 8.571033)
    assert meta is not None and meta["source_id"] == "ERA5-LAND-TS"
    r = service.montecarlo({"weather": {"model": "era5"}, "monte_carlo": {"scenarios": 300}}, save=False)["results"]
    assert "weather_not_local" not in [x["key"] for x in r["risks"]]
    assert 0 <= r["metrics"]["p_alert_within_target"] <= 1


def test_era5_elsewhere_without_climatology_is_a_clear_error(monkeypatch):
    from simulation.api import service
    from simulation.core import era5

    monkeypatch.setattr(era5, "can_fetch", lambda: False)  # a server without Copernicus credentials

    with pytest.raises(service.GuardError):
        service.montecarlo({"weather": {"model": "era5"}, "area": {"center_lat": 60.0, "center_lon": 25.0}, "monte_carlo": {"scenarios": 100}}, save=False)
