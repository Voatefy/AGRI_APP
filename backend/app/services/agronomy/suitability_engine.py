from __future__ import annotations

from typing import Any

from app.schemas.crop import (
    CropProfile,
    ProductionSystemProfile,
    NumericRequirement,
    CategoricalRequirement,
)
from app.services.agronomy.crop_catalog import (
    get_crop_profile,
    list_crop_profiles,
)
from app.services.agronomy.requirement_matcher import (
    classify_numeric_value,
)


SUITABILITY_ORDER = {
    "S1": 1,
    "S2": 2,
    "S3": 3,
    "N": 4,
}

REQUIREMENT_CATEGORIES = (
    "soil",
    "water",
    "climate",
    "terrain",
)


def _normalize_category_value(value: Any) -> str:
    """Normalise une valeur catégorielle sans en changer le sens."""
    return " ".join(str(value).strip().casefold().split())


def _get_observation(
    observations: dict[str, Any],
    category: str,
    variable: str,
) -> Any:
    """
    Récupère une observation dans une structure organisée par catégorie.

    Exemple :
    {
        "soil": {"soil_ph": 6.2},
        "climate": {"mean_temperature": 24},
        "water": {"irrigation_water_availability": "available"},
        "terrain": {"slope_angle": 2.5}
    }
    """
    category_data = observations.get(category, {})

    if not isinstance(category_data, dict):
        return None

    return category_data.get(variable)


def _extract_value(observation: Any) -> tuple[Any, dict[str, Any]]:
    """
    Accepte une valeur simple ou une observation accompagnée de métadonnées.

    Exemples :
        6.2
        {"value": 6.2, "unit": "pH", "depth": "0-20"}
    """
    if isinstance(observation, dict):
        return observation.get("value"), observation

    return observation, {}


def _parse_observation_depth(depth: Any) -> tuple[float, float] | None:
    """Convertit une profondeur d'observation comme '0-20' en intervalle."""
    if isinstance(depth, dict):
        depth = depth.get("value")

    if not isinstance(depth, str):
        return None

    normalized = (
        depth.strip()
        .lower()
        .replace("–", "-")
        .replace("—", "-")
        .replace("cm", "")
        .replace(" ", "")
    )

    parts = normalized.split("-")
    if len(parts) != 2:
        return None

    try:
        start, end = float(parts[0]), float(parts[1])
    except (TypeError, ValueError):
        return None

    if start < 0 or end <= start:
        return None

    return start, end


def _check_depth_compatibility(
    requirement: NumericRequirement | CategoricalRequirement,
    metadata: dict[str, Any],
) -> str | None:
    """
    Vérifie que la couche observée correspond à la profondeur exigée.

    Une couche composite 0-50 cm n'est pas considérée comme équivalente
    à une exigence 0-20 cm.
    """
    required_depth = requirement.depth_cm

    if required_depth is None:
        return None

    required_min = required_depth.minimum
    required_max = required_depth.maximum

    if required_min is None or required_max is None:
        return (
            "La profondeur exigée est incomplète dans le profil agronomique."
        )

    observed_depth = _parse_observation_depth(metadata.get("depth"))

    if observed_depth is None:
        return (
            "La profondeur de l'observation est absente ou inexploitable."
        )

    observed_min, observed_max = observed_depth

    if (
        abs(observed_min - required_min) > 1e-6
        or abs(observed_max - required_max) > 1e-6
    ):
        return (
            f"Profondeur incompatible : profondeur exigée "
            f"{required_min:g}-{required_max:g} cm, "
            f"profondeur observée "
            f"{observed_min:g}-{observed_max:g} cm."
        )

    return None


def _unknown_result(
    variable: str,
    value: Any,
    unit: str | None,
    status: str,
    message: str,
    source_ids: list[str],
    evidence_status: str,
) -> dict[str, Any]:
    return {
        "variable": variable,
        "value": value,
        "unit": unit,
        "class": "UNKNOWN",
        "status": status,
        "message": message,
        "source_ids": source_ids,
        "evidence_status": evidence_status,
    }


def _evaluate_numeric_requirement(
    requirement: NumericRequirement,
    observation: Any,
) -> dict[str, Any]:
    """Évalue un critère numérique à partir du profil agronomique."""

    if requirement.evidence_status == "not_applicable":
        return _unknown_result(
            variable=requirement.variable,
            value=None,
            unit=requirement.unit,
            status="not_applicable",
            message="Ce critère est déclaré non applicable.",
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    if requirement.evidence_status != "documented":
        return _unknown_result(
            variable=requirement.variable,
            value=None,
            unit=requirement.unit,
            status="pending_validation",
            message=(
                "Les exigences agronomiques de ce critère "
                "doivent encore être validées."
            ),
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    has_ranges = any(
        requirement.get_ranges(classification)
        for classification in (
            "preferred",
            "acceptable",
            "marginal",
            "unsuitable",
        )
    )

    if not has_ranges:
        return _unknown_result(
            variable=requirement.variable,
            value=None,
            unit=requirement.unit,
            status="insufficient_profile",
            message=(
                "Le critère est documenté, mais aucun seuil "
                "de classement n'est défini."
            ),
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    if observation is None:
        return _unknown_result(
            variable=requirement.variable,
            value=None,
            unit=requirement.unit,
            status="missing_data",
            message="La donnée nécessaire à cette évaluation est absente.",
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    value, metadata = _extract_value(observation)

    if value is None:
        return _unknown_result(
            variable=requirement.variable,
            value=None,
            unit=requirement.unit,
            status="missing_data",
            message="L'observation ne contient aucune valeur.",
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    depth_error = _check_depth_compatibility(requirement, metadata)

    if depth_error:
        return _unknown_result(
            variable=requirement.variable,
            value=value,
            unit=metadata.get("unit"),
            status="depth_mismatch",
            message=depth_error,
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    observed_unit = metadata.get("unit")

    if observed_unit and observed_unit != requirement.unit:
        return _unknown_result(
            variable=requirement.variable,
            value=value,
            unit=observed_unit,
            status="unit_mismatch",
            message=(
                f"Unité incompatible : unité attendue "
                f"'{requirement.unit}', unité reçue '{observed_unit}'."
            ),
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    result = classify_numeric_value(value, requirement)

    result["evidence_status"] = requirement.evidence_status
    result["measurement_method"] = requirement.measurement_method
    result["measurement_basis"] = requirement.measurement_basis
    result["depth_cm"] = (
        requirement.depth_cm.model_dump()
        if requirement.depth_cm
        else None
    )
    result["observation_metadata"] = metadata

    return result


def _evaluate_categorical_requirement(
    requirement: CategoricalRequirement,
    observation: Any,
) -> dict[str, Any]:
    """Évalue un critère catégoriel sans inventer de correspondance."""

    if requirement.evidence_status == "not_applicable":
        return _unknown_result(
            variable=requirement.variable,
            value=None,
            unit=None,
            status="not_applicable",
            message="Ce critère est déclaré non applicable.",
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    if requirement.evidence_status != "documented":
        return _unknown_result(
            variable=requirement.variable,
            value=None,
            unit=None,
            status="pending_validation",
            message=(
                "Les classes agronomiques de ce critère "
                "doivent encore être validées."
            ),
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    classifications = (
        ("preferred_values", "S1"),
        ("acceptable_values", "S2"),
        ("marginal_values", "S3"),
        ("unsuitable_values", "N"),
    )

    has_values = any(
        getattr(requirement, field)
        for field, _ in classifications
    )

    if not has_values:
        return _unknown_result(
            variable=requirement.variable,
            value=None,
            unit=None,
            status="insufficient_profile",
            message=(
                "Le critère est documenté, mais aucune valeur "
                "de classement n'est définie."
            ),
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    if observation is None:
        return _unknown_result(
            variable=requirement.variable,
            value=None,
            unit=None,
            status="missing_data",
            message="La donnée catégorielle est absente.",
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    value, metadata = _extract_value(observation)

    if value is None:
        return _unknown_result(
            variable=requirement.variable,
            value=None,
            unit=None,
            status="missing_data",
            message="L'observation ne contient aucune valeur.",
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    depth_error = _check_depth_compatibility(requirement, metadata)

    if depth_error:
        return _unknown_result(
            variable=requirement.variable,
            value=value,
            unit=None,
            status="depth_mismatch",
            message=depth_error,
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
        )

    normalized_value = _normalize_category_value(value)

    for field, suitability_class in classifications:
        accepted_values = getattr(requirement, field)

        normalized_values = {
            _normalize_category_value(item)
            for item in accepted_values
        }

        if normalized_value in normalized_values:
            return {
                "variable": requirement.variable,
                "value": value,
                "unit": None,
                "class": suitability_class,
                "status": "classified",
                "message": f"Valeur classée {suitability_class}.",
                "source_ids": requirement.source_ids,
                "evidence_status": requirement.evidence_status,
                "observation_metadata": metadata,
            }

    return _unknown_result(
        variable=requirement.variable,
        value=value,
        unit=None,
        status="unrecognized_value",
        message=(
            "Cette valeur ne correspond à aucune catégorie "
            "définie dans le profil agronomique."
        ),
        source_ids=requirement.source_ids,
        evidence_status=requirement.evidence_status,
    )


def _evaluate_requirement_category(
    category_name: str,
    requirements: Any,
    observations: dict[str, Any],
) -> dict[str, Any]:
    """Évalue tous les critères d'une catégorie agronomique."""

    factors: list[dict[str, Any]] = []

    for requirement in requirements.numeric:
        observation = _get_observation(
            observations,
            category_name,
            requirement.variable,
        )

        result = _evaluate_numeric_requirement(
            requirement,
            observation,
        )

        result["requirement_type"] = "numeric"
        result["category"] = category_name
        factors.append(result)

    for requirement in requirements.categorical:
        observation = _get_observation(
            observations,
            category_name,
            requirement.variable,
        )

        result = _evaluate_categorical_requirement(
            requirement,
            observation,
        )

        result["requirement_type"] = "categorical"
        result["category"] = category_name
        factors.append(result)

    classified = [
        factor
        for factor in factors
        if factor["status"] == "classified"
    ]

    classes = [
        factor["class"]
        for factor in classified
    ]

    category_class = (
        max(classes, key=lambda item: SUITABILITY_ORDER[item])
        if classes
        else "UNKNOWN"
    )

    return {
        "category": category_name,
        "class": category_class,
        "total_criteria": len(factors),
        "classified_criteria": len(classified),
        "unknown_criteria": sum(
            factor["class"] == "UNKNOWN"
            and factor["status"] != "not_applicable"
            for factor in factors
        ),
        "factors": factors,
    }


def _aggregate_system_result(
    crop: CropProfile,
    system: ProductionSystemProfile,
    category_results: list[dict[str, Any]],
) -> dict[str, Any]:
    """Calcule la classe globale par le principe du facteur limitant."""

    all_factors = [
        factor
        for category in category_results
        for factor in category["factors"]
    ]

    classified = [
        factor
        for factor in all_factors
        if factor["status"] == "classified"
    ]

    unknown = [
        factor
        for factor in all_factors
        if factor["class"] == "UNKNOWN"
        and factor["status"] != "not_applicable"
    ]

    applicable = [
        factor
        for factor in all_factors
        if factor["status"] != "not_applicable"
    ]

    classes = [
        factor["class"]
        for factor in classified
    ]

    if not classes:
        global_class = "UNKNOWN"
    else:
        global_class = max(
            classes,
            key=lambda item: SUITABILITY_ORDER[item],
        )

    if not classified:
        evaluation_status = "not_evaluable"
    elif unknown:
        evaluation_status = "partial"
    else:
        evaluation_status = "complete"

    return {
        "crop_id": crop.id,
        "crop_name": crop.name,
        "crop_scientific_name": crop.scientific_name,
        "crop_profile_status": crop.status,
        "profile_version": crop.profile_version,
        "production_system_id": system.id,
        "production_system_name": system.name,
        "suitability_class": global_class,
        "evaluation_status": evaluation_status,
        "is_provisional": crop.status != "validated",
        "coverage": {
            "total_criteria": len(applicable),
            "classified_criteria": len(classified),
            "unknown_criteria": len(unknown),
            "coverage_ratio": (
                round(len(classified) / len(applicable), 4)
                if applicable
                else 0.0
            ),
        },
        "limiting_factors": (
            [
                factor
                for factor in classified
                if factor["class"] == global_class
            ]
            if global_class != "S1"
            else []
        ),
        "categories": category_results,
        "warnings": [
            (
                "Profil agronomique non encore validé : "
                "résultat provisoire."
            )
        ] if crop.status != "validated" else [],
    }


def evaluate_production_system(
    crop_id: str,
    system_id: str,
    observations: dict[str, Any],
) -> dict[str, Any]:
    """
    Évalue un système de production précis.

    Les observations sont organisées par catégorie :
    soil, water, climate et terrain.
    """

    crop = get_crop_profile(crop_id)

    system = next(
        (
            item
            for item in crop.production_systems
            if item.id == system_id
        ),
        None,
    )

    if system is None:
        raise ValueError(
            f"Le système '{system_id}' n'existe pas "
            f"pour la culture '{crop_id}'."
        )

    category_results = []

    for category_name in REQUIREMENT_CATEGORIES:
        requirements = getattr(
            system.requirements,
            category_name,
        )

        category_results.append(
            _evaluate_requirement_category(
                category_name,
                requirements,
                observations,
            )
        )

    return _aggregate_system_result(
        crop,
        system,
        category_results,
    )


def evaluate_crop(
    crop_id: str,
    observations: dict[str, Any],
) -> dict[str, Any]:
    """
    Évalue séparément tous les systèmes de production d'une culture.
    """

    crop = get_crop_profile(crop_id)

    systems = [
        evaluate_production_system(
            crop_id=crop.id,
            system_id=system.id,
            observations=observations,
        )
        for system in crop.production_systems
    ]

    return {
        "crop_id": crop.id,
        "crop_name": crop.name,
        "systems": systems,
    }


def evaluate_all_crops(
    observations: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Évalue toutes les cultures du catalogue.

    Chaque système de production reste une évaluation indépendante.
    """

    results = []

    for crop in list_crop_profiles():
        results.append(
            evaluate_crop(
                crop_id=crop.id,
                observations=observations,
            )
        )

    return results


def rank_production_systems(
    evaluations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Classe les systèmes évalués sans transformer UNKNOWN en résultat favorable.

    Les systèmes non évaluables sont placés à la fin.
    Les égalités sont conservées.
    """

    return sorted(
        evaluations,
        key=lambda item: (
            item["suitability_class"] == "UNKNOWN",
            SUITABILITY_ORDER.get(
                item["suitability_class"],
                99,
            ),
            -item["coverage"]["coverage_ratio"],
        ),
    )