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


def _enrich_system(system: dict[str, Any]) -> None:
    _validate_mapping(system, "Le système de production")

    for factor in _optional_list(system, "limiting_factors"):
        _enrich_factor(factor)

    for category in _optional_list(system, "categories"):
        _enrich_category(category)

    system["explanation"] = build_system_explanation(system)
    system["recommendation_explanation"] = (
        build_recommendation_explanation(system)
    )


def enrich_recommendation_result(
    result: dict[str, Any],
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
        _enrich_system(system)

    for crop in _optional_list(enriched, "crop_evaluations"):
        _validate_mapping(crop, "L'évaluation de culture")

        for system in _optional_list(crop, "systems"):
            _enrich_system(system)

    return enriched
