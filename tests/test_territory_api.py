from fastapi.testclient import TestClient

from simulation.api.server import app


def test_territory_layers_for_sibiri_use_the_bundled_files():
    c = TestClient(app)
    relief = c.post("/api/layers/territory/relief", json={"config": {}}).json()
    assert relief["provenance"].startswith("Copernicus DEM") and len(relief["values"]) == len(relief["ys"])
    veg = c.post("/api/layers/territory/vegetation", json={"config": {}}).json()
    assert "tree_cover" in veg["classes"].values()
    fires = c.post("/api/layers/territory/fires", json={"config": {}}).json()
    assert fires["summary"]["count"] == len(fires["fires"]) > 0
    assert c.post("/api/layers/territory/nope", json={"config": {}}).status_code == 400
