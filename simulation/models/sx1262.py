"""Semtech SX1262 LoRa transceiver parameters (EU868)."""
from simulation.provenance import P

DATASHEET = "Semtech SX1261/2 datasheet rev 2.1 (2021), BW 125 kHz"

SX1262_DEFAULTS = {
    "tx_power_dbm": P(14.0, "literature", "ETSI EN 300 220 EU868 limit 14 dBm e.r.p.; SX1262 can reach 22 dBm"),
    "antenna_gain_tx_dbi": P(2.0, "assumed", "typical whip antenna on the node"),
    "antenna_gain_rx_dbi": P(3.0, "assumed", "typical outdoor gateway antenna"),
    "sensitivity_dbm": P(
        {"7": -124.0, "8": -127.0, "9": -130.0, "10": -133.0, "11": -135.0, "12": -137.0},
        "literature",
        f"{DATASHEET}: typical sensitivity per spreading factor",
    ),
}
