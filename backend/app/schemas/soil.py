from typing import Any

from pydantic import BaseModel, ConfigDict


class SoilValue(BaseModel):
    model_config = ConfigDict(extra="allow")

    type: str | None = None
    unit: str | None = None
    value: float | int | str | None = None


class SoilDepth(BaseModel):
    model_config = ConfigDict(extra="allow")

    value: str
    unit: str | None = None


class SoilUncertaintyInterval(BaseModel):
    model_config = ConfigDict(extra="allow")

    confidence_interval: str
    lower_bound: float | None = None
    upper_bound: float | None = None


class SoilDataPoint(BaseModel):
    model_config = ConfigDict(extra="allow")

    depth: SoilDepth
    value: SoilValue
    uncertainty: (
        list[SoilUncertaintyInterval]
        | dict[str, Any]
        | None
    ) = None


class SoilPropertiesResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    properties: dict[str, list[SoilDataPoint]]