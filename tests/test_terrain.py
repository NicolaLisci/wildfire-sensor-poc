import json

import numpy as np

from simulation.core.terrain import RiskLayer, StudyArea, build_risk_layer, load_osm_features


def _area():
    return StudyArea(39.479912, 8.571033, 1000.0)


def test_study_area_basics():
    a = _area()
    assert abs(a.area_km2 - np.pi) < 1e-6
    assert a.contains(np.array([0.0, 999.0, 1001.0]), np.array([0.0, 0.0, 0.0])).tolist() == [True, True, False]


def test_risk_is_higher_near_a_road():
    area = _area()
    road = ("road", np.array([[-800.0, 0.0], [800.0, 0.0]]))
    layer = RiskLayer.from_features(area, [road], weights={"road": 1.0, "background": 0.2}, scales={"road": 150.0}, cell_m=25.0)
    near = layer.sample(np.array([0.0]), np.array([10.0]))[0]
    far = layer.sample(np.array([0.0]), np.array([600.0]))[0]
    assert near > far
    assert near <= 1.0 and far > 0.0
    assert layer.provenance == "features"


def test_synthetic_fallback_declares_provenance():
    layer = RiskLayer.synthetic(_area(), np.random.default_rng(0))
    assert layer.provenance == "assumed/synthetic"
    xs, ys, v = layer.grid
    assert v.shape == (len(ys), len(xs))
    assert v.max() <= 1.0


def test_load_osm_features_converts_to_local_metres(tmp_path):
    gj = {
        "type": "FeatureCollection",
        "provenance": {"source": "test"},
        "features": [
            {"type": "Feature", "properties": {"kind": "road"}, "geometry": {"type": "LineString", "coordinates": [[8.571033, 39.479912], [8.572033, 39.479912]]}},
            {"type": "Feature", "properties": {"kind": "building"}, "geometry": {"type": "Polygon", "coordinates": [[[8.571033, 39.479912], [8.571133, 39.479912], [8.571133, 39.480012], [8.571033, 39.479912]]]}},
        ],
    }
    p = tmp_path / "f.geojson"
    p.write_text(json.dumps(gj))
    feats = load_osm_features(str(p), _area().frame)
    kinds = [k for k, _ in feats]
    assert kinds == ["road", "building"]
    assert abs(feats[0][1][0][0]) < 1e-6 and 80 < feats[0][1][1][0] < 90


def test_build_risk_layer_falls_back_without_file(tmp_path):
    cfg = {"ignition": {"risk_weights": {"road": 1, "building": 1, "agri": 0.5, "background": 0.2}, "risk_scales": {"road": 150, "building": 150, "agri": 200}}, "area": {"risk_cell_m": 50}}
    layer = build_risk_layer(_area(), cfg, str(tmp_path), rng=np.random.default_rng(1))
    assert layer.provenance.startswith("assumed/synthetic")
