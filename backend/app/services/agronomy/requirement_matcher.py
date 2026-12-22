
from typing import Any, Dict, Optional

from app.schemas.crop import NumericRange, NumericRequirement


CLASSIFICATION_ORDER = (
    ("preferred", "S1"),
    ("acceptable", "S2"),
    ("marginal", "S3"),
    ("unsuitable", "N"),
)


def _contains_value(
    value: float,
    interval: NumericRange,
) -> bool:
    """Vérifie si une valeur appartient à un intervalle."""

    if interval.minimum is not None:
        if interval.minimum_inclusive:
            if value < interval.minimum:
                return False
        elif value <= interval.minimum:
            return False

    if interval.maximum is not None:
        if interval.maximum_inclusive:
            if value > interval.maximum:
                return False
        elif value >= interval.maximum:
            return False

    return True


def classify_numeric_value(
    value: Optional[float],
    requirement: NumericRequirement,
) -> Dict[str, Any]:
    """
    Compare une mesure à une exigence agronomique.

    Retourne :
    - S1 : très favorable
    - S2 : favorable
    - S3 : marginal
    - N  : défavorable
    - UNKNOWN : donnée absente ou non classifiable
    """

    if value is None:
        return {
            "variable": requirement.variable,
            "value": None,
            "unit": requirement.unit,
            "class": "UNKNOWN",
            "status": "missing_data",
            "message": "Donnée non disponible.",
            "source_ids": requirement.source_ids,
        }

    if isinstance(value, bool):
        return {
            "variable": requirement.variable,
            "value": value,
            "unit": requirement.unit,
            "class": "UNKNOWN",
            "status": "invalid_data",
            "message": (
                "Valeur booléenne invalide pour une mesure numérique."
            ),
            "source_ids": requirement.source_ids,
        }

    try:
        numeric_value = float(value)
    except (OverflowError, TypeError, ValueError):
        return {
            "variable": requirement.variable,
            "value": value,
            "unit": requirement.unit,
            "class": "UNKNOWN",
            "status": "invalid_data",
            "message": "Valeur numérique invalide.",
            "source_ids": requirement.source_ids,
        }

    if not __import__("math").isfinite(numeric_value):
        return {
            "variable": requirement.variable,
            "value": numeric_value,
            "unit": requirement.unit,
            "class": "UNKNOWN",
            "status": "invalid_data",
            "message": "Valeur non finie.",
            "source_ids": requirement.source_ids,
        }

    for classification, suitability_class in CLASSIFICATION_ORDER:
        intervals = requirement.get_ranges(classification)

        if any(
            _contains_value(numeric_value, interval)
            for interval in intervals
        ):
            return {
                "variable": requirement.variable,
                "value": numeric_value,
                "unit": requirement.unit,
                "class": suitability_class,
                "status": "classified",
                "message": f"Valeur classée {suitability_class}.",
                "source_ids": requirement.source_ids,
            }

    return {
        "variable": requirement.variable,
        "value": numeric_value,
        "unit": requirement.unit,
        "class": "UNKNOWN",
        "status": "outside_defined_ranges",
        "message": (
            "La valeur ne correspond à aucun intervalle "
            "agronomique documenté."
        ),
        "source_ids": requirement.source_ids,
    }
