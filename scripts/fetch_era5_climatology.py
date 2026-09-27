"""Download an ERA5-Land hourly point time series and store a processed
climatology table for the simulator's "era5" weather model.

    .venv/bin/python scripts/fetch_era5_climatology.py --lat 39.479912 --lon 8.571033 --name sibiri

Needs Copernicus CDS credentials (~/.cdsapirc, or CDSAPI_URL/CDSAPI_KEY) and
the ERA5-Land licence accepted. Source ID ERA5-LAND-TS. The server does the
same on demand (simulation.core.era5.fetch_climatology).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from simulation.core.era5 import DATA_DIR, fetch_climatology  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--start", default="2015-01-01")
    ap.add_argument("--end", default=None, help="default: latest available (today minus 6 days)")
    args = ap.parse_args()
    fetch_climatology(args.lat, args.lon, args.name, DATA_DIR, args.start, args.end)
    print(f"wrote {DATA_DIR}/{args.name}.csv.gz and .json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
