"""Sampling uncertainty of Monte Carlo estimates."""
from __future__ import annotations

import numpy as np
from scipy.stats import norm


def _z(confidence: float) -> float:
    return float(norm.isf((1.0 - confidence) / 2.0))


def wilson(successes: int, n: int, confidence: float = 0.95) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    if n <= 0:
        return (0.0, 1.0)
    z = _z(confidence)
    p = successes / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    lo = 0.0 if successes <= 0 else float(max(0.0, centre - half))
    hi = 1.0 if successes >= n else float(min(1.0, centre + half))
    return (lo, hi)


def mean_ci(values: np.ndarray, confidence: float = 0.95) -> tuple[float, float]:
    """CI of the mean of values in [0, 1]: Wilson when all values are 0/1,
    otherwise mean ± z·s/√n clipped to [0, 1]."""
    v = np.asarray(values, dtype=float)
    n = v.size
    if n == 0:
        return (0.0, 1.0)
    if np.all((v == 0.0) | (v == 1.0)):
        return wilson(int(v.sum()), n, confidence)
    half = _z(confidence) * v.std(ddof=1) / np.sqrt(n) if n > 1 else 1.0
    m = float(v.mean())
    return (float(max(0.0, m - half)), float(min(1.0, m + half)))


def half_width(interval: tuple[float, float]) -> float:
    return (interval[1] - interval[0]) / 2.0
