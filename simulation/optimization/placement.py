"""Node placement strategies (local metres, origin = study centre)."""
from __future__ import annotations

import numpy as np

from simulation.geo import sample_disc

STRATEGIES = ("hex", "square", "random", "risk_based", "manual", "optimized")


def hex_lattice(radius: float, spacing: float, offset=(0.0, 0.0)) -> np.ndarray:
    dy = spacing * np.sqrt(3.0) / 2.0
    rows = np.arange(-np.ceil(radius / dy) - 1, np.ceil(radius / dy) + 2)
    pts = []
    for j in rows:
        xs = np.arange(-np.ceil(radius / spacing) - 1, np.ceil(radius / spacing) + 2) * spacing + (spacing / 2.0 if int(j) % 2 else 0.0)
        pts.append(np.column_stack([xs, np.full_like(xs, j * dy)]))
    p = np.vstack(pts) + np.asarray(offset)
    return p[np.hypot(p[:, 0], p[:, 1]) <= radius]


def square_lattice(radius: float, spacing: float, offset=(0.0, 0.0)) -> np.ndarray:
    k = np.arange(-np.ceil(radius / spacing) - 1, np.ceil(radius / spacing) + 2) * spacing
    gx, gy = np.meshgrid(k, k)
    p = np.column_stack([gx.ravel(), gy.ravel()]) + np.asarray(offset)
    return p[np.hypot(p[:, 0], p[:, 1]) <= radius]


def _fit(lattice, radius: float, n: int) -> np.ndarray:
    """Lattice with exactly ``n`` points inside the disc.

    Bisection on spacing gives the largest spacing with >= n points; the
    surplus points furthest from the centre are then dropped so the layout
    stays symmetric and fills the disc as evenly as possible.
    """
    if n <= 0:
        return np.zeros((0, 2))
    if n == 1:
        return np.zeros((1, 2))
    inset = radius  # nodes may sit on the boundary
    lo, hi = 1e-3, 2.0 * radius
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if len(lattice(inset, mid)) >= n:
            lo = mid
        else:
            hi = mid
    p = lattice(inset, lo)
    order = np.argsort(np.hypot(p[:, 0], p[:, 1]), kind="stable")
    return p[order[:n]]


def poisson_weighted(n: int, radius: float, rng: np.random.Generator, weight_fn, min_distance: float, max_tries: int = 20000) -> np.ndarray:
    pts: list[np.ndarray] = []
    tries = 0
    d = float(min_distance)
    while len(pts) < n:
        tries += 1
        if tries > max_tries:  # relax spacing if the disc is too crowded
            d *= 0.8
            tries = 0
        x, y = sample_disc(rng, 1, radius)
        if rng.random() > float(np.clip(weight_fn(x, y)[0], 0.0, 1.0)):
            continue
        q = np.array([x[0], y[0]])
        if pts and np.min(np.hypot(*(np.array(pts) - q).T)) < d:
            continue
        pts.append(q)
    return np.array(pts).reshape(-1, 2)


def place(strategy: str, n: int, area, rng: np.random.Generator, risk_layer=None, manual_latlon=None, min_distance_m: float = 60.0) -> np.ndarray:
    r = area.radius_m
    if strategy == "hex":
        return _fit(hex_lattice, r, n)
    if strategy == "square":
        return _fit(square_lattice, r, n)
    if strategy == "random":
        x, y = sample_disc(rng, n, r)
        return np.column_stack([x, y])
    if strategy == "risk_based":
        if risk_layer is None:
            raise ValueError("risk_based placement needs a risk layer")
        return poisson_weighted(n, r, rng, risk_layer.sample, min_distance_m)
    if strategy == "manual":
        if not manual_latlon:
            return np.zeros((0, 2))
        ll = np.asarray(manual_latlon, dtype=float).reshape(-1, 2)
        x, y = area.frame.to_xy(ll[:, 0], ll[:, 1])
        return np.column_stack([np.atleast_1d(x), np.atleast_1d(y)])
    if strategy == "optimized":
        raise ValueError("use optimize_greedy() for the optimized strategy")
    raise ValueError(f"unknown placement strategy: {strategy}")
