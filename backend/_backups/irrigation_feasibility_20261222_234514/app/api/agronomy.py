from fastapi import APIRouter, HTTPException, status

from app.schemas.recommendation import (
    CropRecommendationRequest,
    CropRecommendationResponse,
)
from app.services.agronomy.isdasoil_service import (
    IsdaSoilAuthenticationError,
    IsdaSoilError,
)
from app.services.agronomy.crop_catalog import CropCatalogError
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


@router.post(
    "/recommendations",
    response_model=CropRecommendationResponse,
    status_code=status.HTTP_200_OK,
    responses={
        422: {"description": "Données d'entrée ou observations invalides."},
        502: {"description": "Données iSDAsoil indisponibles."},
        503: {"description": "Catalogue ou authentification iSDAsoil indisponible."},
    },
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
            selection = {}
            if request.crop_id is not None:
                selection["crop_id"] = request.crop_id
            if request.production_system_id is not None:
                selection["production_system_id"] = (
                    request.production_system_id
                )

            result = generate_crop_recommendations(
                latitude=request.latitude,
                longitude=request.longitude,
                farmer_observations=request.farmer_observations,
                climate_service=climate_service,
                **selection,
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

    except CropCatalogError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Le catalogue agronomique est indisponible "
                "ou ne peut pas être chargé."
            ),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
