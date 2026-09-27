"""Smoke models.

``ParametricPlumeModel`` is a DECLARED PARAMETRIC model, not a physical
dispersion model. It has a Gaussian-plume shape with Briggs (1973) rural
class D spread, sigma = a x (1 + b x)^-1/2, an advective arrival time, a linear rise
after arrival and an isotropic diffusive term so that calm-wind and upwind
cases still see smoke near the source. Concentration is PM2.5 in µg/m³ at
ground level. ``HysplitAdapter`` implements the same protocol and is a stub.
"""
from __future__ import annotations

from typing import Protocol

import numpy as np


class SmokeModel(Protocol):
    def concentration(self, batch, nodes_xy: np.ndarray, t: np.ndarray, fire) -> np.ndarray:
        """PM2.5 µg/m³, shape [n_scenarios, n_nodes, n_t]."""


class ParametricPlumeModel:
    """Terms (all parameters from config):

    - advective plume: ground_fraction * Q / (pi u sy sz) * exp(-c^2 / 2 sy^2),
      sy^2 = sigma_y(s)^2 + sigma0^2 with sigma0 = fire radius / 2 (area
      source), zero before arrival s / u, linear ramp after;
      weighted by clip(u / calm_transition_ms, 0, 1) so that it vanishes in calm wind;
    - diffusive puff: ground_fraction * Q / (pi calm sr h_mix) * exp(-r^2 / 2 sr^2),
      sr = calm_speed * t / 2, zero before r / calm_speed, weighted by
      1 - (1 - windy_diffusive_share) * w_adv so that in wind only a small
      share of the smoke spreads upwind.
    """

    def __init__(self, sigma_y_a, sigma_y_b, sigma_z_a, sigma_z_b, u_min_ms, calm_speed_ms, arrival_ramp_s, sigma_floor_m,
                 ground_fraction=0.02, calm_transition_ms=1.0, mixing_height_m=50.0, windy_diffusive_share=0.05, **_):
        self.ay, self.by, self.az, self.bz = map(float, (sigma_y_a, sigma_y_b, sigma_z_a, sigma_z_b))
        self.u_min, self.calm = float(u_min_ms), float(calm_speed_ms)
        self.ramp, self.floor = float(arrival_ramp_s), float(sigma_floor_m)
        self.ground_fraction, self.calm_transition = float(ground_fraction), float(calm_transition_ms)
        self.h_mix, self.windy_share = float(mixing_height_m), float(windy_diffusive_share)

    def _sy(self, s):
        return np.maximum(self.ay * s / np.sqrt(1.0 + self.by * s), self.floor)

    def _sz(self, s):
        return np.maximum(self.az * s / np.sqrt(1.0 + self.bz * s), self.floor)

    def concentration(self, batch, nodes_xy, t, fire):
        t = np.asarray(t, dtype=float)
        theta = np.radians(batch.wind_dir_deg + 180.0)  # direction the wind blows TO
        ux, uy = np.sin(theta)[:, None], np.cos(theta)[:, None]
        if nodes_xy.ndim == 3:  # per-scenario nodes [n, m, 2] (pairwise evaluation)
            dx = nodes_xy[:, :, 0] - batch.ix[:, None]
            dy = nodes_xy[:, :, 1] - batch.iy[:, None]
        else:
            dx = nodes_xy[None, :, 0] - batch.ix[:, None]
            dy = nodes_xy[None, :, 1] - batch.iy[:, None]
        s = dx * ux + dy * uy  # downwind distance [n, m]
        c = np.abs(-dx * uy + dy * ux)  # crosswind distance
        u = np.maximum(batch.wind_speed_ms, self.u_min)[:, None, None]
        q = fire.emission_rate(t, batch)[:, None, :]  # [n, 1, k]

        q = q * self.ground_fraction
        r_f = _fire_radius(fire, t, batch)
        sigma0 = (r_f[:, None, :] if r_f.ndim == 2 else r_f[None, None, :]) / 2.0  # area source

        s_pos = np.maximum(s, self.floor)[:, :, None]
        sy = np.sqrt(self._sy(s_pos) ** 2 + sigma0**2)
        sz = np.sqrt(self._sz(s_pos) ** 2 + (sigma0 / 2.0) ** 2)
        ramp = np.clip((t[None, None, :] - s_pos / u) / self.ramp, 0.0, 1.0)
        adv = q / (np.pi * u * sy * sz) * np.exp(-(c[:, :, None] ** 2) / (2.0 * sy**2)) * ramp
        adv = np.where(s[:, :, None] > 0.0, adv, 0.0)
        w_adv = np.clip(batch.wind_speed_ms / self.calm_transition, 0.0, 1.0)[:, None, None]

        # isotropic diffusive puff: dominates in calm wind and upwind near the source
        r = np.hypot(dx, dy)[:, :, None]
        sr = np.maximum(self.calm * t / 2.0, self.floor)[None, None, :]
        ramp_d = np.clip((t[None, None, :] - r / self.calm) / self.ramp, 0.0, 1.0)
        dif = q / (np.pi * self.calm * sr * self.h_mix) * np.exp(-(r**2) / (2.0 * sr**2)) * ramp_d
        w_dif = 1.0 - (1.0 - self.windy_share) * w_adv
        return w_adv * adv + w_dif * dif


def _fire_radius(fire, t, batch=None):
    if hasattr(fire, "radius_m"):
        r = fire.radius_m(t, batch)
        return np.broadcast_to(r, (batch.n, r.shape[-1])) if (batch is not None and r.ndim == 2) else r
    return np.zeros_like(np.asarray(t, dtype=float))


class HysplitAdapter:
    """Future: NOAA HYSPLIT concentration output resampled at node positions."""

    def concentration(self, batch, nodes_xy, t, fire):
        raise NotImplementedError("HysplitAdapter: not implemented in V1")


def build_smoke(cfg_values: dict) -> SmokeModel:
    p = cfg_values["plume"]
    m = p.get("model", "parametric")
    if m == "parametric":
        return ParametricPlumeModel(**p)
    if m == "hysplit":
        raise NotImplementedError("HysplitAdapter: not implemented in V1")
    raise ValueError(f"unknown plume model: {m}")


def advective_bound_terms(model: "ParametricPlumeModel", batch, nodes_xy, t_max: float, r_fire_max: float):
    """Pieces of an upper bound of the plume concentration over t <= t_max.

    Returns (adv_factor [n,m], dif_possible [n,m], w_adv [n,1], w_dif [n,1], u [n,1]) such that
    C_adv(t) <= Qmax * ground_fraction * adv_factor and C_dif(t) = 0 where not dif_possible.
    """
    theta = np.radians(batch.wind_dir_deg + 180.0)
    ux, uy = np.sin(theta)[:, None], np.cos(theta)[:, None]
    dx = nodes_xy[None, :, 0] - batch.ix[:, None]
    dy = nodes_xy[None, :, 1] - batch.iy[:, None]
    s = dx * ux + dy * uy
    c = np.abs(-dx * uy + dy * ux)
    u = np.maximum(batch.wind_speed_ms, model.u_min)[:, None]
    s_pos = np.maximum(s, model.floor)
    sy_lo, sz_lo = model._sy(s_pos), model._sz(s_pos)  # true sigmas are >= these (sigma0 >= 0)
    sy_hi2 = sy_lo**2 + (r_fire_max / 2.0) ** 2  # true sigma_y is <= this
    reach = (s > 0.0) & (s_pos / u < t_max)  # ramp > 0 needs t > s/u
    adv = np.where(reach, np.exp(-(c**2) / (2.0 * sy_hi2)) / (np.pi * u * sy_lo * sz_lo), 0.0)
    r = np.hypot(dx, dy)
    dif_possible = r / model.calm < t_max  # ramp_d > 0 needs t > r / calm
    w_adv = np.clip(batch.wind_speed_ms / model.calm_transition, 0.0, 1.0)[:, None]
    w_dif = 1.0 - (1.0 - model.windy_share) * w_adv
    return adv, dif_possible, w_adv, w_dif
