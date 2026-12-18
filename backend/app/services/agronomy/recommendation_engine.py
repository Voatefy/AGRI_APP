
from __future__ import annotations

from typing import Any

from app.services.agronomy.isdasoil_service import IsdaSoilService
from app.services.agronomy.soil_observation_mapper import (
    map_isdasoil_to_observations,
)
from app.services.agronomy.suitability_engine import (
    evaluate_all_crops,
    rank_production_systems,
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
    """Aplatit et classe les évaluations de tous les systèmes."""

    systems = [
        system
        for crop in crop_evaluations
        for system in crop["systems"]
    ]

    ranked = rank_production_systems(systems)

    recommendations = []

    for position, system in enumerate(ranked, start=1):
        recommendations.append({
            "rank": position,
            **system,
        })

    return recommendations


def _build_summary(
    recommendations: list[dict[str, Any]],
) -> dict[str, Any]:
    """Construit un résumé transparent des résultats."""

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

    for item in recommendations:
        suitability_class = item["suitability_class"]
        evaluation_status = item["evaluation_status"]

        classes[suitability_class] = (
            classes.get(suitability_class, 0) + 1
        )

        statuses[evaluation_status] = (
            statuses.get(evaluation_status, 0) + 1
        )

    return {
        "total_systems_evaluated": len(recommendations),
        "suitability_classes": classes,
        "evaluation_statuses": statuses,
        "has_evaluable_system": any(
            item["evaluation_status"] != "not_evaluable"
            for item in recommendations
        ),
    }


def generate_crop_recommendations(
    latitude: float,
    longitude: float,
    farmer_observations: dict[str, Any] | None = None,
    soil_service: Any | None = None,
) -> dict[str, Any]:
    """
    Réalise une analyse générale de la parcelle et classe les cultures.

    Données iSDAsoil utilisées :
    - propriétés du sol à 0-20 cm ;
    - pente à la profondeur de surface 0.

    Les autres informations agronomiques peuvent être fournies par
    l'agriculteur dans farmer_observations.

    soil_service est injectable pour les tests automatisés.
    """

    if not -90 <= latitude <= 90:
        raise ValueError("Latitude invalide.")

    if not -180 <= longitude <= 180:
        raise ValueError("Longitude invalide.")

    additional_observations = _validate_farmer_observations(
        farmer_observations
    )

    owns_service = soil_service is None

    service = soil_service or IsdaSoilService()

    try:
        # Les profils actuels utilisent les propriétés du sol
        # à 0-20 cm.
        shallow_layer = service.get_soil_properties(
            latitude=latitude,
            longitude=longitude,
            depth="0-20",
        )

        # La pente est une propriété de surface.
        surface_layer = service.get_soil_properties(
            latitude=latitude,
            longitude=longitude,
            depth="0",
        )

    finally:
        if owns_service:
            service.close()

    # Format de profil complet attendu par le mapper.
    soil_profile = {
        "source": "iSDAsoil",
        "latitude": latitude,
        "longitude": longitude,
        "layers": {
            "0-20": shallow_layer.get("properties", {}),
            "0": surface_layer.get("properties", {}),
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
    ]

    if not additional_observations:
        warnings.append(
            "Aucune donnée complémentaire sur l'eau, le drainage "
            "ou le climat n'a été fournie. Certaines évaluations "
            "peuvent donc rester partielles."
        )

    return {
        "analysis_type": "general_crop_recommendation",
        "location": {
            "latitude": latitude,
            "longitude": longitude,
        },
        "data_sources": {
            "soil": ["iSDAsoil"],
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
