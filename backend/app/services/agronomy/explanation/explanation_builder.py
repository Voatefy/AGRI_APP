"""Générateur déterministe des explications agronomiques VOLIKO."""

from __future__ import annotations

from typing import Any

from app.services.agronomy.explanation.explanation_validator import (
    validate_explanation,
)


CLASS_LABELS = {
    "S1": "très favorable",
    "S2": "favorable",
    "S3": "marginale",
    "N": "défavorable",
    "UNKNOWN": "indéterminée",
}

VARIABLE_LABELS = {
    "soil": "Sol",
    "water": "Eau",
    "climate": "Climat",
    "terrain": "Terrain",
    "soil_ph": "pH du sol",
    "ph": "pH du sol",
    "effective_soil_depth": "profondeur effective du sol",
    "soil_drainage_class": "classe de drainage du sol",
    "organic_carbon": "carbone organique",
    "extractable_phosphorus": "phosphore extractible",
    "mean_temperature": "température moyenne",
    "annual_rainfall": "précipitations annuelles",
    "growing_season_rainfall": "précipitations de la saison culturale",
    "altitude": "altitude",
    "bulk_density": "densité apparente du sol",
    "dry_spell_exposure": "exposition aux séquences sèches",
    "effective_cation_exchange_capacity": "capacité d'échange cationique effective",
    "electrical_conductivity_saturation_extract": "conductivité électrique de l'extrait de pâte saturée",
    "extractable_aluminium": "aluminium extractible",
    "extractable_calcium": "calcium extractible",
    "extractable_iron": "fer extractible",
    "extractable_magnesium": "magnésium extractible",
    "extractable_potassium": "potassium extractible",
    "extractable_sulphur": "soufre extractible",
    "extractable_zinc": "zinc extractible",
    "flooded_soil_ph": "pH du sol submergé",
    "flooding_risk": "risque d'inondation",
    "irrigation_water_availability": "disponibilité de l'eau d'irrigation",
    "irrigation_water_control": "maîtrise de l'eau d'irrigation",
    "irrigation_water_source": "source d'eau d'irrigation",
    "seasonal_water_availability": "disponibilité saisonnière de l'eau",
    "slope_angle": "inclinaison de la pente",
    "stone_content": "teneur en éléments grossiers",
    "texture_class": "classe texturale",
    "total_nitrogen": "azote total",
}

STATUS_MESSAGES = {
    "missing_data": (
        "La donnée nécessaire n'est pas disponible. "
        "Ce critère ne peut donc pas être évalué."
    ),
    "pending_validation": (
        "Les exigences agronomiques de ce critère doivent encore être "
        "validées. La valeur disponible ne peut pas être utilisée "
        "pour établir une classification fiable."
    ),
    "not_applicable": (
        "Ce critère est déclaré non applicable dans le profil agronomique."
    ),
    "invalid_data": (
        "La donnée reçue est invalide et ne peut pas être interprétée."
    ),
    "outside_defined_ranges": (
        "La valeur ne correspond à aucun intervalle agronomique documenté. "
        "Aucune classe de convenance ne peut lui être attribuée."
    ),
    "unrecognized_value": (
        "La valeur observée ne correspond à aucune catégorie définie "
        "dans le profil agronomique."
    ),
    "unit_mismatch": (
        "L'unité de la donnée ne correspond pas à l'unité attendue. "
        "La classification est suspendue."
    ),
    "temporal_basis_mismatch": (
        "La période représentée par la donnée ne correspond pas "
        "à la période exigée par le critère."
    ),
    "depth_mismatch": (
        "La profondeur représentée par la donnée ne correspond pas "
        "à la profondeur exigée par le critère."
    ),
}


def _variable_label(variable: Any) -> str:
    if not isinstance(variable, str) or not variable.strip():
        return "Critère agronomique"

    if variable in VARIABLE_LABELS:
        return VARIABLE_LABELS[variable]

    return variable.replace("_", " ")


def _format_value(value: Any) -> str:
    if value is None:
        return "non disponible"

    if isinstance(value, bool):
        return "oui" if value else "non"

    if isinstance(value, float):
        formatted = f"{value:.4f}".rstrip("0").rstrip(".")
        return formatted.replace(".", ",")

    if isinstance(value, int):
        return str(value)

    return str(value)


def _format_observation(factor: dict[str, Any]) -> str:
    value = _format_value(factor.get("value"))
    unit = factor.get("unit")

    if unit:
        return f"{value} {unit}"

    return value


def _class_label(classification: Any) -> str:
    return CLASS_LABELS.get(
        classification,
        "indéterminée",
    )


def build_factor_explanation(
    factor: dict[str, Any],
) -> dict[str, Any]:
    """Construit une explication pour un facteur numérique ou catégoriel."""

    if not isinstance(factor, dict):
        raise ValueError("Le facteur doit être un dictionnaire.")

    variable = _variable_label(factor.get("variable"))
    classification = factor.get("class", factor.get("classification"))
    status = factor.get("status")

    if status == "classified":
        observed = _format_observation(factor)
        label = _class_label(classification)

        message = (
            f"Pour le critère « {variable} », la valeur observée est "
            f"{observed}. Elle correspond à une condition {label} "
            "selon les règles d'évaluation actuellement configurées "
            "dans le profil agronomique."
        )
    else:
        message = STATUS_MESSAGES.get(
            status,
            (
                f"Le critère « {variable} » n'a pas pu être classé. "
                "Les informations disponibles ne permettent pas "
                "une interprétation fiable."
            ),
        )

        if status == "pending_validation" and factor.get("value") is not None:
            message += (
                f" Valeur disponible : {_format_observation(factor)}."
            )

    explanation = {
        "type": "factor",
        "title": variable,
        "message": message,
        "classification": classification,
        "status": status,
    }

    return validate_explanation(
        explanation,
        factor,
        source_class_key="class"
        if "class" in factor
        else "classification",
        source_status_key="status",
    )


def build_category_explanation(
    category: dict[str, Any],
) -> dict[str, Any]:
    """Construit une synthèse explicative d'une catégorie agronomique."""

    if not isinstance(category, dict):
        raise ValueError("La catégorie doit être un dictionnaire.")

    name = _variable_label(category.get("category"))
    classification = category.get("class", category.get("classification"))
    status = category.get("evaluation_status")
    basis = category.get("classification_basis")

    total = category.get(
        "applicable_criteria",
        category.get("total_criteria", 0),
    )
    classified = category.get("classified_criteria", 0)
    unknown = category.get("unknown_criteria", 0)

    if basis == "no_decision_requirements":
        message = (
            f"La catégorie « {name} » contient uniquement des critères "
            "informatifs. Ils sont présentés à titre indicatif et "
            "ne participent pas à la classification de l'aptitude."
        )
    elif basis == "no_requirements":
        message = (
            f"Aucun critère n'est actuellement configuré pour "
            f"la catégorie « {name} ». Elle ne peut pas être évaluée."
        )
    elif basis == "all_requirements_not_applicable":
        message = (
            f"Les critères de la catégorie « {name} » sont déclarés "
            "non applicables."
        )
    elif basis == "unvalidated_unsuitable_factor":
        message = (
            f"La catégorie « {name} » présente un facteur défavorable "
            "selon les seuils du profil, mais son caractère éliminatoire "
            "reste à valider. La classe globale de la catégorie est indéterminée."
        )
    elif basis == "known_unsuitable_factor":
        message = (
            f"La catégorie « {name} » présente au moins un facteur "
            "connu classé N (défavorable)."
        )
        if unknown:
            message += (
                f" L'évaluation partielle reste incomplète : {classified} critère(s) "
                f"classé(s) sur {total}, et {unknown} non classé(s)."
            )
    elif basis == "insufficient_data":
        message = (
            f"L'évaluation de la catégorie « {name} » est partielle. "
            f"{classified} critère(s) classé(s) sur {total} ; "
            f"{unknown} critère(s) restent inconnus. "
            "La classe globale de cette catégorie ne peut pas "
            "être déterminée."
        )
    elif basis == "complete_assessment":
        message = (
            f"L'évaluation de la catégorie « {name} » est complète. "
            f"Sa classe est {classification} "
            f"({ _class_label(classification) })."
        )
    else:
        message = (
            f"La catégorie « {name} » n'a pas pu être évaluée "
            "dans son état actuel."
        )

    explanation = {
        "type": "category",
        "title": name,
        "message": message,
        "classification": classification,
        "status": status,
    }

    return validate_explanation(
        explanation,
        category,
        source_class_key="class"
        if "class" in category
        else "classification",
        source_status_key="evaluation_status",
    )


def build_system_explanation(
    system: dict[str, Any],
) -> dict[str, Any]:
    """Explique l'aptitude globale d'un système de production."""

    if not isinstance(system, dict):
        raise ValueError("Le système de production doit être un dictionnaire.")

    classification = system.get("suitability_class")
    status = system.get("evaluation_status")
    basis = system.get("classification_basis")
    coverage = system.get("coverage") or {}

    classified = coverage.get("classified_criteria", 0)
    unknown = coverage.get("unknown_criteria", 0)
    total = coverage.get("total_criteria", 0)

    system_name = system.get(
        "production_system_name",
        "Système de production",
    )

    if basis == "unvalidated_unsuitable_factor":
        message = (
            f"L'aptitude du système « {system_name} » reste indéterminée : "
            "au moins un facteur est défavorable selon les seuils du profil, "
            "mais son caractère éliminatoire doit être validé."
        )
    elif basis == "known_unsuitable_factor":
        message = (
            f"Le système « {system_name} » présente au moins un facteur "
            "connu classé N. Cette contrainte suffit à déterminer "
            "une aptitude globale défavorable."
        )
        if unknown:
            message += (
                f" L'analyse reste partielle : {classified} critère(s) "
                f"classé(s) sur {total}."
            )
    elif basis == "no_classified_criteria":
        message = (
            f"Aucun critère du système « {system_name} » n'a pu être "
            "classé. Son aptitude globale ne peut pas être déterminée."
        )
    elif basis == "insufficient_data":
        message = (
            f"L'aptitude du système « {system_name} » reste indéterminée "
            f"car des données manquent. {classified} critère(s) classé(s) "
            f"sur {total} ; {unknown} restent inconnus. "
            "La classe observée ne constitue pas une classe globale."
        )
    elif basis == "complete_assessment":
        message = (
            f"L'évaluation du système « {system_name} » est complète. "
            f"Son aptitude globale est classée {classification} "
            f"({_class_label(classification)})."
        )
    else:
        message = (
            f"L'aptitude du système « {system_name} » ne peut pas "
            "être déterminée à partir de la configuration actuelle."
        )

    if system.get("is_provisional"):
        message += (
            " Ce résultat est provisoire et doit être interprété "
            "avec les précautions indiquées dans les avertissements."
        )

    explanation = {
        "type": "production_system",
        "title": system_name,
        "message": message,
        "classification": classification,
        "status": status,
    }

    return validate_explanation(
        explanation,
        system,
        source_class_key="suitability_class",
        source_status_key="evaluation_status",
    )


def build_recommendation_explanation(
    recommendation: dict[str, Any],
) -> dict[str, Any]:
    """Explique le statut attribué à une proposition de production."""

    if not isinstance(recommendation, dict):
        raise ValueError("La recommandation doit être un dictionnaire.")

    recommendation_status = recommendation.get("recommendation_status")
    classification = recommendation.get("suitability_class")
    status = recommendation.get("evaluation_status")
    name = recommendation.get(
        "production_system_name",
        "Ce système de production",
    )
    rank = recommendation.get("rank")

    if recommendation_status == "recommended":
        message = (
            f"« {name} » figure parmi les systèmes recommandés "
            "à l'issue de l'évaluation."
        )
        if rank is not None:
            message += f" Rang affiché : {rank}."
    elif recommendation_status == "provisional":
        message = (
            f"« {name} » constitue une proposition provisoire. "
            "Son profil agronomique ou son niveau de validation "
            "ne permet pas encore de présenter cette proposition "
            "comme une recommandation définitive."
        )
        if rank is not None:
            message += f" Rang affiché parmi les propositions provisoires : {rank}."
    elif recommendation_status == "unsuitable":
        message = (
            f"« {name} » est identifié comme défavorable "
            "en raison d'au moins un facteur classé N dans un profil "
            "agronomique validé."
        )
    elif recommendation_status == "provisional_unsuitable":
        message = (
            f"« {name} » présente un facteur classé N, mais son profil "
            "agronomique n'est pas encore validé. Ce résultat défavorable "
            "reste donc provisoire et ne constitue pas une exclusion définitive."
        )
    elif recommendation_status == "insufficient_data":
        message = (
            f"« {name} » ne peut pas être proposé avec les données "
            "actuellement disponibles. L'évaluation est insuffisante "
            "ou incomplète."
        )
    elif recommendation_status == "not_recommendable":
        message = (
            f"« {name} » est exclu des recommandations selon "
            "les règles d'éligibilité du profil."
        )
    else:
        message = (
            f"Le statut de recommandation de « {name} » "
            "n'est pas reconnu."
        )

    explanation = {
        "type": "recommendation",
        "title": name,
        "message": message,
        "recommendation_status": recommendation_status,
        "classification": classification,
        "status": status,
    }

    return validate_explanation(
        explanation,
        recommendation,
        source_class_key="suitability_class",
        source_status_key="evaluation_status",
        source_recommendation_status_key="recommendation_status",
    )


def build_summary_explanation(
    summary: dict[str, Any],
) -> dict[str, Any]:
    """Construit une synthèse textuelle des résultats de l'analyse."""

    if not isinstance(summary, dict):
        raise ValueError("Le résumé doit être un dictionnaire.")

    total = summary.get("total_systems_evaluated", 0)
    recommended = summary.get("total_ranked_recommendations", 0)
    provisional = summary.get("total_provisional_proposals", 0)
    unsuitable = summary.get("unsuitable_systems", 0)
    provisional_unsuitable = summary.get(
        "provisional_unsuitable_systems", 0
    )
    insufficient = summary.get("insufficient_data_systems", 0)
    excluded = summary.get("excluded_from_recommendations", 0)

    message = (
        f"L'analyse a évalué {total} système(s) de production : "
        f"{recommended} recommandation(s), "
        f"{provisional} proposition(s) provisoire(s), "
        f"{unsuitable} système(s) définitivement défavorable(s), "
        f"{provisional_unsuitable} résultat(s) défavorable(s) provisoire(s), "
        f"{insufficient} système(s) avec des données insuffisantes "
        f"et {excluded} système(s) exclu(s) des recommandations."
    )

    return {
        "type": "analysis_summary",
        "title": "Synthèse de l'analyse",
        "message": message,
        "total_systems_evaluated": total,
        "recommendation_count": recommended,
        "provisional_count": provisional,
    }
