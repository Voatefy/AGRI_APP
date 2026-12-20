"""Contrôle de cohérence entre une explication et son résultat source."""

from typing import Any


def validate_explanation(
    explanation: dict[str, Any],
    source: dict[str, Any],
    *,
    source_class_key: str,
    source_status_key: str,
    source_recommendation_status_key: str | None = None,
) -> dict[str, Any]:
    """Vérifie la cohérence des informations conservées dans l'explication."""

    if not isinstance(explanation, dict):
        raise ValueError("L'explication doit être un dictionnaire.")

    if not isinstance(source, dict):
        raise ValueError("Le résultat source doit être un dictionnaire.")

    if not isinstance(explanation.get("message"), str):
        raise ValueError("Le message explicatif doit être une chaîne.")

    if not explanation["message"].strip():
        raise ValueError("Le message explicatif ne peut pas être vide.")

    expected_class = source.get(source_class_key)
    expected_status = source.get(source_status_key)

    if explanation.get("classification") != expected_class:
        raise ValueError(
            "La classification de l'explication diffère du résultat source."
        )

    if explanation.get("status") != expected_status:
        raise ValueError(
            "Le statut de l'explication diffère du résultat source."
        )

    if source_recommendation_status_key is not None:
        expected_recommendation_status = source.get(
            source_recommendation_status_key
        )

        if explanation.get("recommendation_status") != expected_recommendation_status:
            raise ValueError(
                "Le statut de recommandation de l'explication "
                "diffère du résultat source."
            )

    return explanation
