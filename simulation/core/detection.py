"""Per-node first detection time on the simulation time grid."""
from __future__ import annotations

import os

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


def cell_budget() -> int:
    """Max scenario x node x time cells held at once (each array = 8 bytes/cell).

    Default 250k cells = 2 MB per array; the pipeline keeps about 15 such
    arrays alive, so a chunk peaks around 30 MB whatever the run size.
    """
    return int(os.environ.get("SIM_CELL_BUDGET", 250_000))


def detection_matrix(cfg_values: dict, models, batch, nodes_xy: np.ndarray, noise, scen0: int = 0, node_ids=None):
    """Scenario x node detection times: plume -> sensor readings -> score.

    Works in memory-bounded chunks over scenarios (multiples of the noise
    block) and nodes; results do not depend on the chunking. ``noise`` is a
    NoiseSource (chunk-invariant) or a plain Generator (single chunk).
    """
    from simulation.core.noise import BLOCK, NoiseSource
    from simulation.core.sensors import NoiseWindow, RngNoise

    f = cfg_values["sensors"]["fusion"]
    n, m, k = batch.n, nodes_xy.shape[0], len(models.t)
    det = np.full((n, m), np.inf)
    conf = np.zeros((n, m))
    if m == 0 or n == 0:
        return det, conf
    ids = np.arange(m) if node_ids is None else np.asarray(node_ids)
    if not isinstance(noise, NoiseSource):  # plain generator: one chunk, legacy behaviour
        conc = models.smoke.concentration(batch, nodes_xy, models.t, models.fire)
        rd = models.sensor.readings(conc, models.t, RngNoise(noise), full=False)
        return first_detection_time(models.sensor.anomaly_score(rd, models.t), models.t, float(f["score_threshold"]), int(f["persistence_samples"]))
    budget = cell_budget()
    s_step = max(BLOCK, (budget // max(k, 1)) // BLOCK * BLOCK)
    for s0 in range(0, n, s_step):
        s1 = min(n, s0 + s_step)
        sub = batch.subset(slice(s0, s1))
        m_step = max(1, budget // ((s1 - s0) * k))
        for j0 in range(0, m, m_step):
            j1 = min(m, j0 + m_step)
            conc = models.smoke.concentration(sub, nodes_xy[j0:j1], models.t, models.fire)
            rd = models.sensor.readings(conc, models.t, NoiseWindow(noise, scen0 + s0, ids[j0:j1]), full=False)
            del conc
            score = models.sensor.anomaly_score(rd, models.t)
            del rd
            d, c = first_detection_time(score, models.t, float(f["score_threshold"]), int(f["persistence_samples"]))
            det[s0:s1, j0:j1], conf[s0:s1, j0:j1] = d, c
    return det, conf
