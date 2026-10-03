"""Pure functions behind the API endpoints (testable without HTTP)."""
from __future__ import annotations

import copy
import os

import numpy as np

from simulation.config import SimConfig
from simulation.core.factory import build_models, study_area
from simulation.core.monte_carlo import NOTICE, RESULTS_DIR, MonteCarloRunner, _jsonable, result_dict, save_run  # noqa: F401
from simulation.core.single import run_single
from simulation.core.terrain import build_risk_layer
from simulation.geo import check_latitude
from simulation.optimization.placement import optimize_greedy, place

MAX_SCENARIOS = 100_000  # local default; public deployments lower it with SIM_MAX_SCENARIOS


def max_scenarios() -> int:
    return int(os.environ.get("SIM_MAX_SCENARIOS", MAX_SCENARIOS))


def optimizer_enabled() -> bool:
    return os.environ.get("SIM_OPTIMIZER", "on").lower() not in ("off", "0", "false")


def results_dir() -> str:
    return os.environ.get("SIM_RESULTS_DIR", RESULTS_DIR)
_RISK_CACHE: dict = {}


class GuardError(ValueError):
    """Request outside the allowed envelope (HTTP 400)."""


def make_config(partial: dict | None) -> SimConfig:
    cfg = SimConfig.from_dict(copy.deepcopy(partial or {}))
    v = cfg.values()
    try:
        check_latitude(v["area"]["center_lat"])
    except ValueError as e:
        raise GuardError(str(e)) from e
    if v["weather"]["model"] == "era5":
        from simulation.core.era5 import can_fetch, find_climatology

        if find_climatology(float(v["area"]["center_lat"]), float(v["area"]["center_lon"])) is None and not can_fetch():
            raise GuardError("no local ERA5 climatology for this study area and no Copernicus credentials to download one")
    return cfg


def prepare_data(partial, progress=None) -> None:
    """Download what a run needs before taking the heavy-work lock (network waits)."""
    v = make_config(partial).values()
    if v["sensors"]["pms"].get("background_source") == "cams":
        from simulation.core.cams import ensure_background

        if progress:
            progress({"phase": "copernicus", "done": 0, "total": 1})
        ensure_background(float(v["area"]["center_lat"]), float(v["area"]["center_lon"]))
    if v["weather"]["model"] == "era5":
        from simulation.core.era5 import ensure_climatology

        if progress:
            progress({"phase": "copernicus", "done": 0, "total": 1})
        ensure_climatology(float(v["area"]["center_lat"]), float(v["area"]["center_lon"]))


def climatology_from(m: dict | None) -> dict | None:
    return None if m is None else {k: m[k] for k in ("name", "source_id", "grid_lat", "grid_lon", "period", "fetched", "distance_km") if k in m}


def climatology(lat: float, lon: float) -> dict | None:
    from simulation.core.era5 import find_climatology

    return climatology_from(find_climatology(lat, lon))


def _nominatim(q: str, lang: str) -> list[dict]:
    from simulation.sources.nominatim import search

    return search(q, lang)


def geocode(q: str, lang: str = "en") -> list[dict]:
    q = (q or "").strip()
    if not q:
        raise GuardError("empty search")
    if len(q) > 200:
        raise GuardError("search text too long")
    return [{"name": r.get("display_name", ""), "lat": float(r["lat"]), "lon": float(r["lon"])} for r in _nominatim(q, lang)]


def risk_layer_for(cfg: SimConfig):
    v = cfg.values()
    fh = bool(v["ignition"].get("fire_history"))
    key = (v["area"]["center_lat"], v["area"]["center_lon"], v["area"]["radius_m"], v["area"]["risk_cell_m"], repr(v["ignition"]["risk_weights"]), repr(v["ignition"]["risk_scales"]), fh)
    if key not in _RISK_CACHE:
        area = study_area(v)
        fires = None
        if fh:
            from simulation.core.site import fire_history

            fires = fire_history(area)[0]
        _RISK_CACHE[key] = build_risk_layer(area, v, fires=fires)
    return _RISK_CACHE[key]


def _needs_risk(v: dict) -> bool:
    return v["ignition"]["model"] == "risk_based" or v["placement"]["strategy"] == "risk_based"


def gateway_xy(cfg: SimConfig, gateway=None) -> np.ndarray:
    v = cfg.values()
    frame = study_area(v).frame
    if gateway:
        lat, lon = gateway
    elif v["radio"]["gateway_lat"] is not None and v["radio"]["gateway_lon"] is not None:
        lat, lon = v["radio"]["gateway_lat"], v["radio"]["gateway_lon"]
    else:
        return np.zeros(2)
    return np.array(frame.to_xy(lat, lon), dtype=float)


def nodes_xy(cfg: SimConfig, nodes=None, gateway=None, progress=None):
    """Nodes from the request (lat/lon) or from the configured strategy."""
    v = cfg.values()
    area = study_area(v)
    if nodes is not None:
        ll = np.asarray(nodes, dtype=float).reshape(-1, 2)
        if not len(ll):
            return np.zeros((0, 2)), None
        x, y = area.frame.to_xy(ll[:, 0], ll[:, 1])
        return np.column_stack([np.atleast_1d(x), np.atleast_1d(y)]), None
    rng = np.random.default_rng(int(v["seed"]))
    risk = risk_layer_for(cfg) if _needs_risk(v) else None
    p = v["placement"]
    if p["strategy"] == "optimized":
        if not optimizer_enabled():
            raise GuardError("optimized placement is disabled on this server")
        return optimize_greedy(cfg, area, risk, gateway_xy(cfg, gateway), rng, progress)
    return place(p["strategy"], int(p["node_count"]), area, rng, risk, p["manual_nodes"], float(p["min_distance_m"])), None


def to_latlon(cfg: SimConfig, xy: np.ndarray) -> list[list[float]]:
    frame = study_area(cfg.values()).frame
    if not len(xy):
        return []
    lat, lon = frame.to_latlon(xy[:, 0], xy[:, 1])
    return [[round(float(a), 7), round(float(b), 7)] for a, b in zip(np.atleast_1d(lat), np.atleast_1d(lon))]


def _check(cfg: SimConfig, n: int | None = None):
    mc = cfg.values()["monte_carlo"]
    if n is None and mc.get("mode") == "adaptive":
        n = int(mc["max_scenarios"])
    n = int(n if n is not None else mc["scenarios"])
    limit = max_scenarios()
    if n > limit or n < 1:
        raise GuardError(f"scenarios must be between 1 and {limit}")
    from simulation.core.fire import build_fire
    from simulation.core.plume import build_smoke

    v = cfg.values()
    build_fire(v), build_smoke(v)  # raise NotImplementedError for stub adapters
    if v["radio"]["model"] == "ns3":
        raise NotImplementedError("Ns3LoRaAdapter: not implemented in V1")


def data_sources(cfg: SimConfig, site=None, risk=None) -> list[dict]:
    """External datasets behind a run, with their versions (spec: copernicus-data §Behaviour)."""
    v = cfg.values()
    out = []
    if v["weather"]["model"] == "era5":
        from simulation.core.era5 import find_climatology

        m = find_climatology(float(v["area"]["center_lat"]), float(v["area"]["center_lon"]))
        if m:
            out.append({k: m[k] for k in ("source_id", "grid_lat", "grid_lon", "period", "fetched", "distance_km") if k in m})
    if site is not None:
        out.extend(site.sources.values())
    if risk is not None and getattr(risk, "provenance", ""):
        out.append({"source_id": "OSM-OVERPASS" if "OSM" in risk.provenance else "assumed", "detail": risk.provenance})
    return out


def main_risks(cfg: SimConfig) -> list[dict]:
    """Assumptions and model limits that most weaken the conclusion (keys are translated in the UI)."""
    r = cfg.resolved()
    out = []
    if r["sensors"]["pms"]["gain"]["provenance"] != "measured" or r["sensors"]["pms"]["noise_sigma_ug_m3"]["provenance"] != "measured":
        out.append({"key": "sensor_not_calibrated"})
    if r["plume"]["ground_fraction"]["provenance"] != "measured":
        out.append({"key": "ground_fraction_assumed"})
    if r["weather"]["model"]["value"] == "monte_carlo" and r["weather"]["wind_dir_dist"]["provenance"] == "assumed":
        out.append({"key": "weather_not_local"})
    if r["weather"]["model"]["value"] == "fixed":
        out.append({"key": "single_weather"})
    if r["radio"]["model"]["value"] == "simple_lora":
        out.append({"key": "radio_flat_terrain"})
    if r["fire"]["fuel_model"]["value"] == "uniform":
        out.append({"key": "vegetation_uniform"})
    if r["sensors"]["pms"]["background_ug_m3"]["provenance"] == "assumed":
        out.append({"key": "background_assumed"})
    return out


def apply_background(partial: dict) -> tuple[dict, dict | None]:
    """With background_source=cams, the PM background becomes the CAMS season median (literature)."""
    v = make_config(partial).values()
    if v["sensors"]["pms"].get("background_source") != "cams":
        return partial, None
    from simulation.core.cams import background_stats, find_background

    b = find_background(float(v["area"]["center_lat"]), float(v["area"]["center_lon"]))
    if b is None:
        return partial, None
    stats = background_stats(b, float(v["sensors"]["pms"]["pm_threshold_ug_m3"]), float(v["sensors"]["pms"]["gain"]))
    p = copy.deepcopy(partial or {})
    p.setdefault("sensors", {}).setdefault("pms", {})["background_ug_m3"] = {
        "value": round(stats["median"], 2), "provenance": "literature",
        "source": f"CAMS EAC4 PM2.5 median, {stats['period'][0]}–{stats['period'][1]} June–September, grid point {b['grid_lat']:.2f}N {b['grid_lon']:.2f}E"}
    return p, {**stats, "grid_lat": b["grid_lat"], "grid_lon": b["grid_lon"], "distance_km": b["distance_km"], "fetched": b.get("fetched")}


def montecarlo(partial, nodes=None, gateway=None, label="ui", save=True, n_scenarios=None, progress=None) -> dict:
    prepare_data(partial)  # no-op when the data are already there
    partial, background = apply_background(partial)
    cfg = make_config(partial)
    _check(cfg, n_scenarios)
    v = cfg.values()
    gw = gateway_xy(cfg, gateway)
    xy, trace = nodes_xy(cfg, nodes, gateway)
    risk = risk_layer_for(cfg) if v["ignition"]["model"] == "risk_based" else None
    cb = (lambda done, n: progress({"phase": "montecarlo", "done": done, "total": n})) if progress else None
    runner = MonteCarloRunner(cfg, xy, gw, risk)
    result = runner.run(progress=cb, n_scenarios=n_scenarios)
    sources = data_sources(cfg, runner.site, runner.risk)
    if background:
        sources.append({k: background[k] for k in ("source_id", "grid_lat", "grid_lon", "period", "fetched", "distance_km")})
    out = {"results": {**result_dict(result, cfg, xy, gw), "risks": main_risks(cfg), "data_sources": sources, "background": background}, "notice": NOTICE, "trace": trace}
    if save:
        out["run_id"] = save_run(result, cfg, xy, gw, out_dir=results_dir(), label=label)
    return out


def single(partial, ignition, nodes=None, gateway=None, frame_every_s=60.0, grid_cell_m=25.0) -> dict:
    cfg = make_config(partial)
    _check(cfg, 1)
    area = study_area(cfg.values())
    ix, iy = area.frame.to_xy(ignition[0], ignition[1])
    xy, _ = nodes_xy(cfg, nodes, gateway)
    out = run_single(cfg, xy, gateway_xy(cfg, gateway), (ix, iy), frame_every_s, max(float(grid_cell_m), 10.0))
    out["nodes"] = to_latlon(cfg, xy)
    return out


def _set_dotted(d: dict, dotted: str, value) -> dict:
    d = copy.deepcopy(d)
    cur = d
    keys = dotted.split(".")
    for k in keys[:-1]:
        cur = cur.setdefault(k, {})
    cur[keys[-1]] = value
    return d


def _stepped(progress, i: int, steps: int, per: int):
    """Progress of step i of a multi-run job, as scenarios done over the total."""
    if not progress:
        return None
    return lambda p: progress({"phase": p.get("phase"), "step": i + 1, "steps": steps, "done": i * per + p.get("done", 0), "total": steps * per})


def sensitivity(partial, parameter: str, values: list, nodes=None, gateway=None, scenarios=1000, progress=None) -> dict:
    rows = []
    replace_nodes = parameter.startswith("placement.")
    for i, val in enumerate(values):
        p = _set_dotted(partial or {}, parameter, val)
        res = montecarlo(p, None if replace_nodes else nodes, gateway, save=False, n_scenarios=int(scenarios), progress=_stepped(progress, i, len(values), int(scenarios)))["results"]
        m = res["metrics"]
        rows.append({
            "value": val,
            "p_within_target": m["p_within"][str(int(m["target_minutes"]))],
            "p_detection": m["p_detection"],
            "median_min": m["median_min"],
            "p_alert": m["p_alert"],
            "n_nodes": m["n_nodes"],
            "cost_total": res["cost"]["total"],
        })
    return {"parameter": parameter, "rows": rows, "notice": NOTICE}


def compare(configs: list, scenarios=2000, progress=None) -> dict:
    rows = []
    for i, c in enumerate(configs):
        res = montecarlo(c["config"], c.get("nodes"), c.get("gateway"), label=f"compare:{c['name']}", save=True, n_scenarios=int(scenarios), progress=_stepped(progress, i, len(configs), int(scenarios)))
        m, cost = res["results"]["metrics"], res["results"]["cost"]
        rows.append({
            "name": c["name"],
            "run_id": res.get("run_id"),
            "nodes": m["n_nodes"],
            "cost_total": cost["total"],
            "cost_per_km2": cost["per_km2"],
            "coverage_share": m["coverage_share"],
            "p_detection": m["p_detection"],
            "p_within_target": m["p_within"][str(int(m["target_minutes"]))],
            "p_within": m["p_within"],
            "median_min": m["median_min"],
            "p90_min": m["p90_min"],
            "p_alert": m["p_alert"],
            "mean_pdr": m["mean_pdr"],
        })
    return {"rows": rows, "notice": NOTICE}


def risk_grid(partial) -> dict:
    cfg = make_config(partial)
    layer = risk_layer_for(cfg)
    xs, ys, vals = layer.grid
    r = cfg.values()["area"]["radius_m"]
    gx, gy = np.meshgrid(xs, ys)
    vals = np.where(np.hypot(gx, gy) <= r, vals, np.nan)
    return _jsonable({"xs": xs, "ys": ys, "values": vals.round(3), "provenance": layer.provenance})


def radio_grid(partial, gateway=None, cell_m=50.0) -> dict:
    cfg = make_config(partial)
    v = cfg.values()
    area = study_area(v)
    from simulation.core.factory import build_site

    models = build_models(v, area, None, build_site(v, area))
    r = area.radius_m
    xs = np.arange(-r + cell_m / 2.0, r, cell_m)
    gx, gy = np.meshgrid(xs, xs)
    pdr = models.radio.delivery_probability(np.column_stack([gx.ravel(), gy.ravel()]), gateway_xy(cfg, gateway)).reshape(gx.shape)
    pdr = np.where(np.hypot(gx, gy) <= r, pdr, np.nan)
    return _jsonable({"xs": xs, "ys": xs, "pdr": pdr.round(4), "provenance": "SimpleLoRaLink (log-distance + shadowing, flat terrain)"})


def placement_job(partial, gateway=None):
    """Callable for the job manager: optimised (or any) placement with progress."""
    cfg = make_config(partial)

    def run(progress):
        xy, trace = nodes_xy(cfg, None, gateway, progress)
        return {"nodes": to_latlon(cfg, xy), "trace": trace}

    return run


def check_request(partial, n_scenarios=None) -> None:
    """Validate a job request before it is queued (422/400/501 early)."""
    _check(make_config(partial), n_scenarios)


def historical_validation(partial, nodes=None, gateway=None, start_year: int = 2005, end_year: int = 2025, detection_radius_m: float = 100.0, progress=None) -> dict:
    """Retrospective CFVA spatial proxy coverage for the current network."""
    from simulation.core.historical import evaluate
    from simulation.sources.sardegna import load_range, study_bbox

    cfg = make_config(partial)
    area = study_area(cfg.values())
    xy, _ = nodes_xy(cfg, nodes, gateway)
    bbox = study_bbox(area.center_lat, area.center_lon, area.radius_m)
    events, source_years = load_range(start_year, end_year, bbox=bbox, progress=progress)
    result = evaluate(events, area, xy, detection_radius_m)
    result["source"] = {
        "source_id": "RAS-GEOPORTALE-CFVA-PERIMETERS",
        "years": [int(start_year), int(end_year)],
        "annual_layers": source_years,
    }
    return _jsonable(result)


def territory_layers(partial, which: str) -> dict:
    """Grids / polygons for the map: relief, vegetation, past fires."""
    from simulation.core import site as S

    cfg = make_config(partial)
    area = study_area(cfg.values())
    if which == "relief":
        dem = S.dem_layer(area)
        step = 2  # 60 m display grid
        return _jsonable({"xs": dem.xs[::step], "ys": dem.ys[::step], "values": dem.values[::step, ::step].round(1), "provenance": dem.provenance})
    if which == "vegetation":
        lc = S.landcover_layer(area)
        step = 2  # 40 m display grid
        return _jsonable({"xs": lc.xs[::step], "ys": lc.ys[::step], "values": lc.values[::step, ::step], "classes": S.WC_CLASSES, "provenance": lc.provenance})
    if which == "fires":
        fires, meta = S.fire_history(area)
        return {"fires": [{"date": f["date"], "year": f["year"], "area_ha": f["area_ha"], "commune": f["commune"], "rings": f["rings"]} for f in fires], "summary": meta, "provenance": "EFFIS burnt areas (EFFIS-BA)"}
    raise GuardError(f"unknown layer {which}")
