"""Retrospective spatial coverage against Sardegna CFVA burned-area polygons.

This module deliberately calls the result *proxy coverage*: the public
perimeter layer does not provide a validated ignition point or detection
timestamp.  Each event is represented by the centre of the polygon bounding
box, so the metric answers a spatial siting question, not "would the sensor
have detected the fire".
"""
from __future__ import annotations

import numpy as np

from simulation.core.terrain import StudyArea


def representative_events_in_area(events: list[dict], area: StudyArea) -> list[dict]:
    if not events:
        return []
    lat = np.asarray([e["lat"] for e in events], dtype=float)
    lon = np.asarray([e["lon"] for e in events], dtype=float)
    x, y = area.frame.to_xy(lat, lon)
    keep = area.contains(x, y)
    out = []
    for e, xx, yy, k in zip(events, np.atleast_1d(x), np.atleast_1d(y), np.atleast_1d(keep)):
        if bool(k):
            out.append({**e, "x": float(xx), "y": float(yy)})
    return out


def evaluate(events: list[dict], area: StudyArea, nodes_xy: np.ndarray, detection_radius_m: float) -> dict:
    """Measure representative-point proximity to the current node layout."""
    radius = float(detection_radius_m)
    if radius <= 0:
        raise ValueError("detection_radius_m must be > 0")
    inside = representative_events_in_area(events, area)
    nodes = np.asarray(nodes_xy, dtype=float).reshape(-1, 2)
    if inside and len(nodes):
        pts = np.asarray([[e["x"], e["y"]] for e in inside], dtype=float)
        dist = np.hypot(pts[:, None, 0] - nodes[None, :, 0], pts[:, None, 1] - nodes[None, :, 1])
        nearest = dist.min(axis=1)
    else:
        nearest = np.full(len(inside), np.inf, dtype=float)

    covered = nearest <= radius
    by_year: dict[int, dict] = {}
    for e, ok in zip(inside, covered):
        y = int(e["year"])
        row = by_year.setdefault(y, {"year": y, "events": 0, "covered": 0})
        row["events"] += 1
        row["covered"] += int(bool(ok))
    for row in by_year.values():
        row["coverage_share"] = row["covered"] / row["events"] if row["events"] else 0.0

    finite = nearest[np.isfinite(nearest)]
    points = [{
        "id": e["id"], "year": int(e["year"]), "lat": float(e["lat"]), "lon": float(e["lon"]),
        "covered": bool(ok), "nearest_node_m": round(float(d), 1) if np.isfinite(d) else None,
    } for e, ok, d in zip(inside, covered, nearest)]

    return {
        "metric": "representative_point_proxy_coverage",
        "events": len(inside),
        "covered": int(covered.sum()) if len(covered) else 0,
        "coverage_share": float(covered.mean()) if len(covered) else 0.0,
        "detection_radius_m": radius,
        "nodes": int(len(nodes)),
        "median_nearest_node_m": float(np.median(finite)) if len(finite) else None,
        "p90_nearest_node_m": float(np.percentile(finite, 90)) if len(finite) else None,
        "by_year": [by_year[y] for y in sorted(by_year)],
        "points": points,
        "warning": (
            "Spatial proxy only: CFVA burned-area polygons do not provide a validated ignition "
            "point or detection time. Each event is represented by the polygon bounding-box centre."
        ),
    }
