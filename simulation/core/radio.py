"""Radio models: probability that an alert reaches the gateway.

``SimpleLoRaLink``: log-distance path loss with log-normal shadowing.
RSSI = P_tx + G_tx + G_rx - (PL0 + 10 n log10(d / d0)); margin = RSSI -
sensitivity(SF); single-attempt PDR = Phi(margin / sigma); with r
independent retries PDR = 1 - (1 - p)^r. No terrain, Fresnel, SNR,
collisions or duty cycle in V1; ``Ns3LoRaAdapter`` is the future path.
"""
from __future__ import annotations

from typing import Protocol

import numpy as np
from scipy.stats import norm


class RadioModel(Protocol):
    def delivery_probability(self, nodes_xy: np.ndarray, gateway_xy: np.ndarray) -> np.ndarray: ...


class SimpleLoRaLink:
    def __init__(self, tx_power_dbm, antenna_gain_tx_dbi, antenna_gain_rx_dbi, sensitivity_dbm, spreading_factor,
                 path_loss_exponent, shadowing_sigma_db, pl0_db, d0_m, retries, **_):
        self.tx, self.gt, self.gr = float(tx_power_dbm), float(antenna_gain_tx_dbi), float(antenna_gain_rx_dbi)
        sens = {int(k): float(v) for k, v in dict(sensitivity_dbm).items()}
        self.sf = int(spreading_factor)
        if self.sf not in sens:
            raise ValueError(f"no sensitivity for SF{self.sf}")
        self.sens = sens[self.sf]
        self.n, self.sigma, self.pl0, self.d0 = float(path_loss_exponent), float(shadowing_sigma_db), float(pl0_db), float(d0_m)
        self.retries = max(int(retries), 1)

    def path_loss(self, d):
        d = np.maximum(np.asarray(d, dtype=float), self.d0)
        return self.pl0 + 10.0 * self.n * np.log10(d / self.d0)

    def rssi(self, d):
        return self.tx + self.gt + self.gr - self.path_loss(d)

    def margin(self, d):
        return self.rssi(d) - self.sens

    def delivery_probability(self, nodes_xy, gateway_xy):
        d = np.hypot(nodes_xy[:, 0] - gateway_xy[0], nodes_xy[:, 1] - gateway_xy[1])
        p1 = norm.cdf(self.margin(d) / max(self.sigma, 1e-9))
        return 1.0 - (1.0 - p1) ** self.retries


def knife_edge_loss_db(nu: np.ndarray) -> np.ndarray:
    """Single knife-edge diffraction loss, ITU-R P.526 approximation (0 dB for nu <= -0.78)."""
    nu = np.asarray(nu, dtype=float)
    j = 6.9 + 20.0 * np.log10(np.sqrt((nu - 0.1) ** 2 + 1.0) + nu - 0.1)
    return np.where(nu > -0.78, j, 0.0)


class TerrainLoRaLink(SimpleLoRaLink):
    """Log-distance link plus the diffraction loss of the dominant terrain
    obstacle on a 64-point profile (4/3 Earth radius)."""

    C = 299_792_458.0
    EARTH_R = 6_371_000.0 * 4.0 / 3.0

    def __init__(self, dem, node_antenna_m=2.0, gateway_antenna_m=6.0, frequency_mhz=868.0, samples=64, **kw):
        super().__init__(**kw)
        self.dem, self.h_node, self.h_gw = dem, float(node_antenna_m), float(gateway_antenna_m)
        self.lam = self.C / (float(frequency_mhz) * 1e6)
        self.samples = int(samples)

    def diffraction_db(self, nodes_xy, gateway_xy) -> np.ndarray:
        m = nodes_xy.shape[0]
        f = np.linspace(0.0, 1.0, self.samples)[1:-1]  # interior points
        px = gateway_xy[0] + (nodes_xy[:, 0:1] - gateway_xy[0]) * f
        py = gateway_xy[1] + (nodes_xy[:, 1:2] - gateway_xy[1]) * f
        terrain = self.dem.sample(px.ravel(), py.ravel()).reshape(m, -1)
        g0 = self.dem.sample(np.array([gateway_xy[0]]), np.array([gateway_xy[1]]))[0] + self.h_gw
        n1 = self.dem.sample(nodes_xy[:, 0], nodes_xy[:, 1]) + self.h_node
        d = np.maximum(np.hypot(nodes_xy[:, 0] - gateway_xy[0], nodes_xy[:, 1] - gateway_xy[1]), 1.0)[:, None]
        d1, d2 = f * d, (1.0 - f) * d
        line = g0 + (n1[:, None] - g0) * f
        bulge = d1 * d2 / (2.0 * self.EARTH_R)
        h = terrain + bulge - line  # obstacle height above the direct ray
        nu = h * np.sqrt(2.0 * d / (self.lam * d1 * d2))
        return knife_edge_loss_db(nu.max(axis=1))

    def delivery_probability(self, nodes_xy, gateway_xy):
        d = np.hypot(nodes_xy[:, 0] - gateway_xy[0], nodes_xy[:, 1] - gateway_xy[1])
        margin = self.margin(d) - self.diffraction_db(nodes_xy, gateway_xy)
        p1 = norm.cdf(margin / max(self.sigma, 1e-9))
        return 1.0 - (1.0 - p1) ** self.retries


class Ns3LoRaAdapter:
    """Future: ns-3 + signetlabdei/lorawan module."""

    def delivery_probability(self, nodes_xy, gateway_xy):
        raise NotImplementedError("Ns3LoRaAdapter: not implemented in V1")


def build_radio(cfg_values: dict, site=None) -> RadioModel:
    r = cfg_values["radio"]
    m = r.get("model", "simple_lora")
    if m == "simple_lora":
        return SimpleLoRaLink(**r)
    if m == "terrain_lora":
        if site is None or site.dem is None:
            raise ValueError("terrain_lora needs the terrain model (DEM) of the study area")
        return TerrainLoRaLink(site.dem, **r)
    if m == "ns3":
        raise NotImplementedError("Ns3LoRaAdapter: not implemented in V1")
    raise ValueError(f"unknown radio model: {m}")
