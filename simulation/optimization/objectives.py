"""Objective and constraint helpers for placement optimisation."""
from __future__ import annotations

import numpy as np


def p_within(det_first: np.ndarray, target_s: float) -> float:
    """Share of scenarios detected within ``target_s`` seconds."""
    det_first = np.asarray(det_first, dtype=float)
    return float((det_first <= target_s).mean()) if det_first.size else 0.0


def meets(p: float, target_probability: float) -> bool:
    return p >= target_probability
