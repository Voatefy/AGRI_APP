
from __future__ import annotations

from typing import Any

from app.services.agronomy.isdasoil_service import (
    IsdaSoilError,
    IsdaSoilService,
)
from app.services.agronomy.soil_observation_mapper import (
    map_isdasoil_to_observations,
)
from app.services.agronomy.suitability_engine import (
    evaluate_crop,
    evaluate_all_crops,
    rank_production_systems,
)

from app.services.agronomy.nasa_power_service import (
    NasaPowerError,
)
from app.services.agronomy.crop_catalog import (
    CropCatalogError,
    get_crop_profile,
    get_production_system,
)

OBSERVATION_CATEGORIES = ("soil", "water", "climate", "terrain")


def _validate_farmer_observations(
    observations: dict[str, Any] | None,
) -> dict[str, dict[str, Any]]:
    """Valide les observations complémentaires de l'agriculteur."""

    if observations is None:
        return {}

    if not isinstance(observations, dict):
        raise ValueError(
            "Les observations complémentaires doivent être un dictionnaire."
        )

    validated: dict[str, dict[str, Any]] = {}

    for category, values in observations.items():
        if category not in OBSERVATION_CATEGORIES:
            raise ValueError(
                f"Catégorie d'observation inconnue : {category}."
            )

        if not isinstance(values, dict):
            raise ValueError(
                f"Les observations de la catégorie '{category}' "
                "doivent être un dictionnaire."
            )

        validated[category] = dict(values)

    return validated


def _merge_observations(
    soil_observations: dict[str, dict[str, Any]],
    farmer_observations: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """
    Fusionne les observations sans écraser silencieusement une donnée.

    Si une variable est présente dans les deux sources, la fusion est
    refusée pour éviter de confondre une estimation iSDAsoil et une
    observation complémentaire de provenance différente.
    """

    merged = {
        category: dict(values)
        for category, values in soil_observations.items()
    }

    for category, values in farmer_observations.items():
        destination = merged.setdefault(category, {})

        conflicts = set(destination).intersection(values)

        if conflicts:
            names = ", ".join(sorted(conflicts))
            raise ValueError(
                f"Conflit d'observations dans '{category}' : {names}. "
                "Une variable ne peut pas être fusionnée automatiquement "
                "depuis plusieurs sources."
            )

        destination.update(values)

    return merged


def _build_ranked_recommendations(
    crop_evaluations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Construit une liste transparente des systèmes évalués.

    - Les systèmes non éligibles ne sont jamais recommandés.
    - Les systèmes complets issus de profils validés sont recommandés.
    - Les systèmes complets issus de profils provisoires sont présentés
      comme propositions provisoires.
    - Les systèmes N restent identifiés comme non adaptés.
    - Les systèmes incomplets restent sans rang.
    """

    systems = [
        system
        for crop in crop_evaluations
        for system in crop["systems"]
    ]

    eligible_systems = [
        system
        for system in systems
        if system.get("recommendation_eligible", True)
    ]

    excluded_systems = [
        system
        for system in systems
        if not system.get("recommendation_eligible", True)
    ]

    complete_candidates = [
        system
        for system in eligible_systems
        if system["evaluation_status"] == "complete"
        and system["suitability_class"] in {"S1", "S2", "S3"}
    ]

    validated_candidates = [
        system
        for system in complete_candidates
        if not system.get("is_provisional", False)
    ]

    provisional_candidates = [
        system
        for system in complete_candidates
        if system.get("is_provisional", False)
    ]

    remaining_systems = [
        system
        for system in eligible_systems
        if system not in complete_candidates
    ]

    ranked_validated = rank_production_systems(validated_candidates)
    ranked_provisional = rank_production_systems(provisional_candidates)
    ordered_remaining = rank_production_systems(remaining_systems)

    recommendations = []

    for position, system in enumerate(ranked_validated, start=1):
        recommendations.append({
            **system,
            "rank": position,
            "recommendation_status": "recommended",
        })

    for position, system in enumerate(ranked_provisional, start=1):
        recommendations.append({
            **system,
            "rank": position,
            "recommendation_status": "provisional",
        })

    for system in ordered_remaining:
        if system["suitability_class"] == "N":
            recommendation_status = "unsuitable"
        else:
            recommendation_status = "insufficient_data"

        recommendations.append({
            **system,
            "rank": None,
            "recommendation_status": recommendation_status,
        })

    for system in excluded_systems:
        recommendations.append({
            **system,
            "rank": None,
            "recommendation_status": "not_recommendable",
        })

    return recommendations


def _build_summary(
    recommendations: list[dict[str, Any]],
) -> dict[str, Any]:
    """Construit un résumé séparant résultats validés et provisoires."""

    classes = {
        "S1": 0,
        "S2": 0,
        "S3": 0,
        "N": 0,
        "UNKNOWN": 0,
    }

    statuses = {
        "complete": 0,
        "partial": 0,
        "not_evaluable": 0,
    }

    recommendation_statuses = {
        "recommended": 0,
        "provisional": 0,
        "unsuitable": 0,
        "insufficient_data": 0,
        "not_recommendable": 0,
    }

    for item in recommendations:
        suitability_class = item["suitability_class"]
        evaluation_status = item["evaluation_status"]
        recommendation_status = item["recommendation_status"]

        classes[suitability_class] = (
            classes.get(suitability_class, 0) + 1
        )

        statuses[evaluation_status] = (
            statuses.get(evaluation_status, 0) + 1
        )

        recommendation_statuses[recommendation_status] = (
            recommendation_statuses.get(recommendation_status, 0) + 1
        )

    ranked_count = recommendation_statuses["recommended"]
    provisional_count = recommendation_statuses["provisional"]
    unsuitable_count = recommendation_statuses["unsuitable"]
    insufficient_count = recommendation_statuses["insufficient_data"]
    excluded_count = recommendation_statuses["not_recommendable"]

    return {
        "total_systems_evaluated": len(recommendations),
        "suitability_classes": classes,
        "evaluation_statuses": statuses,
        "recommendation_statuses": recommendation_statuses,
        "total_ranked_recommendations": ranked_count,
        "total_provisional_proposals": provisional_count,
        "unsuitable_systems": unsuitable_count,
        "insufficient_data_systems": insufficient_count,
        "excluded_from_recommendations": excluded_count,
        "has_recommendations": ranked_count > 0,
        "has_provisional_proposals": provisional_count > 0,
        "has_determined_suitability": (
            ranked_count > 0
            or provisional_count > 0
            or unsuitable_count > 0
        ),
        "has_evaluable_system": (
            statuses["complete"] > 0
            or statuses["partial"] > 0
        ),
    }


def generate_crop_recommendations(
    latitude: float,
    longitude: float,
    farmer_observations: dict[str, Any] | None = None,
    soil_service: Any | None = None,
    climate_service: Any | None = None,
    crop_id: str | None = None,
    production_system_id: str | None = None,
) -> dict[str, Any]:
    """
    Réalise une analyse générale de la parcelle et classe les cultures.

    Données iSDAsoil utilisées :
    - propriétés du sol à 0-20 cm ;
    - pente à la profondeur de surface 0.

    NASA POWER fournit des normales climatiques 2001-2025 :
    - température moyenne annuelle ;
    - précipitations annuelles estimées à partir des normales mensuelles.

    La pluie annuelle n'est jamais substituée à la pluie de saison culturale.
    Les autres informations agronomiques peuvent être fournies par
    l'agriculteur dans farmer_observations.

    Les services sont injectables pour les tests automatisés.
    """

    if not -90 <= latitude <= 90:
        raise ValueError("Latitude invalide.")

    if not -180 <= longitude <= 180:
        raise ValueError("Longitude invalide.")

    additional_observations = _validate_farmer_observations(
        farmer_observations
    )

    # Valider la sélection avant tout appel aux services externes.
    if production_system_id is not None and crop_id is None:
        raise ValueError(
            "Le choix d'un système de production nécessite crop_id."
        )

    if crop_id is not None:
        try:
            get_crop_profile(crop_id)

            if production_system_id is not None:
                get_production_system(crop_id, production_system_id)

        except CropCatalogError as exc:
            raise ValueError(str(exc)) from exc

    owns_soil_service = soil_service is None
    service = soil_service or IsdaSoilService()

    surface_warning: str | None = None

    try:
        shallow_layer = service.get_soil_properties(
            latitude=latitude,
            longitude=longitude,
            depth="0-20",
        )

        surface_layer = None
        try:
            surface_layer = service.get_soil_properties(
                latitude=latitude,
                longitude=longitude,
                depth="0",
            )
        except IsdaSoilError:
            surface_warning = (
                "Les données iSDAsoil de surface 0 cm ne sont pas "
                "disponibles. Les critères dépendant de cette couche "
                "restent inconnus."
            )
    finally:
        if owns_soil_service:
            service.close()

    soil_profile = {
        "source": "iSDAsoil",
        "latitude": latitude,
        "longitude": longitude,
        "layers": {
            "0-20": shallow_layer.get("properties", {}),
            "0": (
                surface_layer.get("properties", {})
                if surface_layer is not None
                else {}
            ),
        },
    }

    soil_observations = map_isdasoil_to_observations(
        soil_profile,
        soil_depth="0-20",
    )

    observations = _merge_observations(
        soil_observations,
        additional_observations,
    )

    climate_sources: list[str] = []
    climate_warnings: list[str] = []

    if climate_service is not None:
        try:
            climate_data = climate_service.get_climate_observations(
                latitude=latitude,
                longitude=longitude,
            )

            if climate_data:
                observations = _merge_observations(
                    observations,
                    {"climate": climate_data},
                )
                climate_sources.append("NASA POWER")
            else:
                climate_warnings.append(
                    "NASA POWER n'a fourni aucune donnée climatique exploitable."
                )

        except NasaPowerError:
            # Une indisponibilité climatique ne doit pas bloquer
            # l'analyse pédologique ni l'évaluation des autres critères.
            climate_warnings.append(
                "Le service NASA POWER est temporairement indisponible. "
                "L'analyse continue sans ses données climatiques."
            )

    if production_system_id is not None and crop_id is None:
        raise ValueError(
            "Le choix d'un système de production nécessite crop_id."
        )

    if crop_id is not None:
        try:
            crop_evaluation = evaluate_crop(
                crop_id=crop_id,
                observations=observations,
            )
        except CropCatalogError as exc:
            raise ValueError(str(exc)) from exc

        if production_system_id is not None:
            systems = [
                system
                for system in crop_evaluation["systems"]
                if system["production_system_id"] == production_system_id
            ]
            if not systems:
                raise ValueError(
                    f"Le système '{production_system_id}' n'existe pas "
                    f"pour la culture '{crop_id}'."
                )
            crop_evaluation = {
                **crop_evaluation,
                "systems": systems,
            }

        crop_evaluations = [crop_evaluation]
    else:
        crop_evaluations = evaluate_all_crops(observations)

    recommendations = _build_ranked_recommendations(
        crop_evaluations
    )

    warnings = [
        (
            "Les propriétés iSDAsoil sont des estimations modélisées "
            "et non des analyses directes de laboratoire."
        ),
        (
            "La résolution spatiale d'iSDAsoil est d'environ 30 mètres. "
            "La précision peut être limitée pour les petites parcelles."
        ),
        (
            "Les profils agronomiques actuellement en statut draft "
            "produisent des évaluations provisoires."
        ),
        (
            "Les données absentes ne sont pas considérées comme favorables."
        ),
        (
            "Les normales climatiques NASA POWER représentent la période "
            "2001-2025 et ne constituent ni une prévision météorologique "
            "ni une mesure locale de la parcelle."
        ),
        (
            "Les précipitations annuelles ne remplacent pas les précipitations "
            "de la saison culturale. Les critères growing_season_rainfall "
            "restent non évalués en l'absence de données temporelles adaptées."
        ),
    ]

    warnings.extend(climate_warnings)

    if surface_warning is not None:
        warnings.append(surface_warning)

    if not additional_observations:
        warnings.append(
            "Aucune observation complémentaire de l'agriculteur n'a été "
            "fournie. Les critères dépendant notamment de l'eau disponible, "
            "du drainage ou des pratiques culturales peuvent rester partiels."
        )

    return {
        "analysis_type": "general_crop_recommendation",
        "location": {
            "latitude": latitude,
            "longitude": longitude,
        },
        "data_sources": {
            "soil": ["iSDAsoil"],
            "climate": climate_sources,
            "additional_observations": (
                "farmer" if additional_observations else None
            ),
        },
        "observations": observations,
        "summary": _build_summary(recommendations),
        "recommendations": recommendations,
        "crop_evaluations": crop_evaluations,
        "warnings": warnings,
    }
