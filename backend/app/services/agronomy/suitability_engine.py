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


def _normalize_unit(unit: str | None) -> str | None:
    """Normalise les alias d'unités sans modifier l'observation d'origine."""
    if unit is None:
        return None

    normalized = " ".join(unit.strip().casefold().split())

    aliases = {
        "°": "degrees",
        "degree": "degrees",
        "degrees": "degrees",

        # Alias équivalents pour les températures Celsius.
        "c": "celsius",
        "°c": "celsius",
        "degc": "celsius",
        "deg c": "celsius",
        "celsius": "celsius",
        "degree celsius": "celsius",
        "degrees celsius": "celsius",
    }

    return aliases.get(normalized, normalized)


def _get_observation(
    observations: dict[str, Any],
    category: str,
    variable: str,
    required_basis: str | None = None,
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

    observation = category_data.get(variable)
    if isinstance(observation, dict) and "observations_by_period" in observation:
        periods = observation["observations_by_period"]
        if not isinstance(periods, dict) or required_basis is None:
            return None
        return periods.get(required_basis)
    return observation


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


def _check_temporal_compatibility(
    requirement: NumericRequirement | CategoricalRequirement,
    metadata: dict[str, Any],
) -> tuple[str, str] | None:
    """
    Vérifie que l'observation et l'exigence portent sur la même période.

    Une normale climatologique annuelle n'est pas assimilée à une
    température de campagne ni à un cumul annuel observé.
    """
    required_basis = requirement.temporal_basis

    # Les critères sans période explicitement définie restent compatibles
    # avec le comportement historique du moteur.
    if required_basis is None:
        return None

    observed_basis = metadata.get("temporal_basis")

    if not observed_basis:
        return (
            "temporal_basis_missing",
            (
                "La période de référence de l'observation est absente. "
                f"Le profil exige : {required_basis}."
            ),
        )

    if observed_basis != required_basis:
        return (
            "temporal_mismatch",
            (
                "Périodes de référence incompatibles : "
                f"le profil exige '{required_basis}', "
                f"mais l'observation indique '{observed_basis}'."
            ),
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
    observation_metadata: dict[str, Any] | None = None,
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
        "observation_available": value is not None,
        "data_status": "available" if value is not None else "missing",
        "observation_metadata": observation_metadata or {},
    }


def _unknown_numeric_result(
    requirement: NumericRequirement,
    *,
    value: Any,
    unit: str | None,
    status: str,
    message: str,
    observation_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Conserve les métadonnées du profil pour tout résultat numérique inconnu."""

    result = _unknown_result(
        variable=requirement.variable,
        value=value,
        unit=unit,
        status=status,
        message=message,
        source_ids=requirement.source_ids,
        evidence_status=requirement.evidence_status,
        observation_metadata=observation_metadata,
    )

    result["measurement_method"] = requirement.measurement_method
    result["measurement_basis"] = requirement.measurement_basis
    result["depth_cm"] = (
        requirement.depth_cm.model_dump()
        if requirement.depth_cm
        else None
    )

    return result


def _evaluate_numeric_requirement(
    requirement: NumericRequirement,
    observation: Any,
) -> dict[str, Any]:
    """Évalue un critère numérique à partir du profil agronomique."""

    if requirement.evidence_status == "not_applicable":
        return _unknown_numeric_result(
            requirement=requirement,
            value=None,
            unit=requirement.unit,
            status="not_applicable",
            message="Ce critère est déclaré non applicable.",
        )

    value, metadata = (
        _extract_value(observation)
        if observation is not None
        else (None, {})
    )

    if requirement.evidence_status != "documented":
        return _unknown_numeric_result(
            requirement=requirement,
            value=value,
            unit=metadata.get("unit", requirement.unit),
            status="pending_validation",
            message=(
                "Les exigences agronomiques de ce critère "
                "doivent encore être validées. "
                + (
                    "La mesure est disponible, mais elle ne peut pas "
                    "encore être classée."
                    if value is not None
                    else "La mesure nécessaire est également absente."
                )
            ),
            observation_metadata=metadata,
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
        return _unknown_numeric_result(
            requirement=requirement,
            value=None,
            unit=requirement.unit,
            status="insufficient_profile",
            message=(
                "Le critère est documenté, mais aucun seuil "
                "de classement n'est défini."
            ),
        )

    if observation is None:
        return _unknown_numeric_result(
            requirement=requirement,
            value=None,
            unit=requirement.unit,
            status="missing_data",
            message="La donnée nécessaire à cette évaluation est absente.",
        )

    value, metadata = _extract_value(observation)

    if value is None:
        return _unknown_numeric_result(
            requirement=requirement,
            value=None,
            unit=requirement.unit,
            status="missing_data",
            message="L'observation ne contient aucune valeur.",
        )

    temporal_error = _check_temporal_compatibility(
        requirement,
        metadata,
    )

    if temporal_error:
        temporal_status, temporal_message = temporal_error
        return _unknown_numeric_result(
            requirement=requirement,
            value=value,
            unit=metadata.get("unit"),
            status=temporal_status,
            message=temporal_message,
            observation_metadata=metadata,
        )

    depth_error = _check_depth_compatibility(requirement, metadata)

    if depth_error:
        return _unknown_numeric_result(
            requirement=requirement,
            value=value,
            unit=metadata.get("unit"),
            status="depth_mismatch",
            message=depth_error,
        )

    observed_unit = metadata.get("unit")

    if (
        observed_unit
        and _normalize_unit(observed_unit) != _normalize_unit(requirement.unit)
    ):
        return _unknown_numeric_result(
            requirement=requirement,
            value=value,
            unit=observed_unit,
            status="unit_mismatch",
            message=(
                f"Unité incompatible : unité attendue "
                f"'{requirement.unit}', unité reçue '{observed_unit}'."
            ),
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

    value, metadata = (
        _extract_value(observation)
        if observation is not None
        else (None, {})
    )

    if requirement.evidence_status != "documented":
        return _unknown_result(
            variable=requirement.variable,
            value=value,
            unit=metadata.get("unit"),
            status="pending_validation",
            message=(
                "Les classes agronomiques de ce critère "
                "doivent encore être validées. "
                + (
                    "La mesure est disponible, mais elle ne peut pas "
                    "encore être classée."
                    if value is not None
                    else "La mesure nécessaire est également absente."
                )
            ),
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
            observation_metadata=metadata,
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

    temporal_error = _check_temporal_compatibility(
        requirement,
        metadata,
    )

    if temporal_error:
        temporal_status, temporal_message = temporal_error
        return _unknown_result(
            variable=requirement.variable,
            value=value,
            unit=metadata.get("unit"),
            status=temporal_status,
            message=temporal_message,
            source_ids=requirement.source_ids,
            evidence_status=requirement.evidence_status,
            observation_metadata=metadata,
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
    """Évalue une catégorie sans transformer les données inconnues en résultats favorables."""

    factors: list[dict[str, Any]] = []

    for requirement in requirements.numeric:
        observation = _get_observation(
            observations,
            category_name,
            requirement.variable,
            getattr(requirement, "temporal_basis", None),
        )

        result = _evaluate_numeric_requirement(
            requirement,
            observation,
        )

        result["role"] = getattr(requirement, "role", "decision")
        result["elimination_validated"] = requirement.elimination_validated
        result["requirement_type"] = "numeric"
        result["category"] = category_name
        factors.append(result)

    for requirement in requirements.categorical:
        observation = _get_observation(
            observations,
            category_name,
            requirement.variable,
            getattr(requirement, "temporal_basis", None),
        )

        result = _evaluate_categorical_requirement(
            requirement,
            observation,
        )

        result["role"] = getattr(requirement, "role", "decision")
        result["elimination_validated"] = requirement.elimination_validated
        result["requirement_type"] = "categorical"
        result["category"] = category_name
        factors.append(result)

    decision_factors = [
        factor for factor in factors
        if factor.get("role", "decision") == "decision"
    ]

    informative_factors = [
        factor for factor in factors
        if factor.get("role") == "informative"
    ]

    classified = [
        factor for factor in decision_factors
        if factor["status"] == "classified"
    ]

    applicable = [
        factor for factor in decision_factors
        if factor["status"] != "not_applicable"
    ]

    unknown = [
        factor for factor in applicable
        if factor["status"] != "classified"
    ]

    not_applicable = [
        factor for factor in decision_factors
        if factor["status"] == "not_applicable"
    ]

    classes = [
        factor["class"]
        for factor in classified
    ]

    has_unsuitable_factor = any(
        factor["class"] == "N"
        and factor.get("elimination_validated") is True
        for factor in classified
    )
    has_unvalidated_n = any(
        factor["class"] == "N"
        and factor.get("elimination_validated") is not True
        for factor in classified
    )

    if not factors:
        category_class = "UNKNOWN"
        evaluation_status = "not_configured"
        classification_basis = "no_requirements"

    elif not decision_factors:
        category_class = "UNKNOWN"
        evaluation_status = "not_configured"
        classification_basis = "no_decision_requirements"

    elif not applicable:
        category_class = "UNKNOWN"
        evaluation_status = "not_applicable"
        classification_basis = "all_requirements_not_applicable"

    elif has_unsuitable_factor:
        category_class = "N"
        evaluation_status = (
            "partial" if unknown else "complete"
        )
        classification_basis = "known_unsuitable_factor"

    elif has_unvalidated_n:
        category_class = "UNKNOWN"
        evaluation_status = "partial"
        classification_basis = "unvalidated_unsuitable_factor"

    elif unknown:
        category_class = "UNKNOWN"
        evaluation_status = "partial"
        classification_basis = "insufficient_data"

    else:
        category_class = max(
            classes,
            key=lambda item: SUITABILITY_ORDER[item],
        )
        evaluation_status = "complete"
        classification_basis = "complete_assessment"

    coverage_ratio = (
        round(len(classified) / len(applicable), 4)
        if applicable
        else 0.0
    )

    return {
        "category": category_name,
        "class": category_class,
        "evaluation_status": evaluation_status,
        "classification_basis": classification_basis,
        "total_criteria": len(factors),
        "decision_criteria": len(decision_factors),
        "informative_criteria": len(informative_factors),
        "applicable_criteria": len(applicable),
        "classified_criteria": len(classified),
        "unknown_criteria": len(unknown),
        "not_applicable_criteria": len(not_applicable),
        "coverage_ratio": coverage_ratio,
        "factors": factors,
    }


def _aggregate_system_result(
    crop: CropProfile,
    system: ProductionSystemProfile,
    category_results: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Calcule la classe globale selon le principe du facteur limitant.

    Une classe favorable ne peut être attribuée globalement si des
    critères applicables restent inconnus.

    En revanche, un facteur classé N suffit à identifier une
    contrainte rédhibitoire, même si d'autres critères sont inconnus.
    """

    all_factors = [
        factor
        for category in category_results
        for factor in category["factors"]
    ]

    decision_factors = [
        factor for factor in all_factors
        if factor.get("role", "decision") == "decision"
    ]

    informative_factors = [
        factor for factor in all_factors
        if factor.get("role") == "informative"
    ]

    classified = [
        factor
        for factor in decision_factors
        if factor["status"] == "classified"
    ]

    unknown = [
        factor
        for factor in decision_factors
        if factor["class"] == "UNKNOWN"
        and factor["status"] != "not_applicable"
    ]

    applicable = [
        factor
        for factor in decision_factors
        if factor["status"] != "not_applicable"
    ]

    observed_classes = [
        factor["class"]
        for factor in classified
    ]

    if observed_classes:
        observed_class = max(
            observed_classes,
            key=lambda item: SUITABILITY_ORDER[item],
        )
    else:
        observed_class = "UNKNOWN"

    has_unsuitable_factor = any(
        factor["class"] == "N"
        and factor.get("elimination_validated") is True
        for factor in classified
    )

    unvalidated_n_factors = [
        factor for factor in classified
        if factor["class"] == "N"
        and factor.get("elimination_validated") is not True
    ]

    if has_unsuitable_factor:
        global_class = "N"
        classification_basis = "known_unsuitable_factor"

    elif unvalidated_n_factors:
        global_class = "UNKNOWN"
        classification_basis = "unvalidated_unsuitable_factor"

    elif not classified:
        global_class = "UNKNOWN"
        classification_basis = "no_classified_criteria"

    elif unknown:
        global_class = "UNKNOWN"
        classification_basis = "insufficient_data"

    else:
        global_class = observed_class
        classification_basis = "complete_assessment"

    if not classified:
        evaluation_status = "not_evaluable"
    elif unknown or unvalidated_n_factors:
        evaluation_status = "partial"
    else:
        evaluation_status = "complete"

    coverage_ratio = (
        round(len(classified) / len(applicable), 4)
        if applicable
        else 0.0
    )

    if global_class == "N":
        limiting_factors = [
            factor
            for factor in classified
            if factor["class"] == "N"
            and factor.get("elimination_validated") is True
        ]
    elif evaluation_status == "complete" and global_class != "S1":
        limiting_factors = [
            factor
            for factor in classified
            if factor["class"] == global_class
        ]
    else:
        limiting_factors = []

    warnings = []

    if crop.status != "validated":
        warnings.append(
            "Profil agronomique non encore validé : "
            "résultat provisoire."
        )

    if unvalidated_n_factors:
        warnings.append(
            "Au moins un facteur est défavorable selon les seuils "
            "documentés, mais son caractère éliminatoire reste "
            "à valider. Une vérification agronomique est nécessaire."
        )

    if classification_basis == "insufficient_data":
        warnings.append(
            "Classe globale indéterminée : des critères applicables "
            "ne disposent pas de données suffisantes. "
            "La classe observée ne concerne que les critères évalués."
        )

    elif classification_basis == "no_classified_criteria":
        warnings.append(
            "Aucun critère n'a pu être classé : "
            "l'aptitude globale ne peut pas être déterminée."
        )

    elif classification_basis == "known_unsuitable_factor":
        warnings.append(
            "Au moins un facteur connu est classé N. "
            "La présence de données manquantes ne supprime pas "
            "cette contrainte rédhibitoire."
        )

    return {
        "crop_id": crop.id,
        "crop_name": crop.name,
        "crop_scientific_name": crop.scientific_name,
        "crop_profile_status": crop.status,
        "profile_version": crop.profile_version,
        "production_system_id": system.id,
        "production_system_name": system.name,
        "recommendation_eligible": system.recommendation_eligible,
        "suitability_class": global_class,
        "observed_class": observed_class,
        "classification_basis": classification_basis,
        "evaluation_status": evaluation_status,
        "is_provisional": (
            crop.status != "validated"
            or evaluation_status != "complete"
        ),
        "coverage": {
            "total_criteria": len(applicable),
            "informative_criteria": len(informative_factors),
            "classified_criteria": len(classified),
            "unknown_criteria": len(unknown),
            "coverage_ratio": coverage_ratio,
        },
        "limiting_factors": limiting_factors,
        "unvalidated_n_factors": unvalidated_n_factors,
        "categories": category_results,
        "warnings": warnings,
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
    Classe les systèmes de production.

    Accepte deux formats :
    - une liste de cultures contenant chacune une clé systems ;
    - une liste de systèmes déjà aplatie.

    Les systèmes UNKNOWN sont placés après les systèmes classifiés.
    À classe égale, la couverture la plus élevée est prioritaire.
    """

    systems = []

    for item in evaluations:
        if "systems" in item:
            systems.extend(item.get("systems", []))
        elif "suitability_class" in item:
            systems.append(item)

    return sorted(
        systems,
        key=lambda item: (
            item.get("suitability_class", "UNKNOWN") == "UNKNOWN",
            SUITABILITY_ORDER.get(
                item.get("suitability_class", "UNKNOWN"),
                99,
            ),
            -item.get("coverage", {}).get("coverage_ratio", 0.0),
        ),
    )

