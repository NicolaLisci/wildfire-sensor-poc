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


class Ns3LoRaAdapter:
    """Future: ns-3 + signetlabdei/lorawan module."""

    def delivery_probability(self, nodes_xy, gateway_xy):
        raise NotImplementedError("Ns3LoRaAdapter: not implemented in V1")


def build_radio(cfg_values: dict) -> RadioModel:
    r = cfg_values["radio"]
    m = r.get("model", "simple_lora")
    if m == "simple_lora":
        return SimpleLoRaLink(**r)
    if m == "ns3":
        raise NotImplementedError("Ns3LoRaAdapter: not implemented in V1")
    raise ValueError(f"unknown radio model: {m}")
