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


def build_models(cfg_values: dict, area: StudyArea, risk_layer=None) -> Models:
    return Models(build_fire(cfg_values), build_smoke(cfg_values), build_sensor(cfg_values), build_radio(cfg_values), time_grid(cfg_values))


def study_area(cfg_values: dict) -> StudyArea:
    a = cfg_values["area"]
    return StudyArea(float(a["center_lat"]), float(a["center_lon"]), float(a["radius_m"]))
