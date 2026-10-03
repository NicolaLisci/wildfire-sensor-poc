#!/usr/bin/env python3
"""Download official Sardegna Geoportale wildfire open data.

Downloads are intentionally kept out of git. Source URLs are deterministic and
documented in simulation/data/sardegna_open_data_manifest.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

from simulation.sources.sardegna import fetch_year as fetch_cfva_year

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "simulation" / "data" / "sardegna_open_data_manifest.json"
DEFAULT_OUT = ROOT / "data" / "raw" / "sardegna_geoportale"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, target: Path, force: bool) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and not force:
        print(f"skip {target.name} (already exists)")
        return
    req = urllib.request.Request(url, headers={"User-Agent": "wildfire-sensor-poc/1.0"})
    with urllib.request.urlopen(req, timeout=120) as response, target.open("wb") as out:
        out.write(response.read())
    print(f"downloaded {target.name} sha256={sha256(target)}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-year", type=int, default=2005)
    parser.add_argument("--to-year", type=int, default=2025)
    parser.add_argument("--only", choices=["all", "perimeters", "types", "risk"], default="all")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    manifest = json.loads(MANIFEST.read_text())
    years = range(max(args.from_year, 2005), min(args.to_year, 2025) + 1)

    if args.only in ("all", "perimeters"):
        for year in years:
            data, _ = fetch_cfva_year(year, force=args.force)
            target = args.output / "perimeters" / f"{year}.geojson"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(data), encoding="utf-8")
            print(f"downloaded {target.name}")

    if args.only in ("all", "types"):
        template = manifest["datasets"]["burned_land_types"]["url_template"]
        for year in years:
            download(template.format(year=year), args.output / "land_types" / f"{year}.zip", args.force)

    if args.only in ("all", "risk"):
        for key in ("aib_hazard_2023_2025", "aib_risk_2023_2025"):
            item = manifest["datasets"][key]
            download(item["url"], args.output / "risk" / item["filename"], args.force)


if __name__ == "__main__":
    main()
