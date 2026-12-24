from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.api.field_data import get_soil, get_climate
from app.services.agronomy.collection_store import (
    save_collection,
    TTL_SECONDS,
)

router = APIRouter(prefix="/agronomy", tags=["Collectes"])


class CollectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


@router.post("/collections", status_code=201)
def create_collection(request: CollectionRequest):
    lat, lon = request.latitude, request.longitude

    soil = get_soil(latitude=lat, longitude=lon)
    warnings = list(soil.get("warnings", []))

    try:
        climate = get_climate(latitude=lat, longitude=lon)
        warnings.extend(climate.get("warnings", []))
    except HTTPException as exc:
        if exc.status_code != 502:
            raise
        climate = {"observations": {"climate": {}}}
        warnings.append(
            "NASA POWER indisponible : analyse possible sans données climatiques."
        )

    collection_id = save_collection(
        latitude=lat,
        longitude=lon,
        soil=soil,
        climate=climate,
        warnings=warnings,
    )

    return {
        "collection_id": collection_id,
        "expires_in_seconds": TTL_SECONDS,
        "location": {"latitude": lat, "longitude": lon},
        "soil": soil,
        "climate": climate,
        "warnings": warnings,
    }
