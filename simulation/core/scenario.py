"""Batch of Monte Carlo scenarios shared by every model."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ScenarioBatch:
    ix: np.ndarray  # ignition x, metres (East)
    iy: np.ndarray  # ignition y, metres (North)
    wind_dir_deg: np.ndarray  # direction the wind blows FROM
    wind_speed_ms: np.ndarray
    temperature_c: np.ndarray
    rh_pct: np.ndarray

    @property
    def n(self) -> int:
        return int(self.ix.shape[0])

    def subset(self, sl) -> "ScenarioBatch":
        return ScenarioBatch(*(getattr(self, f)[sl] for f in self.__dataclass_fields__))

    @classmethod
    def single(cls, x: float, y: float, wind_dir_deg: float, wind_speed_ms: float, temperature_c: float = 30.0, rh_pct: float = 30.0) -> "ScenarioBatch":
        a = lambda v: np.array([float(v)])  # noqa: E731
        return cls(a(x), a(y), a(wind_dir_deg), a(wind_speed_ms), a(temperature_c), a(rh_pct))


def make_scenarios(cfg_values: dict, area, risk_layer, n: int, rng: np.random.Generator) -> ScenarioBatch:
    from simulation.core.ignition import build_ignition
    from simulation.core.weather import build_weather

    ignition = build_ignition(cfg_values, area, risk_layer)
    weather = build_weather(cfg_values)
    x, y = ignition.sample(n, rng)
    w = weather.sample(n, rng)
    return ScenarioBatch(x, y, w["wind_dir_deg"], w["wind_speed_ms"], w["temperature_c"], w["rh_pct"])
