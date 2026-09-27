"""Ignition models. Future: historical AIB / EFFIS ignition density."""
from __future__ import annotations

from typing import Protocol

import numpy as np

from simulation.geo import sample_disc


class IgnitionModel(Protocol):
    def sample(self, n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]: ...


class UniformIgnition:
    def __init__(self, area):
        self.area = area

    def sample(self, n, rng):
        return sample_disc(rng, n, self.area.radius_m)


class RiskBasedIgnition:
    """Rejection sampling proportional to the normalised risk raster."""

    MAX_ROUNDS = 50

    def __init__(self, area, risk_layer):
        self.area, self.risk = area, risk_layer

    def sample(self, n, rng):
        xs, ys = np.empty(0), np.empty(0)
        for _ in range(self.MAX_ROUNDS):
            need = n - xs.size
            if need <= 0:
                break
            m = max(need * 3, 64)
            x, y = sample_disc(rng, m, self.area.radius_m)
            keep = rng.random(m) < np.clip(self.risk.sample(x, y), 0.0, 1.0)
            xs, ys = np.concatenate([xs, x[keep]]), np.concatenate([ys, y[keep]])
        if xs.size < n:  # degenerate layer: fill uniformly
            x, y = sample_disc(rng, n - xs.size, self.area.radius_m)
            xs, ys = np.concatenate([xs, x]), np.concatenate([ys, y])
        return xs[:n], ys[:n]


def build_ignition(cfg_values: dict, area, risk_layer) -> IgnitionModel:
    model = cfg_values["ignition"]["model"]
    if model == "uniform":
        return UniformIgnition(area)
    if model == "risk_based":
        if risk_layer is None:
            raise ValueError("risk_based ignition needs a risk layer")
        return RiskBasedIgnition(area, risk_layer)
    raise ValueError(f"unknown ignition model: {model}")
