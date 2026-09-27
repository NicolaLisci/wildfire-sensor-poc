"""Simulator entry point.

JSON config -> legacy v0 model (``simulation/legacy_v0.py``, unchanged).
YAML config -> V1 modular simulator (``simulation/cli_v1.py``).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--config")
    args, rest = ap.parse_known_args(argv)
    if args.config and Path(args.config).suffix.lower() == ".json":
        from simulation import legacy_v0

        sys.argv = [sys.argv[0], "--config", args.config, *rest]
        legacy_v0.main()
        return 0
    from simulation.cli_v1 import main as v1_main

    return v1_main(["--config", args.config, *rest] if args.config else rest)


if __name__ == "__main__":
    raise SystemExit(main())
