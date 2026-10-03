import pytest
import json
import urllib.parse

from simulation.sources.sardegna import parse_geojson, study_bbox, type_name, wfs_url


def test_cfva_layer_and_wfs_url():
    assert type_name(2025) == "dbu:areeincendiateperim2025"
    bbox = study_bbox(39.48, 8.57, 1000)
    assert bbox[0] < 8.57 < bbox[2]
    assert bbox[1] < 39.48 < bbox[3]
    url = wfs_url(2025, bbox)
    parsed = urllib.parse.urlparse(url)
    q = urllib.parse.parse_qs(parsed.query)
    assert parsed.netloc == "webgis2.regione.sardegna.it"
    assert q["service"] == ["WFS"]
    assert q["request"] == ["GetFeature"]
    assert q["typeName"] == ["dbu:areeincendiateperim2025"]
    assert q["outputFormat"] == ["application/json"]
    assert q["srsName"] == ["EPSG:4326"]
    assert "bbox" in q


def test_parse_cfva_geojson_polygon_and_multipolygon():
    data = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": "one",
                "properties": {"ID_INCE": 123},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[8.50, 39.40], [8.54, 39.40], [8.54, 39.44], [8.50, 39.44], [8.50, 39.40]]],
                },
            },
            {
                "type": "Feature",
                "id": "two",
                "properties": {},
                "geometry": {
                    "type": "MultiPolygon",
                    "coordinates": [
                        [[[8.60, 39.50], [8.62, 39.50], [8.62, 39.52], [8.60, 39.52], [8.60, 39.50]]],
                        [[[8.64, 39.54], [8.66, 39.54], [8.66, 39.56], [8.64, 39.56], [8.64, 39.54]]],
                    ],
                },
            },
        ],
    }
    rows, meta = parse_geojson(data, 2025)
    assert len(rows) == 2
    assert rows[0]["id"] == "123"
    assert rows[0]["lon"] == pytest.approx(8.52)
    assert rows[0]["lat"] == pytest.approx(39.42)
    assert rows[1]["id"] == "two"
    assert rows[1]["lon"] == pytest.approx(8.63)
    assert rows[1]["lat"] == pytest.approx(39.53)
    assert meta["transport"] == "OGC WFS 1.0 / GeoJSON"
    assert meta["layer"] == "dbu:areeincendiateperim2025"
