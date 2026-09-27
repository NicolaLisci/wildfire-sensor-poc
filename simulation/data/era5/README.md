# ERA5-Land local climatologies

One `<name>.csv.gz` + `<name>.json` per place. Source ID `ERA5-LAND-TS` in
`docs/data-sources.md`. The simulator uses the nearest file within 15 km of
the study centre when the wind mode is "Local climate" (`weather.model: era5`).

Add a place (needs `~/.cdsapirc` with a CDS token and the ERA5-Land licence accepted):

```bash
.venv/bin/pip install -e ".[data]"
.venv/bin/python scripts/fetch_era5_climatology.py --lat 39.479912 --lon 8.571033 --name sibiri
```
