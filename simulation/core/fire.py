"""Fire models: emission strength of PM2.5 over time.

``SimpleSpreadModel`` is a declared parametric model: circular growth at a
constant rate of spread (ROS); fuel is consumed where the front advances,
so consumption = perimeter x ROS x fuel load, and growth stops at
``max_area_m2``. Adapters for FARSITE / FlamMap, QUIC-Fire and
WRF-SFIRE implement the same protocol and are stubs in V1.
"""
from __future__ import annotations

from typing import Protocol

import numpy as np


class FireModel(Protocol):
    def emission_rate(self, t: np.ndarray, batch) -> np.ndarray:
        """PM2.5 emission in µg/s, shape [n_scenarios, n_t]."""


class SimpleSpreadModel:
    def __init__(self, ros_ms: float, fuel_load_kg_m2: float, ef_pm25_g_per_kg: float, burn_time_s: float, max_area_m2: float):
        self.ros, self.fuel, self.ef = float(ros_ms), float(fuel_load_kg_m2), float(ef_pm25_g_per_kg)
        self.burn, self.max_area = float(burn_time_s), float(max_area_m2)

    def _ros(self, batch=None):
        f = getattr(batch, "ros_factor", None) if batch is not None else None
        return self.ros if f is None else self.ros * np.asarray(f, dtype=float)[:, None]

    def area_m2(self, t: np.ndarray, batch=None) -> np.ndarray:
        return np.minimum(np.pi * (self._ros(batch) * np.asarray(t, dtype=float)) ** 2, self.max_area)

    def radius_m(self, t: np.ndarray, batch=None) -> np.ndarray:
        return np.sqrt(self.area_m2(t, batch) / np.pi)

    def emission_rate(self, t, batch):
        t = np.asarray(t, dtype=float)
        ros = self._ros(batch)
        r_max = np.sqrt(self.max_area / np.pi)
        growing = ros * t < r_max
        # front perimeter * ROS * fuel load = kg/s burned; * EF (g/kg) -> µg/s
        q_front = 2.0 * np.pi * np.minimum(ros * t, r_max) * ros * self.fuel * self.ef * 1e6
        # after the cap the fire burns out over burn_time_s (linear decay)
        t_cap = r_max / ros
        decay = np.clip(1.0 - (t - t_cap) / self.burn, 0.0, 1.0)
        q = np.where(growing, q_front, 2.0 * np.pi * r_max * ros * self.fuel * self.ef * 1e6 * decay)
        return np.broadcast_to(q, (batch.n, q.shape[-1]))


class _NotInV1:
    name = "adapter"

    def emission_rate(self, t, batch):
        raise NotImplementedError(f"{type(self).__name__}: not implemented in V1")


class FarsiteAdapter(_NotInV1):
    """Future: run FARSITE / FlamMap and derive emission from burned area."""


class QuicFireAdapter(_NotInV1):
    """Future: QUIC-Fire via quicfire-tools."""


class WrfSfireAdapter(_NotInV1):
    """Future: coupled WRF-SFIRE output."""


def build_fire(cfg_values: dict) -> FireModel:
    f = cfg_values["fire"]
    m = f.get("model", "simple_spread")
    if m == "simple_spread":
        return SimpleSpreadModel(f["ros_ms"], f["fuel_load_kg_m2"], f["ef_pm25_g_per_kg"], f["burn_time_s"], f["max_area_m2"])
    adapters = {"farsite": FarsiteAdapter, "quicfire": QuicFireAdapter, "wrf_sfire": WrfSfireAdapter}
    if m in adapters:
        raise NotImplementedError(f"{adapters[m].__name__}: not implemented in V1")
    raise ValueError(f"unknown fire model: {m}")
