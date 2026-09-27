"""Single-scenario timeline for the playback view."""
from __future__ import annotations

import numpy as np

from simulation.core.detection import first_detection_time
from simulation.core.factory import build_models, study_area
from simulation.core.scenario import ScenarioBatch


def run_single(cfg, nodes_xy: np.ndarray, gateway_xy: np.ndarray, ignition_xy, frame_every_s: float = 60.0, grid_cell_m: float = 25.0, seed_offset: int = 0) -> dict:
    v = cfg.values()
    area = study_area(v)
    from simulation.core.factory import build_site

    site = build_site(v, area)
    models = build_models(v, area, None, site)
    w = v["weather"]
    batch = ScenarioBatch.single(float(ignition_xy[0]), float(ignition_xy[1]), w["wind_dir_deg"], w["wind_speed_ms"], w["temperature_c"], w["rh_pct"])
    from simulation.core.scenario import _class_factor
    from simulation.core.site import slope_factor

    f = 1.0
    if v["fire"].get("fuel_model") == "landcover" and site.landcover is not None:
        f *= float(_class_factor(site.landcover, batch.ix, batch.iy, v["fire"]["fuel_ros_factor"])[0])
    if v["fire"].get("slope_effect") and site.dem is not None:
        f *= float(slope_factor(site.dem.slope_deg(batch.ix, batch.iy))[0])
    if f != 1.0:
        batch = ScenarioBatch(batch.ix, batch.iy, batch.wind_dir_deg, batch.wind_speed_ms, batch.temperature_c, batch.rh_pct, np.array([f]))
    from simulation.core.noise import NoiseSource
    from simulation.core.sensors import NoiseWindow

    noise = NoiseSource(int(v["seed"]) + seed_offset, stream=7)
    t = models.t
    nodes_xy = np.asarray(nodes_xy, dtype=float).reshape(-1, 2)
    f = v["sensors"]["fusion"]
    thr = float(f["score_threshold"])

    readings_out, alerts = [], []
    if len(nodes_xy):
        conc = models.smoke.concentration(batch, nodes_xy, t, models.fire)
        rd = models.sensor.readings(conc, t, NoiseWindow(noise, 0, np.arange(len(nodes_xy))))
        score = models.sensor.anomaly_score(rd, t)
        det, conf = first_detection_time(score, t, thr, int(f["persistence_samples"]))
        pdr = models.radio.delivery_probability(nodes_xy, gateway_xy)
        for i in range(len(nodes_xy)):
            readings_out.append({
                "node": i,
                "conc": conc[0, i].round(2).tolist(),
                "pm25": rd["pm25"][0, i].round(2).tolist() if "pm25" in rd else None,
                "voc": rd["voc"][0, i].round(2).tolist() if "voc" in rd else None,
                "score": score[0, i].round(3).tolist(),
            })
            alerts.append({"node": i, "alert_t": None if not np.isfinite(det[0, i]) else float(det[0, i]), "confidence": float(conf[0, i]), "pdr": float(pdr[i])})
    first = [a["alert_t"] for a in alerts if a["alert_t"] is not None]

    # plume frames on a raster covering the disc
    r = area.radius_m
    xs = np.arange(-r + grid_cell_m / 2.0, r, grid_cell_m)
    gx, gy = np.meshgrid(xs, xs)
    pts = np.column_stack([gx.ravel(), gy.ravel()])
    idx = np.unique(np.clip(np.round(np.arange(0.0, t[-1] + 1e-9, frame_every_s) / (t[1] - t[0])).astype(int), 0, len(t) - 1))
    tf = t[idx]
    cg = models.smoke.concentration(batch, pts, tf, models.fire)[0]  # [points, frames]
    frames = [{"t": float(tf[j]), "conc": cg[:, j].reshape(gx.shape).round(1).tolist()} for j in range(len(tf))]
    return {
        "t": t.tolist(),
        "threshold": thr,
        "frames": frames,
        "grid": {"xs": xs.tolist(), "ys": xs.tolist(), "cell_m": grid_cell_m},
        "readings": readings_out,
        "alerts": alerts,
        "alert_time_s": min(first) if first else None,
        "ignition": {"x": float(ignition_xy[0]), "y": float(ignition_xy[1])},
        "fire_area_m2": np.atleast_2d(models.fire.area_m2(t, batch))[0].round(1).tolist() if hasattr(models.fire, "area_m2") else None,
    }
