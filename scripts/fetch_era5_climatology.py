"""Download an ERA5-Land hourly point time series and store a processed
climatology table for the simulator's "era5" weather model.

    .venv/bin/python scripts/fetch_era5_climatology.py --lat 39.479912 --lon 8.571033 --name sibiri

Needs a Copernicus CDS account: ~/.cdsapirc with the personal access token and
the ERA5-Land licence accepted (see docs/simulator-v1.md). Source ID ERA5-LAND-TS.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import io
import json
import math
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simulation.core.era5 import dewpoint_to_rh, wind_from_uv  # noqa: E402

OUT = ROOT / "simulation" / "data" / "era5"


def download(lat: float, lon: float, start: str, end: str, target: Path) -> None:
    import cdsapi

    req = {"variable": ["10m_u_component_of_wind", "10m_v_component_of_wind", "2m_temperature", "2m_dewpoint_temperature"],
           "location": {"longitude": lon, "latitude": lat}, "date": [f"{start}/{end}"], "data_format": "csv"}
    cdsapi.Client(timeout=300).retrieve("reanalysis-era5-land-timeseries", req, str(target))


def process(zip_path: Path) -> tuple[list[dict], dict]:
    z = zipfile.ZipFile(zip_path)
    rows: dict[str, dict] = {}
    grid = None
    for name in z.namelist():
        for r in csv.DictReader(io.StringIO(z.read(name).decode())):
            d = rows.setdefault(r["valid_time"], {})
            grid = grid or (float(r["latitude"]), float(r["longitude"]))
            for k in ("u10", "v10", "t2m", "d2m"):
                if k in r and r[k] != "":
                    d[k] = float(r[k])
    out = []
    for t, d in sorted(rows.items()):
        if not all(k in d for k in ("u10", "v10", "t2m", "d2m")):
            continue
        direction, speed = wind_from_uv(d["u10"], d["v10"])
        tc, dc = d["t2m"] - 273.15, d["d2m"] - 273.15
        out.append({"time": t, "wind_dir_deg": round(direction, 1), "wind_speed_ms": round(speed, 2), "temperature_c": round(tc, 2), "rh_pct": round(dewpoint_to_rh(tc, dc), 1)})
    return out, {"grid_lat": grid[0], "grid_lon": grid[1]} if grid else {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--start", default="2015-01-01")
    ap.add_argument("--end", default="2024-12-31")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    raw = OUT / f"{args.name}.raw.zip"
    download(args.lat, args.lon, args.start, args.end, raw)
    rows, grid = process(raw)
    table = OUT / f"{args.name}.csv.gz"
    with gzip.open(table, "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    meta = {"source_id": "ERA5-LAND-TS", "dataset": "reanalysis-era5-land-timeseries", "source": "Copernicus Climate Change Service (C3S), ERA5-Land hourly time series, via CDS API",
            "licence": "Licence to use Copernicus Products", "requested_point": [args.lat, args.lon], **grid, "period": [args.start, args.end],
            "fetched": dt.date.today().isoformat(), "rows": len(rows), "variables": ["u10", "v10", "t2m", "d2m"],
            "derived": "wind direction (from) and speed from u10/v10; RH from t2m and d2m with the Magnus formula (Alduchov & Eskridge 1996)"}
    (OUT / f"{args.name}.json").write_text(json.dumps(meta, indent=2))
    raw.unlink()
    print(f"wrote {table} ({len(rows)} hours) and {args.name}.json; grid point {grid}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
