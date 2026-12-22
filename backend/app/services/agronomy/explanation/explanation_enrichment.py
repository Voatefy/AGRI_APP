"""Ajout des explications déterministes aux résultats de recommandation.

Cette couche enrichit une copie des résultats du moteur.
Elle ne modifie ni les classifications, ni les statuts, ni les messages sources.
"""

from copy import deepcopy
from typing import Any

from app.services.agronomy.explanation.explanation_builder import (
    build_category_explanation,
    build_factor_explanation,
    build_recommendation_explanation,
    build_summary_explanation,
    build_system_explanation,
)


def _validate_mapping(value: Any, context: str) -> dict[str, Any]:
    """Vérifie qu'un élément structurel est un dictionnaire."""
    if not isinstance(value, dict):
        raise ValueError(f"{context} doit être un dictionnaire.")
    return value


def _optional_list(source: dict[str, Any], key: str) -> list:
    """Retourne une liste facultative ou rejette une structure incorrecte."""
    value = source.get(key)

    if value is None:
        return []

    if not isinstance(value, list):
        raise ValueError(
            f"Le champ « {key} » doit être une liste ou None."
        )

    return value


def _enrich_factor(factor: dict[str, Any]) -> None:
    _validate_mapping(factor, "Le facteur")
    factor["explanation"] = build_factor_explanation(factor)


def _enrich_category(category: dict[str, Any]) -> None:
    _validate_mapping(category, "La catégorie")

    for factor in _optional_list(category, "factors"):
        _enrich_factor(factor)

    category["explanation"] = build_category_explanation(category)


def _enrich_system(
    system: dict[str, Any],
    farmer_observations: dict[str, Any] | None = None,
) -> None:
    _validate_mapping(system, "Le système de production")

    _enrich_irrigation_operational_feasibility(
        system,
        farmer_observations,
    )

    for factor in _optional_list(system, "limiting_factors"):
        _enrich_factor(factor)

    for category in _optional_list(system, "categories"):
        _enrich_category(category)

    system["explanation"] = build_system_explanation(system)
    system["recommendation_explanation"] = (
        build_recommendation_explanation(system)
    )


def _observation_value(observations: dict[str, Any], variable: str) -> Any:
    """Extrait une valeur simple ou la valeur d'une observation structurée."""
    value = observations.get(variable)

    if isinstance(value, dict):
        return value.get("value")

    return value


def _enrich_irrigation_operational_feasibility(
    system: dict[str, Any],
    farmer_observations: dict[str, Any] | None,
) -> None:
    """Décrit la disponibilité déclarée de l'eau pour le riz irrigué.

    Cette évaluation est indépendante du classement agronomique.
    Elle ne constitue pas une validation de la faisabilité globale.
    """
    if (
        system.get("crop_id") != "rice"
        or system.get("production_system_id") != "rice_irrigated_lowland"
    ):
        return

    observations = farmer_observations or {}
    water = observations.get("water", {})

    if not isinstance(water, dict):
        water = {}

    raw_availability = _observation_value(
        water,
        "irrigation_water_availability",
    )

    normalized = (
        raw_availability.strip().lower()
        if isinstance(raw_availability, str)
        else ""
    )

    aliases = {
        "available_full_season": "available_full_season",
        "available_all_season": "available_full_season",
        "disponible toute la saison": "available_full_season",

        "available_part_of_season": "available_part_of_season",
        "partially_available": "available_part_of_season",
        "disponible une partie de la saison": "available_part_of_season",

        "unavailable": "unavailable",
        "not_available": "unavailable",
        "indisponible": "unavailable",

        "unknown": "undetermined",
        "inconnu": "undetermined",
        "inconnue": "undetermined",
    }

    availability_status = aliases.get(normalized, "undetermined")

    messages = {
        "available_full_season": (
            "L'eau est déclarée disponible toute la saison. "
            "Cela ne confirme pas à lui seul la faisabilité globale "
            "du système irrigué : la source et la maîtrise de l'eau "
            "doivent également être examinées."
        ),
        "available_part_of_season": (
            "L'eau est déclarée disponible seulement une partie "
            "de la saison. La continuité de l'approvisionnement "
            "doit être vérifiée avant de considérer le système "
            "irrigué comme opérationnel."
        ),
        "unavailable": (
            "L'eau est déclarée indisponible. Dans les conditions "
            "rapportées, le système irrigué ne dispose pas de "
            "l'approvisionnement en eau nécessaire à son fonctionnement."
        ),
        "undetermined": (
            "La disponibilité de l'eau n'est pas suffisamment "
            "renseignée pour apprécier cette dimension opérationnelle."
        ),
    }

    source = _observation_value(water, "irrigation_water_source")
    control = _observation_value(water, "irrigation_water_control")

    missing_information = []

    if source is None or source == "":
        missing_information.append("irrigation_water_source")

    if control is None or control == "":
        missing_information.append("irrigation_water_control")

    system["operational_feasibility"] = {
        "assessment_scope": "water_availability_only",
        "status": availability_status,
        "water_availability": raw_availability,
        "water_source": source,
        "water_control": control,
        "missing_information": missing_information,
        "message": messages[availability_status],
    }


def enrich_recommendation_result(
    result: dict[str, Any],
    farmer_observations: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Retourne une copie enrichie sans modifier le résultat du moteur."""

    _validate_mapping(
        result,
        "Le résultat de recommandation",
    )

    enriched = deepcopy(result)

    summary = enriched.get("summary")
    if summary is not None:
        _validate_mapping(summary, "Le résumé")
        summary["explanation"] = build_summary_explanation(summary)

    for system in _optional_list(enriched, "recommendations"):
        _enrich_system(system, farmer_observations)

    for crop in _optional_list(enriched, "crop_evaluations"):
        _validate_mapping(crop, "L'évaluation de culture")

        for system in _optional_list(crop, "systems"):
            _enrich_system(system, farmer_observations)

    return enriched
