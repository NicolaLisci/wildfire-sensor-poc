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
    p = lattice(inset * (1 + 1e-9), lo)  # tolerance: boundary points must not depend on 1-ULP noise
    return _take_rings(p, n)


def _take_rings(p: np.ndarray, n: int) -> np.ndarray:
    """First ``n`` lattice points by distance, platform-independent.

    Distances and angles are rounded (1 µm, 1e-6 rad) so that ties are not
    decided by floating-point noise, which differs between CPUs. Complete
    rings are taken whole; on the last, partial ring the points are spread
    evenly by angle, starting from north and going clockwise.
    """
    d = np.round(np.hypot(p[:, 0], p[:, 1]), 6)
    ang = np.round(np.mod(np.arctan2(p[:, 0], p[:, 1]), 2 * np.pi), 6)  # 0 = north, clockwise
    out: list[np.ndarray] = []
    for r in np.unique(d):
        ring = p[d == r]
        ring = ring[np.lexsort((np.round(ring[:, 1], 6), ang[d == r]))]
        need = n - sum(len(x) for x in out)
        if need <= 0:
            break
        if len(ring) <= need:
            out.append(ring)
        else:
            idx = np.floor(np.arange(need) * len(ring) / need + 1e-9).astype(int)
            out.append(ring[idx])
    return np.vstack(out)[:n]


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


def candidate_lattice(radius: float, spacing_m: float, max_candidates: int = 600) -> np.ndarray:
    """Hex candidate positions; spacing grows with the area so that the
    optimiser cost stays bounded (a 3 km radius at 80 m would be ~5 000)."""
    hex_density = 2.0 / (np.sqrt(3.0) * spacing_m**2)
    if np.pi * radius**2 * hex_density > max_candidates:
        spacing_m = float(np.sqrt(2.0 * np.pi * radius**2 / (np.sqrt(3.0) * max_candidates)))
    return hex_lattice(radius, spacing_m)


def optimizer_batches(train: int, val: int) -> tuple[int, int]:
    """Training / validation scenario counts, capped on small instances by SIM_OPT_MAX_SCENARIOS."""
    import os

    cap = int(os.environ.get("SIM_OPT_MAX_SCENARIOS", 0)) or None
    return (min(train, cap), min(val, cap)) if cap else (train, val)


_HIT_CACHE: dict[str, tuple[np.ndarray, np.ndarray]] = {}  # candidate scores, reused when only the target changes


def optimize_greedy(cfg, area, risk_layer, gateway_xy, rng: np.random.Generator, progress=None):
    """Minimum number of nodes such that P(detection < target) >= target_probability.

    Candidates sit on a hex lattice. A training batch and an independent
    validation batch of scenarios are sampled once and their detection-time
    matrices (scenario x candidate) computed once. Nodes are added greedily,
    each time choosing the candidate that most increases P(detection <
    target) on the training batch; the loop stops when the VALIDATION batch
    meets the constraint (guards against over-fitting the training batch) or
    ``max_nodes`` is reached. Returns ``(nodes_xy, trace)``.
    """
    from simulation.core.detection import detection_matrix
    from simulation.core.factory import build_models
    from simulation.core.scenario import make_scenarios
    from simulation.optimization.objectives import meets

    v = cfg.values()
    o = v["placement"]["optimized"]
    target_s = float(v["detection"]["target_minutes"]) * 60.0
    from simulation.core.factory import build_site

    site = build_site(v, area)
    cand = candidate_lattice(area.radius_m, float(o["candidate_spacing_m"]), int(o.get("max_candidates", 600)))
    n_train, n_val = optimizer_batches(int(o["batch_scenarios"]), int(o["validation_scenarios"]))
    models = build_models(v, area, risk_layer, site)

    from simulation.core.noise import NoiseSource, scenario_rng

    seed = int(v["seed"])

    def hits(n_scen, stream, phase):
        batch = make_scenarios(v, area, risk_layer, n_scen, scenario_rng(seed, stream), site=site)
        noise = NoiseSource(seed, stream=stream + 100)
        out = np.empty((batch.n, len(cand)), dtype=bool)
        step = 16
        for j in range(0, len(cand), step):
            d, _ = detection_matrix(v, models, batch, cand[j:j + step], noise, node_ids=np.arange(j, min(j + step, len(cand))))
            out[:, j:j + step] = d <= target_s
            if progress:
                progress({"phase": phase, "done": min(j + step, len(cand)), "total": len(cand)})
        return out

    import json

    key_cfg = {k: val for k, val in v.items() if k != "placement"}
    key = json.dumps([key_cfg, {k: o[k] for k in ("candidate_spacing_m", "batch_scenarios", "validation_scenarios")}, n_train, n_val, len(cand), area.center_lat, area.center_lon, area.radius_m, getattr(risk_layer, "provenance", None)], sort_keys=True, default=str)
    if key in _HIT_CACHE:
        hit, hit_val = _HIT_CACHE[key]
    else:
        hit = hits(n_train, 10, "training")  # [scenarios, candidates]
        hit_val = hits(n_val, 11, "validation")
        _HIT_CACHE[key] = (hit, hit_val)
        while len(_HIT_CACHE) > 4:
            _HIT_CACHE.pop(next(iter(_HIT_CACHE)))
    covered_val = np.zeros(hit_val.shape[0], dtype=bool)

    chosen: list[int] = []
    covered = np.zeros(hit.shape[0], dtype=bool)
    trace = []
    for _ in range(min(int(o["max_nodes"]), len(cand))):
        gain = (hit & ~covered[:, None]).sum(axis=0)
        gain[chosen] = -1
        j = int(np.argmax(gain))
        if gain[j] <= 0 and chosen:
            break
        chosen.append(j)
        covered |= hit[:, j]
        covered_val |= hit_val[:, j]
        p, pv = float(covered.mean()), float(covered_val.mean())
        trace.append({"n": len(chosen), "p_within_target": p, "p_validation": pv})
        if progress:
            progress({"phase": "adding", "n": len(chosen), "p_validation": pv, "nodes": cand[chosen].tolist()})
        if meets(pv, float(o["target_probability"])):
            break
    return cand[chosen], trace
