"""Per-node first detection time on the simulation time grid."""
from __future__ import annotations

import numpy as np


def first_detection_time(score: np.ndarray, t: np.ndarray, threshold: float, persistence: int = 1):
    """First time the score stays >= threshold for ``persistence`` samples.

    ``score`` is [n, m, k] on the time grid ``t``. Persistence counts grid
    steps; the grid step equals the sampling interval by default. Returns
    ``(det_time[n, m], confidence[n, m])`` with ``inf`` / 0 when a node never
    detects. Confidence is the score at detection over 2 x threshold,
    clipped to [0, 1] (score saturates at 2 per channel).
    """
    above = score >= threshold
    p = max(int(persistence), 1)
    if p > 1:
        c = np.cumsum(above, axis=-1, dtype=np.int32)
        run = c.copy()
        run[..., p:] = c[..., p:] - c[..., :-p]
        ok = run >= p
    else:
        ok = above
    any_ok = ok.any(axis=-1)
    k = np.argmax(ok, axis=-1)
    det = np.where(any_ok, t[k], np.inf)
    s_at = np.take_along_axis(score, k[..., None], axis=-1)[..., 0]
    conf = np.where(any_ok, np.clip(s_at / (2.0 * threshold), 0.0, 1.0), 0.0)
    return det, conf


def detection_matrix(cfg_values: dict, models, batch, nodes_xy: np.ndarray, rng: np.random.Generator):
    """Scenario x node detection times: plume -> sensor readings -> score."""
    f = cfg_values["sensors"]["fusion"]
    if nodes_xy.shape[0] == 0:
        return np.full((batch.n, 0), np.inf), np.zeros((batch.n, 0))
    conc = models.smoke.concentration(batch, nodes_xy, models.t, models.fire)
    readings = models.sensor.readings(conc, models.t, rng)
    score = models.sensor.anomaly_score(readings, models.t)
    return first_detection_time(score, models.t, float(f["score_threshold"]), int(f["persistence_samples"]))
