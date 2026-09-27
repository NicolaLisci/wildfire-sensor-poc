"""Chunked Monte Carlo runner, aggregate metrics and reproducible run records."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import subprocess
from dataclasses import dataclass, field

import numpy as np

from simulation import MODEL_VERSION
from simulation.config import SimConfig
from simulation.core.cost import CostModel
from simulation.core.detection import detection_matrix
from simulation.core.factory import build_models, study_area
from simulation.core.scenario import make_scenarios
from simulation.core.terrain import build_risk_layer

NOTICE = (
    "Simulated with declared parametric models under the assumptions recorded in this file. "
    "Results are comparative decision support, not a prediction of real-world performance."
)
RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results")


@dataclass
class RunResult:
    metrics: dict
    latency_hist: dict
    ignitions: dict
    heatmap: dict
    node_contribution: list
    coverage_gaps: list
    pdr_per_node: list
    cost: dict
    risk_provenance: str = ""
    extra: dict = field(default_factory=dict)


class MonteCarloRunner:
    def __init__(self, cfg: SimConfig, nodes_xy: np.ndarray, gateway_xy: np.ndarray, risk_layer=None):
        self.cfg, self.v = cfg, cfg.values()
        self.nodes = np.asarray(nodes_xy, dtype=float).reshape(-1, 2)
        self.gateway = np.asarray(gateway_xy, dtype=float)
        self.area = study_area(self.v)
        self.risk = risk_layer
        if self.risk is None and self.v["ignition"]["model"] == "risk_based":
            self.risk = build_risk_layer(self.area, self.v)
        from simulation.core.factory import build_site

        self.site = build_site(self.v, self.area)
        self.models = build_models(self.v, self.area, self.risk, self.site)

    def run(self, progress=None, n_scenarios: int | None = None) -> RunResult:
        v = self.v
        from simulation.core.noise import BLOCK, NoiseSource
        from simulation.core.scenario import make_scenarios_blocked
        from simulation.core.stats import half_width, mean_ci

        mc = v["monte_carlo"]
        adaptive = mc.get("mode", "fixed") == "adaptive" and n_scenarios is None
        if adaptive:
            n_min = max(BLOCK, int(mc["min_scenarios"]) // BLOCK * BLOCK)
            n = max(n_min, int(mc["max_scenarios"]))
            checkpoints = []
            c = n_min
            while c < n:
                checkpoints.append(c)
                c *= 2
            checkpoints.append(n)
        else:
            n = int(n_scenarios or mc["scenarios"])
            checkpoints = [n]
        # chunks are whole noise blocks so that results do not depend on the chunk size
        chunk = max(BLOCK, int(v["monte_carlo"]["chunk_size"]) // BLOCK * BLOCK)
        seed = int(v["seed"])
        all_scen = make_scenarios_blocked(v, self.area, self.risk, n, seed, 0, site=self.site)
        noise = NoiseSource(seed, stream=1)
        pdr = self.models.radio.delivery_probability(self.nodes, self.gateway) if len(self.nodes) else np.zeros(0)
        target_s = float(v["detection"]["target_minutes"]) * 60.0

        t_first, node_first, conf, p_alert, p_alert_target, ix, iy = ([] for _ in range(7))
        done = 0
        stop_reason, achieved = None, None
        next_cp = 0
        while done < n:
            m = min(chunk, n - done, checkpoints[next_cp] - done)
            batch = all_scen.subset(slice(done, done + m))
            det, c = detection_matrix(v, self.models, batch, self.nodes, noise, scen0=done)
            if det.shape[1]:
                k = np.argmin(det, axis=1)
                tf = det[np.arange(m), k]
                node_first.append(np.where(np.isfinite(tf), k, -1))
                conf.append(np.where(np.isfinite(tf), c[np.arange(m), k], 0.0))
                p_alert.append(1.0 - np.prod(1.0 - pdr[None, :] * np.isfinite(det), axis=1))
                p_alert_target.append(1.0 - np.prod(1.0 - pdr[None, :] * (det <= target_s), axis=1))
            else:
                tf = np.full(m, np.inf)
                node_first.append(np.full(m, -1))
                conf.append(np.zeros(m))
                p_alert.append(np.zeros(m))
                p_alert_target.append(np.zeros(m))
            t_first.append(tf)
            ix.append(batch.ix)
            iy.append(batch.iy)
            done += m
            if progress:
                progress(done, n)
            if done >= checkpoints[next_cp]:
                if adaptive:
                    achieved = half_width(mean_ci(np.concatenate(p_alert_target), float(mc.get("confidence", 0.95))))
                    if achieved <= float(mc["target_half_width"]):
                        stop_reason = "precision reached"
                        break
                next_cp = min(next_cp + 1, len(checkpoints) - 1)
        if adaptive and stop_reason is None:
            stop_reason = "maximum scenarios"

        tf = np.concatenate(t_first)
        nf = np.concatenate(node_first)
        result = self._aggregate(tf, nf, np.concatenate(conf), np.concatenate(p_alert), np.concatenate(p_alert_target), np.concatenate(ix), np.concatenate(iy), pdr)
        if adaptive:
            result.metrics["adaptive"] = {"stopped_at": int(done), "target_half_width": float(mc["target_half_width"]), "achieved_half_width": float(achieved), "reason": stop_reason, "max_scenarios": int(n), "metric": "p_alert_within_target"}
        return result

    def _aggregate(self, tf, nf, conf_node, p_alert, p_alert_target, ix, iy, pdr) -> RunResult:
        v = self.v
        d = v["detection"]
        n = tf.size
        target_s = float(d["target_minutes"]) * 60.0
        det = np.isfinite(tf)
        lat_min = tf[det] / 60.0
        thresholds = sorted(set(int(x) for x in d["thresholds_min"]) | {int(d["target_minutes"])})
        metrics = {
            "n_scenarios": int(n),
            "n_nodes": int(len(self.nodes)),
            "p_detection": float(det.mean()),
            "p_within": {str(tm): float((tf <= tm * 60.0).mean()) for tm in thresholds},
            "p_alert": float(p_alert.mean()),
            "p_alert_within_target": float(p_alert_target.mean()),
            "median_min": float(np.median(lat_min)) if lat_min.size else None,
            "p90_min": float(np.percentile(lat_min, 90)) if lat_min.size else None,
            "mean_confidence": float(conf_node[det].mean()) if det.any() else None,
            "target_minutes": float(d["target_minutes"]),
            "mean_pdr": float(pdr.mean()) if pdr.size else None,
        }
        from simulation.core.stats import mean_ci, wilson

        conf = float(v["monte_carlo"].get("confidence", 0.95))
        metrics["ci95" if abs(conf - 0.95) < 1e-12 else "ci"] = {
            "confidence": conf,
            "p_detection": wilson(int(det.sum()), n, conf),
            "p_within": {str(tm): wilson(int((tf <= tm * 60.0).sum()), n, conf) for tm in thresholds},
            "p_alert": mean_ci(p_alert, conf),
            "p_alert_within_target": mean_ci(p_alert_target, conf),
        }
        edges = np.arange(0.0, float(d["horizon_s"]) / 60.0 + 1.0, 1.0)
        counts, _ = np.histogram(lat_min, bins=edges)
        latency_hist = {"edges_min": edges.tolist(), "counts": counts.tolist(), "undetected": int((~det).sum())}

        # heatmap of P(detection < target) by ignition cell
        r = self.area.radius_m
        cell = float(v["area"]["heatmap_cell_m"])
        xs = np.arange(-r + cell / 2.0, r, cell)
        nb = len(xs)
        bx = np.clip(((ix + r) // cell).astype(int), 0, nb - 1)
        by = np.clip(((iy + r) // cell).astype(int), 0, nb - 1)
        flat = by * nb + bx
        cnt = np.bincount(flat, minlength=nb * nb).reshape(nb, nb)
        hit = np.bincount(flat, weights=(tf <= target_s).astype(float), minlength=nb * nb).reshape(nb, nb)
        with np.errstate(invalid="ignore", divide="ignore"):
            p = np.where(cnt >= int(d["min_heatmap_samples"]), hit / np.maximum(cnt, 1), np.nan)
        gx, gy = np.meshgrid(xs, xs)
        inside = np.hypot(gx, gy) <= r
        p = np.where(inside, p, np.nan)
        gap = inside & np.isfinite(p) & (p < float(d["gap_threshold"]))
        covered = inside & np.isfinite(p) & (p >= float(d["gap_threshold"]))
        measured = inside & np.isfinite(p)
        # protected area: share of measured cells above the gap threshold, scaled to the study area
        protected_km2 = self.area.area_km2 * (covered.sum() / measured.sum()) if measured.any() else 0.0

        contrib = np.bincount(nf[nf >= 0], minlength=len(self.nodes)).astype(float)
        contrib = (contrib / contrib.sum()).tolist() if contrib.sum() > 0 else [0.0] * len(self.nodes)

        keep = min(int(v["monte_carlo"]["keep_ignitions"]), n)
        ignitions = {
            "x": ix[:keep].round(1).tolist(),
            "y": iy[:keep].round(1).tolist(),
            "t_min": [None if not np.isfinite(t) else round(t / 60.0, 2) for t in tf[:keep]],
            "node": nf[:keep].tolist(),
        }
        # end-to-end funnel and expected failure causes (radio is probabilistic)
        in_time = tf <= target_s
        causes = {
            "no_detection": (~det).astype(float),
            "late": (det & ~in_time).astype(float),
            "radio": in_time.astype(float) - p_alert_target,
        }
        fail_total = float(1.0 - p_alert_target.mean())
        share = {k: float(c.mean()) for k, c in causes.items()}
        failures = {"share": share, "of_failures": {k: (x / fail_total if fail_total > 1e-12 else 0.0) for k, x in share.items()}, "total": fail_total}
        fmap = {}
        for k, c in causes.items():
            acc = np.bincount(flat, weights=c, minlength=nb * nb).reshape(nb, nb)
            with np.errstate(invalid="ignore", divide="ignore"):
                fmap[k] = np.where(inside & (cnt >= int(d["min_heatmap_samples"])), acc / np.maximum(cnt, 1), np.nan)
        p_in = float(in_time.mean())
        funnel = {
            "detection_within_target": p_in,
            "delivery_given_detection": float(p_alert_target.mean() / p_in) if p_in > 0 else None,
            "end_to_end": float(p_alert_target.mean()),
        }
        cost = CostModel(v["cost"], v["sensors"]["node_type"]).summary(len(self.nodes), self.area.area_km2, protected_km2)
        metrics["coverage_share"] = float(covered.sum() / measured.sum()) if measured.any() else 0.0
        return RunResult(
            metrics=metrics,
            latency_hist=latency_hist,
            ignitions=ignitions,
            heatmap={"xs": xs, "ys": xs, "p": p, "counts": cnt, "cell_m": cell},
            node_contribution=contrib,
            coverage_gaps=np.column_stack([gx[gap], gy[gap]]).round(1).tolist(),
            pdr_per_node=pdr.round(4).tolist(),
            cost=cost,
            risk_provenance=getattr(self.risk, "provenance", "") if self.risk is not None else "",
            extra={"failures": failures, "failure_map": {"causes": list(causes), "xs": xs, "ys": xs, "share": fmap}, "funnel": funnel},
        )


def environment() -> dict:
    """Interpreter, libraries and platform: needed to interpret a record later."""
    import platform

    import numpy
    import scipy

    return {"python": platform.python_version(), "numpy": numpy.__version__, "scipy": scipy.__version__, "platform": f"{platform.system()} {platform.machine()}"}


def git_sha() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True, cwd=os.path.dirname(__file__)).stdout.strip() or "unknown"
    except Exception:  # noqa: BLE001
        return "unknown"


def _jsonable(o):
    if isinstance(o, np.ndarray):
        return [_jsonable(x) for x in o.tolist()] if o.ndim else _jsonable(o.item())
    if isinstance(o, float) and not np.isfinite(o):
        return None
    if isinstance(o, (np.floating,)):
        return _jsonable(float(o))
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, dict):
        return {k: _jsonable(x) for k, x in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(x) for x in o]
    return o


def result_dict(result: RunResult, cfg: SimConfig, nodes_xy, gateway_xy) -> dict:
    frame = study_area(cfg.values()).frame
    nodes_xy = np.asarray(nodes_xy, dtype=float).reshape(-1, 2)
    lat, lon = frame.to_latlon(nodes_xy[:, 0], nodes_xy[:, 1]) if len(nodes_xy) else (np.zeros(0), np.zeros(0))
    glat, glon = frame.to_latlon(float(gateway_xy[0]), float(gateway_xy[1]))
    hm = result.heatmap
    return _jsonable({
        "metrics": result.metrics,
        "latency_hist": result.latency_hist,
        "ignitions": result.ignitions,
        "heatmap": {"xs": hm["xs"], "ys": hm["ys"], "p": hm["p"], "counts": hm["counts"], "cell_m": hm["cell_m"]},
        "node_contribution": result.node_contribution,
        "coverage_gaps": result.coverage_gaps,
        "pdr_per_node": result.pdr_per_node,
        "cost": result.cost,
        "risk_provenance": result.risk_provenance,
        **result.extra,
        "nodes": [{"x": float(x), "y": float(y), "lat": float(a), "lon": float(b)} for (x, y), a, b in zip(nodes_xy, np.atleast_1d(lat), np.atleast_1d(lon))],
        "gateway": {"x": float(gateway_xy[0]), "y": float(gateway_xy[1]), "lat": glat, "lon": glon},
    })


def save_run(result: RunResult, cfg: SimConfig, nodes_xy, gateway_xy, out_dir: str = RESULTS_DIR, label: str = "") -> str:
    resolved = cfg.resolved()
    seed = int(cfg.values()["seed"])
    digest = hashlib.sha256(json.dumps(_jsonable(resolved), sort_keys=True).encode() + json.dumps(_jsonable(np.asarray(nodes_xy).tolist())).encode()).hexdigest()[:8]
    now = dt.datetime.now(dt.timezone.utc)
    run_id = f"{now:%Y%m%dT%H%M%SZ}-{digest}"
    record = {
        "run_id": run_id,
        "label": label,
        "timestamp": now.isoformat(),
        "model_version": MODEL_VERSION,
        "git_sha": git_sha(),
        "seed": seed,
        "environment": environment(),
        "notice": NOTICE,
        "config": _jsonable(resolved),
        "results": result_dict(result, cfg, nodes_xy, gateway_xy),
    }
    path = os.path.join(out_dir, run_id)
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, "run.json"), "w", encoding="utf-8") as fh:
        json.dump(record, fh)
    return run_id


def load_run(run_id: str, out_dir: str = RESULTS_DIR) -> dict:
    if "/" in run_id or ".." in run_id:
        raise ValueError("invalid run id")
    with open(os.path.join(out_dir, run_id, "run.json"), encoding="utf-8") as fh:
        return json.load(fh)


def list_runs(out_dir: str = RESULTS_DIR) -> list[dict]:
    out = []
    if not os.path.isdir(out_dir):
        return out
    for d in sorted(os.listdir(out_dir), reverse=True):
        p = os.path.join(out_dir, d, "run.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                r = json.load(fh)
            out.append({"run_id": r["run_id"], "label": r.get("label", ""), "timestamp": r["timestamp"], "model_version": r["model_version"], "metrics": r["results"]["metrics"]})
    return out
