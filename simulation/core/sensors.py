"""Sensor response and anomaly scoring.

Response chain for every channel: gain -> first-order lag (tau) -> sample
and hold every sampling interval -> additive Gaussian noise. Nodes of a deployed network are already
running when a fire starts, so warm-up only masks readings (score 0 before
``warmup_s``) when ``cold_start`` is true, i.e. the node powers on at t = 0. The BME688 VOC channel is a proportional proxy of
plume PM2.5 (assumed); it does not identify smoke.

Fusion score = w_pm * clip(dPM / thr_pm, 0, 2) + w_voc * clip(dVOC / thr_voc, 0, 2)
             + w_trh * clip(dT / thr_T, 0, 2)
Channels absent from the node type contribute 0; a single-sensor node uses
weight 1 for its own channel so that score 1 means "at threshold".
"""
from __future__ import annotations

from typing import Protocol

import numpy as np


class NoiseWindow:
    """Noise for a window of scenarios x nodes (see core/noise.py)."""

    def __init__(self, source, scen0: int, nodes: np.ndarray):
        self.source, self.scen0, self.nodes = source, int(scen0), np.asarray(nodes, dtype=int)

    def normal(self, channel: str, sigma: float, shape: tuple) -> np.ndarray:
        n, m, k = shape
        return self.source.normal(channel, sigma, self.scen0, n, self.nodes, k)


class PairNoise:
    """Noise for explicit (scenario, node) pairs, shape [P, 1, k]."""

    def __init__(self, source, scen: np.ndarray, nodes: np.ndarray):
        self.source, self.scen, self.nodes = source, np.asarray(scen, dtype=int), np.asarray(nodes, dtype=int)

    def normal(self, channel: str, sigma: float, shape: tuple) -> np.ndarray:
        return self.source.normal_pairs(channel, sigma, self.scen, self.nodes, shape[-1])[:, None, :]


class RngNoise:
    """Adapter for a plain Generator (tests, quick experiments)."""

    def __init__(self, rng: np.random.Generator):
        self.rng = rng

    def normal(self, channel: str, sigma: float, shape: tuple) -> np.ndarray:
        return self.rng.normal(0.0, sigma, shape)


class SensorModel(Protocol):
    def readings(self, conc: np.ndarray, t: np.ndarray, noise, full: bool = True) -> dict[str, np.ndarray]: ...

    def anomaly_score(self, readings: dict[str, np.ndarray], t: np.ndarray) -> np.ndarray: ...


def first_order_response(x: np.ndarray, dt: float, tau: float) -> np.ndarray:
    """Exact discretisation of dy/dt = (x - y) / tau with zero-order hold."""
    if tau <= 0:
        return np.array(x, dtype=float, copy=True)
    a = np.exp(-dt / tau)
    y = np.empty_like(x, dtype=float)
    prev = np.zeros(x.shape[:-1])
    for k in range(x.shape[-1]):
        prev = a * prev + (1.0 - a) * x[..., k]
        y[..., k] = prev
    return y


def sample_and_hold(x: np.ndarray, t: np.ndarray, interval: float) -> np.ndarray:
    """Value of the last sample taken at multiples of ``interval``."""
    if interval <= 0:
        return x
    idx_sample = np.floor(t / interval + 1e-9) * interval
    src = np.searchsorted(t, idx_sample, side="left")
    return x[..., np.clip(src, 0, len(t) - 1)]


class NodeSensorModel:
    def __init__(self, node_type: str, pms: dict, bme: dict, fusion: dict, cold_start: bool = False):
        if node_type not in ("pms5003", "bme688", "fusion"):
            raise ValueError(f"unknown node_type: {node_type}")
        self.node_type, self.pms, self.bme, self.fusion = node_type, pms, bme, fusion
        self.cold_start = bool(cold_start)

    def _valid(self, t, warmup):
        return t >= warmup if self.cold_start else np.ones_like(t, dtype=bool)

    @property
    def has_pm(self) -> bool:
        return self.node_type in ("pms5003", "fusion")

    @property
    def has_voc(self) -> bool:
        return self.node_type in ("bme688", "fusion")

    def _chain(self, signal, t, tau, interval, sigma, noise, channel):
        dt = float(t[1] - t[0]) if len(t) > 1 else 1.0
        y = sample_and_hold(first_order_response(signal, dt, tau), t, interval)
        if sigma > 0:
            # one noise draw per sample instant, held until the next sample
            y += sample_and_hold(noise.normal(channel, sigma, y.shape), t, interval)
        return y

    def readings(self, conc, t, noise, full: bool = True):
        """Sensor readings. ``noise`` is a NoiseWindow / RngNoise or a Generator.
        ``full=False`` skips channels the anomaly score does not use (PM1, PM10)."""
        if isinstance(noise, np.random.Generator):
            noise = RngNoise(noise)
        out: dict[str, np.ndarray] = {}
        if self.has_pm:
            p = self.pms
            pm25 = self._chain(p["gain"] * conc, t, p["tau_s"], p["sampling_interval_s"], p["noise_sigma_ug_m3"], noise, "pm25")
            pm25 += p["background_ug_m3"]
            np.maximum(pm25, 0.0, out=pm25)
            out["pm25"] = pm25
            if full:
                out["pm1"] = p["background_ug_m3"] * p["pm1_ratio"] + (pm25 - p["background_ug_m3"]) * p["pm1_ratio"]
                out["pm10"] = p["background_ug_m3"] * p["pm10_ratio"] + (pm25 - p["background_ug_m3"]) * p["pm10_ratio"]
        if self.has_voc:
            b = self.bme
            voc = self._chain(b["voc_per_pm"] * conc, t, b["tau_s"], b["sampling_interval_s"], b["noise_sigma"], noise, "voc") + b["background_voc"]
            out["voc"] = np.maximum(voc, 0.0)
            if b["t_gain_c_per_unit"] > 0:
                out["temp_anomaly"] = b["t_gain_c_per_unit"] * conc / max(b["voc_threshold"], 1e-9)
        return out

    def anomaly_score(self, readings, t):
        f = self.fusion
        single = self.node_type != "fusion"
        score = 0.0
        if "pm25" in readings:
            p = self.pms
            d = np.clip((readings["pm25"] - p["background_ug_m3"]) / p["pm_threshold_ug_m3"], 0.0, 2.0)
            d = np.where(self._valid(t, p["warmup_s"]), d, 0.0)
            score = score + (1.0 if single else f["w_pm"]) * d
        if "voc" in readings:
            b = self.bme
            d = np.clip((readings["voc"] - b["background_voc"]) / b["voc_threshold"], 0.0, 2.0)
            d = np.where(self._valid(t, b["warmup_s"]), d, 0.0)
            score = score + (1.0 if single else f["w_voc"]) * d
            if "temp_anomaly" in readings and f["w_trh"] > 0:
                dt_ = np.clip(readings["temp_anomaly"] / b["t_threshold_c"], 0.0, 2.0)
                score = score + f["w_trh"] * np.where(self._valid(t, b["warmup_s"]), dt_, 0.0)
        return np.asarray(score, dtype=float) * np.ones(next(iter(readings.values())).shape)


def build_sensor(cfg_values: dict) -> NodeSensorModel:
    s = cfg_values["sensors"]
    return NodeSensorModel(s["node_type"], s["pms"], s["bme"], s["fusion"], s.get("cold_start", False))
