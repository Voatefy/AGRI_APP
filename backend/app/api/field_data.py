from fastapi import APIRouter, HTTPException, Query

from app.services.agronomy.isdasoil_service import (
    IsdaSoilService, IsdaSoilError, IsdaSoilAuthenticationError,
)
from app.services.agronomy.nasa_power_service import NasaPowerService, NasaPowerError
from app.services.agronomy.soil_observation_mapper import map_isdasoil_to_observations

router = APIRouter(prefix="/agronomy", tags=["Collecte agronomique"])


@router.get("/soil", summary="Collecter les données du sol au point GPS")
def get_soil(
    latitude: float = Query(..., ge=-90, le=90, allow_inf_nan=False),
    longitude: float = Query(..., ge=-180, le=180, allow_inf_nan=False),
):
    warnings = []
    try:
        with IsdaSoilService() as service:
            shallow = service.get_soil_properties(latitude, longitude, depth="0-20")
            try:
                surface = service.get_soil_properties(latitude, longitude, depth="0")
            except IsdaSoilAuthenticationError:
                raise
            except IsdaSoilError:
                surface = {"properties": {}}
                warnings.append("Données de surface indisponibles.")
    except IsdaSoilAuthenticationError:
        raise HTTPException(503, "Authentification iSDAsoil indisponible.") from None
    except IsdaSoilError:
        raise HTTPException(502, "Données iSDAsoil indisponibles.") from None
    profile = {
        "source": "iSDAsoil",
        "latitude": latitude,
        "longitude": longitude,
        "layers": {
            "0-20": shallow.get("properties", {}),
            "0": surface.get("properties", {}),
        },
    }
    return {
        "location": {"latitude": latitude, "longitude": longitude},
        "soil_profile": profile,
        "observations": map_isdasoil_to_observations(profile, soil_depth="0-20"),
        "warnings": warnings + [
            "Estimations modélisées au point GPS ; ne représentent pas une analyse de laboratoire ni toute la parcelle."
        ],
    }


@router.get("/climate", summary="Collecter les normales climatiques au point GPS")
def get_climate(
    latitude: float = Query(..., ge=-90, le=90, allow_inf_nan=False),
    longitude: float = Query(..., ge=-180, le=180, allow_inf_nan=False),
):
    try:
        with NasaPowerService() as service:
            observations = service.get_climate_observations(latitude, longitude)
    except NasaPowerError:
        raise HTTPException(502, "Données NASA POWER indisponibles.") from None
    return {
        "location": {"latitude": latitude, "longitude": longitude},
        "source": "NASA POWER",
        "observations": {"climate": observations},
        "warnings": ["Normales climatologiques modélisées, non prévisions de campagne."],
    }
