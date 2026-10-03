"""Request models. Configs are partial dicts merged onto the defaults."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

LatLon = list[float]


class ConfigRequest(BaseModel):
    config: dict[str, Any] = Field(default_factory=dict)
    nodes: list[LatLon] | None = None
    gateway: LatLon | None = None
    label: str = "ui"


class SingleRequest(ConfigRequest):
    ignition: LatLon
    frame_every_s: float = 60.0
    grid_cell_m: float = 25.0


class SensitivityRequest(ConfigRequest):
    parameter: str
    values: list[Any]
    scenarios: int = 1000


class NamedConfig(BaseModel):
    name: str
    config: dict[str, Any] = Field(default_factory=dict)
    nodes: list[LatLon] | None = None
    gateway: LatLon | None = None


class CompareRequest(BaseModel):
    configs: list[NamedConfig]
    scenarios: int = 2000


class AnalysisRequest(ConfigRequest):
    scenarios: int = 1000
    sets: int = 16


class FeasibilityRequest(ConfigRequest):
    target_minutes: float = 10.0
    required: float = 0.9
    budget_eur: float = 3000.0
    node_type: str | None = None


class HistoricalRequest(ConfigRequest):
    start_year: int = 2005
    end_year: int = 2025
    detection_radius_m: float = 100.0
