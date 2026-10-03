"""FastAPI app. Run with ``make run`` (uvicorn simulation.api.server:app)."""
from __future__ import annotations

import os
import threading
import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from simulation import MODEL_VERSION
from simulation.api import service
from simulation.api.jobs import HEAVY, MANAGER
from simulation.api.schemas import AnalysisRequest, FeasibilityRequest, CompareRequest, ConfigRequest, HistoricalRequest, SensitivityRequest, SingleRequest
from simulation.core import analysis
from simulation.core import monte_carlo

app = FastAPI(title="Wildfire Sensor Network Simulator", version=MODEL_VERSION)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])


def _call(fn, *a, heavy: bool = False, **kw):
    try:
        if heavy:  # one heavy computation at a time: memory stays bounded on small instances
            with HEAVY:
                return fn(*a, **kw)
        return fn(*a, **kw)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.errors(include_url=False, include_context=False)) from e
    except NotImplementedError as e:
        raise HTTPException(status_code=501, detail=str(e)) from e
    except service.GuardError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.get("/api/health")
def health():
    return {"ok": True, "model_version": MODEL_VERSION}


@app.get("/api/config/default")
def default_config():
    cfg = service.make_config({})
    return {"config": cfg.resolved(), "values": cfg.values(), "model_version": MODEL_VERSION, "notice": service.NOTICE, "limits": {"max_scenarios": service.max_scenarios(), "optimizer": service.optimizer_enabled()}}


@app.post("/api/placement")
def placement(req: ConfigRequest):
    def go():
        cfg = service.make_config(req.config)
        xy, trace = service.nodes_xy(cfg, None, req.gateway)
        return {"nodes": service.to_latlon(cfg, xy), "trace": trace}

    heavy = (req.config.get("placement") or {}).get("strategy") == "optimized"
    return _call(go, heavy=heavy)


@app.post("/api/jobs/placement")
def job_placement(req: ConfigRequest):
    def validated():
        service.make_config(req.config)  # 422 / 400 before queueing
        if (req.config.get("placement") or {}).get("strategy") == "optimized" and not service.optimizer_enabled():
            raise service.GuardError("optimized placement is disabled on this server")
        return MANAGER.submit("placement", service.placement_job(req.config, req.gateway))

    job = _call(validated)
    return {"job_id": job.id, "status": job.status}


def _submit(kind: str, validate, run):
    def go():
        validate()
        return MANAGER.submit(kind, run)

    job = _call(go)
    return {"job_id": job.id, "status": job.status}


def _with_data(partial, heavy_fn):
    """Job body: download missing data outside the heavy lock, then compute under it."""
    def run(progress):
        service.prepare_data(partial, progress)
        with HEAVY:
            return heavy_fn(progress)
    return run


@app.post("/api/jobs/montecarlo")
def job_montecarlo(req: ConfigRequest):
    def go():
        service.check_request(req.config)
        return MANAGER.submit("montecarlo", _with_data(req.config, lambda progress: service.montecarlo(req.config, req.nodes, req.gateway, req.label, progress=progress)), heavy=False)

    job = _call(go)
    return {"job_id": job.id, "status": job.status}


@app.post("/api/jobs/sensitivity")
def job_sensitivity(req: SensitivityRequest):
    def validate():
        service.check_request(req.config, req.scenarios)
        if not req.values or len(req.values) > 25:
            raise service.GuardError("between 1 and 25 values")

    return _submit("sensitivity", validate,
                   lambda progress: service.sensitivity(req.config, req.parameter, req.values, req.nodes, req.gateway, req.scenarios, progress=progress))


@app.post("/api/jobs/compare")
def job_compare(req: CompareRequest):
    def validate():
        for c in req.configs:
            service.check_request(c.config, req.scenarios)

    return _submit("compare", validate, lambda progress: service.compare([c.model_dump() for c in req.configs], req.scenarios, progress=progress))


@app.post("/api/jobs/tornado")
def job_tornado(req: AnalysisRequest):
    return _submit("tornado", lambda: service.check_request(req.config, req.scenarios),
                   lambda progress: analysis.tornado(req.config, req.nodes, req.gateway, req.scenarios, progress=progress))


@app.post("/api/jobs/robustness")
def job_robustness(req: AnalysisRequest):
    def validate():
        service.check_request(req.config, req.scenarios)
        if not 2 <= req.sets <= 64:
            raise service.GuardError("sets must be between 2 and 64")

    return _submit("robustness", validate, lambda progress: analysis.robustness(req.config, req.nodes, req.gateway, req.sets, req.scenarios, progress=progress))


@app.post("/api/jobs/feasibility")
def job_feasibility(req: FeasibilityRequest):
    from simulation.core.feasibility import feasibility

    def validate():
        service.make_config(req.config)
        if not service.optimizer_enabled():
            raise service.GuardError("feasibility needs the placement optimizer, which is disabled on this server")
        if not (0 < req.required < 1) or req.budget_eur < 0 or req.target_minutes <= 0:
            raise service.GuardError("required must be in (0, 1), budget >= 0, target > 0")

    return _submit("feasibility", validate, lambda progress: feasibility(req.config, req.target_minutes, req.required, req.budget_eur, req.node_type, req.gateway, progress=progress))


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    job = MANAGER.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    return job.public()


@app.delete("/api/jobs/{job_id}")
def job_cancel(job_id: str):
    if not MANAGER.cancel(job_id):
        raise HTTPException(status_code=404, detail="job not found")
    return {"cancelled": True}


@app.post("/api/simulate/montecarlo")
def simulate_montecarlo(req: ConfigRequest):
    return _call(service.montecarlo, req.config, req.nodes, req.gateway, req.label, heavy=True)


@app.post("/api/simulate/single")
def simulate_single(req: SingleRequest):
    return _call(service.single, req.config, req.ignition, req.nodes, req.gateway, req.frame_every_s, req.grid_cell_m)


@app.post("/api/sensitivity")
def sensitivity(req: SensitivityRequest):
    return _call(service.sensitivity, req.config, req.parameter, req.values, req.nodes, req.gateway, req.scenarios, heavy=True)


@app.post("/api/compare")
def compare(req: CompareRequest):
    return _call(service.compare, [c.model_dump() for c in req.configs], req.scenarios, heavy=True)


@app.post("/api/jobs/historical")
def job_historical(req: HistoricalRequest):
    def validate():
        service.make_config(req.config)
        if req.start_year < 2005 or req.end_year > 2025 or req.start_year > req.end_year:
            raise service.GuardError("historical years must be within 2005-2025")
        if req.detection_radius_m <= 0 or req.detection_radius_m > 5000:
            raise service.GuardError("detection_radius_m must be between 0 and 5000")

    return _submit(
        "historical",
        validate,
        lambda progress: service.historical_validation(
            req.config, req.nodes, req.gateway, req.start_year, req.end_year,
            req.detection_radius_m, progress=progress,
        ),
    )


@app.post("/api/layers/risk")
def layer_risk(req: ConfigRequest):
    return _call(service.risk_grid, req.config)


@app.post("/api/layers/territory/{which}")
def layer_territory(which: str, req: ConfigRequest):
    return _call(service.territory_layers, req.config, which)


@app.post("/api/layers/radio")
def layer_radio(req: ConfigRequest):
    return _call(service.radio_grid, req.config, req.gateway)


@app.get("/api/geocode")
def geocode(q: str, lang: str = "en"):
    try:
        return service.geocode(q, lang)
    except service.GuardError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except OSError as e:
        raise HTTPException(status_code=502, detail=f"place search unavailable: {e}") from e


@app.get("/api/climatology")
def climatology(lat: float, lon: float):
    from simulation.core import era5

    return {"climatology": service.climatology(lat, lon), "can_fetch": era5.can_fetch()}


class _Point(BaseModel):
    lat: float
    lon: float


@app.post("/api/jobs/climatology")
def job_climatology(req: _Point):
    from simulation.core import era5

    def validate():
        from simulation.geo import check_latitude

        check_latitude(req.lat)
        if not era5.can_fetch():
            raise service.GuardError("this server has no Copernicus credentials")

    def run(progress):
        t0 = time.time()
        progress({"phase": "copernicus", "elapsed_s": 0})
        stop = threading.Event()

        def tick():
            while not stop.wait(2.0):
                try:
                    progress({"phase": "copernicus", "elapsed_s": round(time.time() - t0)})
                except Exception:  # noqa: BLE001
                    return

        threading.Thread(target=tick, daemon=True).start()
        try:
            return service.climatology_from(era5.ensure_climatology(req.lat, req.lon))
        finally:
            stop.set()

    def go():
        validate()
        return MANAGER.submit("climatology", run, heavy=False)

    job = _call(go)
    return {"job_id": job.id, "status": job.status}


@app.get("/api/runs")
def runs():
    return monte_carlo.list_runs(service.results_dir())


@app.get("/api/runs/{run_id}")
def run(run_id: str):
    try:
        return monte_carlo.load_run(run_id, service.results_dir())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail="run not found") from e


_DIST = os.path.join(os.path.dirname(__file__), "..", "..", "ui", "dist")
if os.path.isdir(_DIST):
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="ui")
