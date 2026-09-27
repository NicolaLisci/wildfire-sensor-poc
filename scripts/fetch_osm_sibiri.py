"""Refresh the bundled Sibiri OSM file simulation/data/sibiri/osm_features.geojson.

Data © OpenStreetMap contributors, ODbL. Source ID OSM-OVERPASS-SIBIRI.
Other locations are downloaded on demand and cached by the simulator.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from simulation.sources.osm import fetch_raw, to_geojson  # noqa: E402

CENTER_LAT, CENTER_LON, RADIUS_M = 39.479912, 8.571033, 1500
OUT = Path(__file__).resolve().parents[1] / "simulation" / "data" / "sibiri" / "osm_features.geojson"


def main() -> int:
    gj = to_geojson(fetch_raw(CENTER_LAT, CENTER_LON, RADIUS_M), CENTER_LAT, CENTER_LON, RADIUS_M, source_id="OSM-OVERPASS-SIBIRI")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(gj))
    kinds: dict[str, int] = {}
    for f in gj["features"]:
        kinds[f["properties"]["kind"]] = kinds.get(f["properties"]["kind"], 0) + 1
    print(f"wrote {OUT} with {len(gj['features'])} features: {kinds}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
