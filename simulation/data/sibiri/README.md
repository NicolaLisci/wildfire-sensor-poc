# Sibiri local data

Study centre: 39.479912 N, 8.571033 E (Medio Campidano, Sardinia).

| File | Content | Provenance | How to refresh |
|---|---|---|---|
| `osm_features.geojson` | roads/tracks (`road`), buildings (`building`), agricultural land use (`agri`) within 1500 m of the centre | OpenStreetMap contributors via Overpass API, ODbL 1.0; source ID `OSM-OVERPASS-SIBIRI` in `docs/data-sources.md`; fetch date in the file's `provenance` block | `make fetch-osm` |

Absent layers (DEM, slope, aspect, fuel class, historical fire density)
are optional: when a file is missing the simulator uses the declared
fallback (`assumed/synthetic` risk layer) and reports it in every result.
