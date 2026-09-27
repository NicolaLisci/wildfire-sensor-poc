"""Build the model set from resolved config values."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from simulation.core.fire import FireModel, build_fire
from simulation.core.plume import SmokeModel, build_smoke
from simulation.core.radio import RadioModel, build_radio
from simulation.core.sensors import NodeSensorModel, build_sensor
from simulation.core.terrain import StudyArea


@dataclass
class Models:
    fire: FireModel
    smoke: SmokeModel
    sensor: NodeSensorModel
    radio: RadioModel
    t: np.ndarray  # simulation time grid, seconds


def time_grid(cfg_values: dict) -> np.ndarray:
    d = cfg_values["detection"]
    return np.arange(0.0, float(d["horizon_s"]) + 1e-9, float(d["dt_s"]))


def build_models(cfg_values: dict, area: StudyArea, risk_layer=None, site=None) -> Models:
    return Models(build_fire(cfg_values), build_smoke(cfg_values), build_sensor(cfg_values), build_radio(cfg_values, site), time_grid(cfg_values))


def needs_site(cfg_values: dict) -> dict:
    f, r, i = cfg_values["fire"], cfg_values["radio"], cfg_values["ignition"]
    return {"dem": bool(f.get("slope_effect")) or r.get("model") == "terrain_lora", "landcover": f.get("fuel_model") == "landcover", "fires": bool(i.get("fire_history"))}


def build_site(cfg_values: dict, area: StudyArea):
    """Territory layers the configuration asks for (downloaded once, then cached)."""
    from simulation.core import site as S

    need = needs_site(cfg_values)
    out = S.Site()
    if need["dem"]:
        out.dem = S.dem_layer(area)
        out.sources["dem"] = {**out.dem.meta, "source_id": "COP-DEM-30"}
    if need["landcover"]:
        out.landcover = S.landcover_layer(area)
        out.sources["landcover"] = {**out.landcover.meta, "source_id": "ESA-WC-2021"}
    if need["fires"]:
        out.fires, meta = S.fire_history(area)
        out.sources["fires"] = meta
    return out


def study_area(cfg_values: dict) -> StudyArea:
    a = cfg_values["area"]
    return StudyArea(float(a["center_lat"]), float(a["center_lon"]), float(a["radius_m"]))
