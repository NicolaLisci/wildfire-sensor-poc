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


def prune_enabled() -> bool:
    return os.environ.get("SIM_PRUNE", "on").lower() not in ("off", "0", "false")


def score_upper_bound(cfg_values: dict, models, batch, nodes_xy: np.ndarray) -> np.ndarray:
    """Upper bound [n, m] of the noise-free anomaly score over the horizon.

    Built from the plume equations with worst-case choices (maximum emission,
    smallest spread in the denominator, widest spread in the crosswind
    exponent) and the fact that the sensor lag and sample-and-hold never
    exceed the input maximum. The diffusive puff is bounded only by its
    arrival time, so pairs within calm_speed x horizon are never skipped.
    """
    from simulation.core.plume import ParametricPlumeModel, advective_bound_terms

    smoke = models.smoke
    n, m = batch.n, nodes_xy.shape[0]
    if not isinstance(smoke, ParametricPlumeModel):
        return np.full((n, m), np.inf)  # unknown model: never skip
    t = models.t
    q_max = models.fire.emission_rate(t, batch).max(axis=1)[:, None] * smoke.ground_fraction  # [n,1]
    r_fire = float(models.fire.radius_m(t).max()) if hasattr(models.fire, "radius_m") else np.inf
    adv, dif_possible, w_adv, w_dif = advective_bound_terms(smoke, batch, nodes_xy, float(t[-1]), r_fire)
    c_max = q_max * w_adv * adv
    c_max = np.where(dif_possible, np.inf, c_max)  # the puff is not bounded tightly: keep those pairs
    sens = models.sensor
    f = sens.fusion
    single = sens.node_type != "fusion"
    bound = np.zeros((n, m))
    if sens.has_pm:
        p = sens.pms
        bound += (1.0 if single else f["w_pm"]) * np.minimum(2.0, p["gain"] * c_max / p["pm_threshold_ug_m3"])
    if sens.has_voc:
        b = sens.bme
        bound += (1.0 if single else f["w_voc"]) * np.minimum(2.0, b["voc_per_pm"] * c_max / b["voc_threshold"])
        if b["t_gain_c_per_unit"] > 0 and f["w_trh"] > 0:
            bound += f["w_trh"] * np.minimum(2.0, b["t_gain_c_per_unit"] * c_max / max(b["voc_threshold"], 1e-9) / b["t_threshold_c"])
    return bound


def skip_margin(cfg_values: dict, models, n_pairs: int) -> float:
    """Score below which a pair can only alert through noise so extreme that the
    expected number of changed detections in the whole run stays below 1e-3."""
    from scipy.stats import norm

    sens = models.sensor
    f = sens.fusion
    single = sens.node_type != "fusion"
    var = 0.0
    if sens.has_pm:
        var += ((1.0 if single else f["w_pm"]) * sens.pms["noise_sigma_ug_m3"] / sens.pms["pm_threshold_ug_m3"]) ** 2
    if sens.has_voc:
        var += ((1.0 if single else f["w_voc"]) * sens.bme["noise_sigma"] / sens.bme["voc_threshold"]) ** 2
    sd = float(np.sqrt(var))
    thr = float(f["score_threshold"])
    if sd == 0.0:
        return thr
    persistence = max(int(f["persistence_samples"]), 1)
    windows = max(len(models.t), 1) * max(n_pairs, 1)
    p_sample = (1e-3 / windows) ** (1.0 / persistence)
    return thr - float(norm.isf(p_sample)) * sd


def _pairwise(cfg_values, models, batch, nodes_xy, noise, scen0, ids, keep, det, conf):
    """Evaluate only the (scenario, node) pairs in ``keep`` [n, m] bool."""
    from simulation.core.scenario import ScenarioBatch
    from simulation.core.sensors import PairNoise

    f = cfg_values["sensors"]["fusion"]
    si, ni = np.nonzero(keep)
    k = len(models.t)
    step = max(1, cell_budget() // k)
    for a in range(0, len(si), step):
        s_idx, n_idx = si[a:a + step], ni[a:a + step]
        sub = ScenarioBatch(*(getattr(batch, fld)[s_idx] for fld in batch.__dataclass_fields__))
        conc = models.smoke.concentration(sub, nodes_xy[n_idx][:, None, :], models.t, models.fire)  # [P,1,k]
        rd = models.sensor.readings(conc, models.t, PairNoise(noise, scen0 + s_idx, ids[n_idx]), full=False)
        del conc
        score = models.sensor.anomaly_score(rd, models.t)
        del rd
        d, c = first_detection_time(score, models.t, float(f["score_threshold"]), int(f["persistence_samples"]))
        det[s_idx, n_idx], conf[s_idx, n_idx] = d[:, 0], c[:, 0]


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
    if prune_enabled():
        keep = score_upper_bound(cfg_values, models, batch, nodes_xy) > skip_margin(cfg_values, models, n * m)
        if keep.mean() < 0.9:  # worth it: evaluate only pairs that can alert
            _pairwise(cfg_values, models, batch, nodes_xy, noise, scen0, ids, keep, det, conf)
            return det, conf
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
