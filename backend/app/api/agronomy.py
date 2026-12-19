from fastapi import APIRouter, HTTPException, status

from app.schemas.recommendation import (
    CropRecommendationRequest,
    CropRecommendationResponse,
)
from app.services.agronomy.isdasoil_service import (
    IsdaSoilAuthenticationError,
    IsdaSoilError,
)
from app.services.agronomy.recommendation_engine import (
    generate_crop_recommendations,
)


router = APIRouter(
    prefix="/agronomy",
    tags=["Agronomie"],
)


@router.post(
    "/recommendations",
    response_model=CropRecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="Recommandation générale des cultures",
    description=(
        "Analyse les conditions agronomiques associées à un point GPS "
        "et classe les systèmes de production du catalogue VOLIKO. "
        "Les propriétés du sol proviennent d'iSDAsoil et peuvent être "
        "complétées par des observations de l'agriculteur. "
        "Les résultats distinguent les recommandations validées, "
        "les propositions provisoires et les systèmes non évaluables."
    ),
)
def get_crop_recommendations(
    request: CropRecommendationRequest,
) -> CropRecommendationResponse:
    """Lance une analyse générale des cultures."""

    try:
        result = generate_crop_recommendations(
            latitude=request.latitude,
            longitude=request.longitude,
            farmer_observations=request.farmer_observations,
        )
        return CropRecommendationResponse.model_validate(result)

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
