"""Any-location support (spec §4.1). No network: the fetcher is injected."""
import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from simulation.config import SimConfig
from simulation.core import terrain
from simulation.core.terrain import StudyArea, build_risk_layer
from simulation.geo import LocalFrame, check_latitude


def test_frame_wraps_across_antimeridian():
    f = LocalFrame(-17.0, 179.99)
    x, _ = f.to_xy(-17.0, -179.99)  # 0.02° east across the date line
    assert 0 < x < 3000


def test_extreme_latitude_rejected():
    with pytest.raises(ValueError):
        check_latitude(85.0)
    check_latitude(-45.0)


def _fake_geojson(lat, lon):
    return {"type": "FeatureCollection", "provenance": {"source_id": "OSM-OVERPASS", "fetched": "test"}, "features": [
        {"type": "Feature", "properties": {"kind": "road"}, "geometry": {"type": "LineString", "coordinates": [[lon - 0.005, lat], [lon + 0.005, lat]]}}]}


def test_risk_layer_downloads_and_caches_for_new_location(tmp_path, monkeypatch):
    calls = []

    def fetch(lat, lon, radius):
        calls.append((lat, lon, radius))
        return _fake_geojson(lat, lon)

    monkeypatch.setattr(terrain, "OSM_CACHE_DIR", str(tmp_path))
    area = StudyArea(37.98, 23.72, 1000.0)  # Athens
    v = SimConfig.from_dict({}).values()
    a = build_risk_layer(area, v, fetch=fetch)
    b = build_risk_layer(area, v, fetch=fetch)
    assert len(calls) == 1 and calls[0][2] == 1500.0
    assert "OpenStreetMap" in a.provenance and a.provenance == b.provenance
    assert a.sample(np.array([0.0]), np.array([0.0]))[0] > a.sample(np.array([0.0]), np.array([700.0]))[0]


def test_risk_layer_falls_back_when_download_fails(tmp_path, monkeypatch):
    def fetch(lat, lon, radius):
        raise OSError("offline")

    monkeypatch.setattr(terrain, "OSM_CACHE_DIR", str(tmp_path))
    layer = build_risk_layer(StudyArea(-33.9, 18.4, 800.0), SimConfig.from_dict({}).values(), fetch=fetch)
    assert layer.provenance.startswith("assumed/synthetic") and "offline" in layer.provenance


def test_sibiri_uses_bundled_file_without_download():
    def fetch(*_):
        raise AssertionError("must not download for Sibiri")

    layer = build_risk_layer(StudyArea(39.479912, 8.571033, 1000.0), SimConfig.from_dict({}).values(), fetch=fetch)
    assert "OSM-OVERPASS-SIBIRI" in layer.provenance


def test_gateway_defaults_to_study_centre():
    from simulation.api.service import gateway_xy, make_config

    cfg = make_config({"area": {"center_lat": 44.0, "center_lon": -120.0}})
    assert np.allclose(gateway_xy(cfg), [0.0, 0.0])


def test_montecarlo_runs_elsewhere(tmp_path, monkeypatch):
    from simulation.api import service
    from simulation.api.server import app

    monkeypatch.setattr(service, "RESULTS_DIR", str(tmp_path))
    c = TestClient(app)
    r = c.post("/api/simulate/montecarlo", json={"config": {"area": {"center_lat": 44.0, "center_lon": -120.0, "name": "Oregon"}, "monte_carlo": {"scenarios": 100}}})
    assert r.status_code == 200, r.text
    lat = r.json()["results"]["nodes"][0]["lat"]
    assert 43.9 < lat < 44.1


def test_geocode_proxy(monkeypatch):
    from simulation.api import service
    from simulation.api.server import app

    monkeypatch.setattr(service, "_nominatim", lambda q, lang: [{"display_name": "Arbus, Sud Sardegna, Italia", "lat": "39.52", "lon": "8.60"}])
    r = TestClient(app).get("/api/geocode", params={"q": "Arbus"})
    assert r.status_code == 200
    assert r.json() == [{"name": "Arbus, Sud Sardegna, Italia", "lat": 39.52, "lon": 8.60}]


def test_geocode_rejects_empty_query():
    from simulation.api.server import app

    assert TestClient(app).get("/api/geocode", params={"q": " "}).status_code == 400


def test_polar_centre_rejected_by_api():
    from simulation.api.server import app

    r = TestClient(app).post("/api/placement", json={"config": {"area": {"center_lat": 86.0}}})
    assert r.status_code == 400
