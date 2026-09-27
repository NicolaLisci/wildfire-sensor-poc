"""Parameter with provenance (spec §18)."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

Provenance = Literal["measured", "literature", "assumed", "simulated"]


class Param(BaseModel):
    model_config = ConfigDict(frozen=True)
    value: Any
    provenance: Provenance
    source: str = ""
    note: str = ""


def P(value: Any, provenance: Provenance, source: str = "", note: str = "") -> Param:
    return Param(value=value, provenance=provenance, source=source, note=note)
