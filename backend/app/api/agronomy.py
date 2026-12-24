from fastapi import APIRouter, HTTPException, status
from app.services.agronomy.collection_store import (
    get_collection,
    CollectionNotFoundError,
    CollectionLocationError,
)

from app.schemas.crop import (
    CropCatalogResponse,
    CropProfile,
    ProductionSystemProfile,
)
from app.schemas.recommendation import (
    CropRecommendationRequest,
    CropRecommendationResponse,
)
from app.services.agronomy.isdasoil_service import (
    IsdaSoilAuthenticationError,
    IsdaSoilError,
)
from app.services.agronomy.crop_catalog import (
    CropCatalogError,
    CropNotFoundError,
    ProductionSystemNotFoundError,
    get_crop_profile,
    get_production_system,
    list_crop_profiles,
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
    response_model=CropCatalogResponse,
    responses={
        503: {"description": "Catalogue agronomique indisponible."},
    },
    summary="Lister les cultures disponibles",
    description="Retourne les profils agronomiques chargés du catalogue actif.",
)
def list_crops():
    """Expose le catalogue de cultures sans effectuer d'analyse externe."""

    try:
        return {"crops": list_crop_profiles()}
    except CropCatalogError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Le catalogue agronomique est indisponible.",
        ) from exc


@router.get(
    "/crops/{crop_id}",
    response_model=CropProfile,
    responses={
        404: {"description": "Culture inconnue."},
        503: {"description": "Catalogue agronomique indisponible."},
    },
    summary="Consulter une culture",
)
def get_crop(crop_id: str):
    """Retourne un profil de culture et ses systèmes de production."""

    try:
        return get_crop_profile(crop_id)
    except CropNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except CropCatalogError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Le catalogue agronomique est indisponible.",
        ) from exc


@router.get(
    "/crops/{crop_id}/systems/{production_system_id}",
    response_model=ProductionSystemProfile,
    responses={
        404: {"description": "Culture ou système de production inconnu."},
        503: {"description": "Catalogue agronomique indisponible."},
    },
    summary="Consulter un système de production",
)
def get_crop_production_system(crop_id: str, production_system_id: str):
    """Retourne un système uniquement lorsqu'il appartient à la culture."""

    try:
        return get_production_system(crop_id, production_system_id)
    except (CropNotFoundError, ProductionSystemNotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except CropCatalogError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Le catalogue agronomique est indisponible.",
        ) from exc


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
        collected_data = None
        if request.collection_id is not None:
            try:
                collected_data = get_collection(
                    request.collection_id,
                    request.latitude,
                    request.longitude,
                )
            except CollectionNotFoundError:
                raise HTTPException(
                    status_code=404,
                    detail="Collecte absente ou expirée. Relancez la collecte.",
                ) from None
            except CollectionLocationError:
                raise HTTPException(
                    status_code=409,
                    detail="La collecte ne correspond pas aux coordonnées.",
                ) from None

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
                **({"collected_data": collected_data} if collected_data is not None else {}),
                **selection,
            )

        enriched_result = enrich_recommendation_result(
            result,
            farmer_observations=request.farmer_observations,
        )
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
