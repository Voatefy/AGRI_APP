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


def _enrich_factor(factor: dict[str, Any]) -> None:
    factor["explanation"] = build_factor_explanation(factor)


def _enrich_category(category: dict[str, Any]) -> None:
    for factor in category.get("factors", []):
        _enrich_factor(factor)

    category["explanation"] = build_category_explanation(category)



def _enrich_system(system: dict[str, Any]) -> None:
    for factor in system.get("limiting_factors", []):
        _enrich_factor(factor)

    for category in system.get("categories", []):
        _enrich_category(category)

    system["explanation"] = build_system_explanation(system)

    recommendation_status = system.get("recommendation_status")

    if recommendation_status is not None:
        system["recommendation_explanation"] = (
            build_recommendation_explanation(system)
        )
    else:
        # Une évaluation brute n'est pas nécessairement
        # une recommandation : ne pas lui attribuer de statut.
        system.pop("recommendation_explanation", None)


def enrich_recommendation_result(
    result: dict[str, Any],
) -> dict[str, Any]:
    """Retourne une copie enrichie sans modifier le résultat du moteur."""

    if not isinstance(result, dict):
        raise ValueError("Le résultat de recommandation doit être un dictionnaire.")

    enriched = deepcopy(result)

    summary = enriched.get("summary")
    if isinstance(summary, dict):
        summary["explanation"] = build_summary_explanation(summary)

    for system in enriched.get("recommendations", []):
        _enrich_system(system)

    for crop in enriched.get("crop_evaluations", []):
        for system in crop.get("systems", []):
            _enrich_system(system)

    return enriched
