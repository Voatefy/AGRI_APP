from fastapi import APIRouter, HTTPException, status

from app.services.agronomy.crop_catalog import (
    CropCatalogError,
    list_crop_profiles,
)

from app.schemas.recommendation import (
    CropRecommendationRequest,
    CropRecommendationResponse,
)
from app.services.agronomy.isdasoil_service import (
    IsdaSoilAuthenticationError,
    IsdaSoilError,
)
from app.services.agronomy.nasa_power_service import NasaPowerService
from app.services.agronomy.recommendation_engine import (
    generate_crop_recommendations,
)
from app.services.agronomy.explanation.explanation_enrichment import (
    enrich_recommendation_result,
)


router = APIRouter(
    prefix="/agronomy",
    tags=["Agronomie"],
)


@router.get(
    "/crops",
    summary="Lister les cultures du catalogue",
)
def list_catalog_crops() -> dict:
    """Expose les informations nécessaires au sélecteur Flutter."""
    try:
        profiles = list_crop_profiles()
    except CropCatalogError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Le catalogue des cultures est indisponible.",
        ) from None

    return {
        "crops": [
            {
                "id": profile.id,
                "name": profile.name,
                "status": profile.status,
            }
            for profile in profiles
        ]
    }


@router.post(
    "/recommendations",
    response_model=CropRecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="Recommandation générale des cultures",
    description=(
        "Analyse les conditions agronomiques associées à un point GPS "
        "et classe les systèmes de production du catalogue VOLIKO. "
        "Les propriétés du sol proviennent d'iSDAsoil et les normales "
        "climatiques de NASA POWER. Les données peuvent être complétées "
        "par des observations de l'agriculteur. Les résultats distinguent "
        "les recommandations validées, les propositions provisoires "
        "et les systèmes non évaluables."
    ),
)
def get_crop_recommendations(
    request: CropRecommendationRequest,
) -> CropRecommendationResponse:
    """Lance une analyse générale des cultures."""

    try:
        # Le routeur possède le service et garantit sa fermeture.
        # Le moteur absorbe NasaPowerError pour poursuivre l'analyse
        # si NASA POWER est indisponible.
        with NasaPowerService() as climate_service:
            result = generate_crop_recommendations(
                latitude=request.latitude,
                longitude=request.longitude,
                farmer_observations=request.farmer_observations,
                crop_id=request.crop_id,
                climate_service=climate_service,
            )

        enriched_result = enrich_recommendation_result(result)
        return CropRecommendationResponse.model_validate(enriched_result)

    except IsdaSoilAuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Le service iSDAsoil n'est pas correctement configuré "
                "ou son authentification a échoué."
            ),
        ) from None

    except IsdaSoilError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "Impossible de récupérer les données pédologiques "
                "auprès du service iSDAsoil."
            ),
        ) from None

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
