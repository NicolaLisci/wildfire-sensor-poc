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
    ros_factor: np.ndarray | None = None  # per-scenario spread multiplier (fuel, slope); None = 1

    @property
    def n(self) -> int:
        return int(self.ix.shape[0])

    def subset(self, sl) -> "ScenarioBatch":
        return ScenarioBatch(*(None if getattr(self, f) is None else getattr(self, f)[sl] for f in self.__dataclass_fields__))

    @classmethod
    def single(cls, x: float, y: float, wind_dir_deg: float, wind_speed_ms: float, temperature_c: float = 30.0, rh_pct: float = 30.0) -> "ScenarioBatch":
        a = lambda v: np.array([float(v)])  # noqa: E731
        return cls(a(x), a(y), a(wind_dir_deg), a(wind_speed_ms), a(temperature_c), a(rh_pct))


def make_scenarios(cfg_values: dict, area, risk_layer, n: int, rng: np.random.Generator, site=None) -> ScenarioBatch:
    from simulation.core.ignition import build_ignition
    from simulation.core.weather import build_weather

    ignition = build_ignition(cfg_values, area, risk_layer)
    weather = build_weather(cfg_values)
    fire = cfg_values["fire"]
    use_fuel = fire.get("fuel_model", "uniform") == "landcover" and site is not None and site.landcover is not None
    use_slope = bool(fire.get("slope_effect", False)) and site is not None and site.dem is not None
    x, y = ignition.sample(n, rng)
    if use_fuel:  # ignitions only on burnable land: redraw the others (bounded rounds)
        x, y = _burnable_only(ignition, x, y, n, rng, site.landcover, fire["fuel_ros_factor"])
    w = weather.sample(n, rng)
    factor = None
    if use_fuel or use_slope:
        factor = np.ones(n)
        if use_fuel:
            factor *= _class_factor(site.landcover, x, y, fire["fuel_ros_factor"])
        if use_slope:
            from simulation.core.site import slope_factor

            factor *= slope_factor(site.dem.slope_deg(x, y))
    return ScenarioBatch(x, y, w["wind_dir_deg"], w["wind_speed_ms"], w["temperature_c"], w["rh_pct"], factor)


def _class_factor(landcover, x, y, factors: dict) -> np.ndarray:
    from simulation.core.site import WC_CLASSES

    cls = landcover.sample(x, y, order=0).astype(int)
    return np.array([float(factors.get(WC_CLASSES.get(int(c), ""), 0.0)) for c in cls])


def _burnable_only(ignition, x, y, n, rng, landcover, factors):
    ok = _class_factor(landcover, x, y, factors) > 0
    for _ in range(50):
        if ok.all():
            break
        bad = np.flatnonzero(~ok)
        nx, ny = ignition.sample(len(bad), rng)
        x[bad], y[bad] = nx, ny
        ok[bad] = _class_factor(landcover, nx, ny, factors) > 0
    if not ok.all():
        raise ValueError("no burnable land in the study area according to the land-cover map")
    return x, y


def make_scenarios_blocked(cfg_values: dict, area, risk_layer, n: int, seed: int, stream: int = 0, site=None) -> ScenarioBatch:
    """Scenarios drawn block by block (BLOCK scenarios per stream): scenario i
    is the same whatever n, so a run of N is a prefix of a longer run."""
    from simulation.core.noise import BLOCK

    parts = []
    for b in range((n + BLOCK - 1) // BLOCK):
        rng = np.random.default_rng([int(seed), int(stream), 0x5CE9A, b])
        parts.append(make_scenarios(cfg_values, area, risk_layer, BLOCK, rng, site=site))
    return ScenarioBatch(*(None if getattr(parts[0], f) is None else np.concatenate([getattr(p, f) for p in parts])[:n] for f in ScenarioBatch.__dataclass_fields__))
