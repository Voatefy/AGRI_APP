import pytest

from app.services.agronomy.explanation import (
    build_factor_explanation,
    build_category_explanation,
    build_system_explanation,
    build_recommendation_explanation,
    build_summary_explanation,
)
from app.services.agronomy.explanation.explanation_validator import (
    validate_explanation,
)


@pytest.mark.parametrize(
    ("classification", "expected"),
    [
        ("S1", "très favorable"),
        ("S2", "favorable"),
        ("S3", "marginale"),
        ("N", "défavorable"),
    ],
)
def test_factor_explanation_preserves_classification(
    classification,
    expected,
):
    factor = {
        "variable": "soil_ph",
        "value": 5.2,
        "unit": "pH",
        "class": classification,
        "status": "classified",
    }

    result = build_factor_explanation(factor)

    assert result["classification"] == classification
    assert result["status"] == "classified"
    assert expected in result["message"]
    assert "5,2 pH" in result["message"]


def test_missing_factor_explanation_does_not_claim_favorable_result():
    factor = {
        "variable": "soil_ph",
        "value": None,
        "unit": "pH",
        "class": "UNKNOWN",
        "status": "missing_data",
    }

    result = build_factor_explanation(factor)

    assert result["classification"] == "UNKNOWN"
    assert "n'est pas disponible" in result["message"]
    assert "favorable" not in result["message"]


def test_pending_validation_explains_available_value_without_classifying():
    factor = {
        "variable": "organic_carbon",
        "value": 15,
        "unit": "g/kg",
        "class": "UNKNOWN",
        "status": "pending_validation",
    }

    result = build_factor_explanation(factor)

    assert result["classification"] == "UNKNOWN"
    assert "doivent encore être validées" in result["message"]
    assert "15 g/kg" in result["message"]


def test_category_partial_explanation_mentions_unknown_criteria():
    category = {
        "category": "soil",
        "class": "UNKNOWN",
        "evaluation_status": "partial",
        "classification_basis": "insufficient_data",
        "total_criteria": 5,
        "classified_criteria": 2,
        "unknown_criteria": 3,
    }

    result = build_category_explanation(category)

    assert result["classification"] == "UNKNOWN"
    assert result["status"] == "partial"
    assert "2 critère(s) classé(s) sur 5" in result["message"]
    assert "3 critère(s) restent inconnus" in result["message"]


def test_category_known_unsuitable_factor_remains_n():
    category = {
        "category": "soil",
        "class": "N",
        "evaluation_status": "partial",
        "classification_basis": "known_unsuitable_factor",
        "total_criteria": 5,
        "classified_criteria": 2,
        "unknown_criteria": 3,
    }

    result = build_category_explanation(category)

    assert result["classification"] == "N"
    assert "facteur connu classé N" in result["message"]
    assert "évaluation partielle" in result["message"]


def test_system_partial_unknown_does_not_claim_global_s1():
    system = {
        "production_system_name": "Maïs pluvial",
        "suitability_class": "UNKNOWN",
        "observed_class": "S1",
        "classification_basis": "insufficient_data",
        "evaluation_status": "partial",
        "is_provisional": True,
        "coverage": {
            "total_criteria": 8,
            "classified_criteria": 3,
            "unknown_criteria": 5,
            "coverage_ratio": 0.375,
        },
    }

    result = build_system_explanation(system)

    assert result["classification"] == "UNKNOWN"
    assert result["status"] == "partial"
    assert "classe observée ne constitue pas une classe globale" in result["message"]
    assert "provisoire" in result["message"]


def test_system_known_unsuitable_factor_is_explained():
    system = {
        "production_system_name": "Maïs pluvial",
        "suitability_class": "N",
        "observed_class": "N",
        "classification_basis": "known_unsuitable_factor",
        "evaluation_status": "partial",
        "is_provisional": True,
        "coverage": {
            "total_criteria": 8,
            "classified_criteria": 3,
            "unknown_criteria": 5,
            "coverage_ratio": 0.375,
        },
    }

    result = build_system_explanation(system)

    assert result["classification"] == "N"
    assert "facteur connu classé N" in result["message"]


@pytest.mark.parametrize(
    ("recommendation_status", "expected"),
    [
        ("recommended", "figure parmi les systèmes recommandés"),
        ("provisional", "proposition provisoire"),
        ("unsuitable", "défavorable"),
        ("insufficient_data", "données actuellement disponibles"),
        ("not_recommendable", "exclu des recommandations"),
    ],
)
def test_recommendation_status_explanations(
    recommendation_status,
    expected,
):
    recommendation = {
        "production_system_name": "Riz irrigué",
        "recommendation_status": recommendation_status,
        "suitability_class": "UNKNOWN",
        "evaluation_status": "partial",
        "rank": None,
    }

    result = build_recommendation_explanation(recommendation)

    assert result["recommendation_status"] == recommendation_status
    assert expected in result["message"]


def test_summary_explanation_reports_all_status_counts():
    summary = {
        "total_systems_evaluated": 20,
        "total_ranked_recommendations": 3,
        "total_provisional_proposals": 4,
        "unsuitable_systems": 5,
        "insufficient_data_systems": 6,
        "excluded_from_recommendations": 2,
    }

    result = build_summary_explanation(summary)

    assert "20 système(s)" in result["message"]
    assert "3 recommandation(s)" in result["message"]
    assert "4 proposition(s) provisoire(s)" in result["message"]


def test_validator_rejects_changed_classification():
    source = {
        "class": "UNKNOWN",
        "status": "missing_data",
    }

    explanation = {
        "message": "Résultat favorable.",
        "classification": "S1",
        "status": "missing_data",
    }

    with pytest.raises(ValueError, match="classification"):
        validate_explanation(
            explanation,
            source,
            source_class_key="class",
            source_status_key="status",
        )


def test_validator_rejects_changed_status():
    source = {
        "class": "UNKNOWN",
        "status": "missing_data",
    }

    explanation = {
        "message": "Donnée disponible.",
        "classification": "UNKNOWN",
        "status": "classified",
    }

    with pytest.raises(ValueError, match="statut"):
        validate_explanation(
            explanation,
            source,
            source_class_key="class",
            source_status_key="status",
        )


@pytest.mark.parametrize(
    ("category", "expected"),
    [
        ("soil", "Sol"),
        ("water", "Eau"),
        ("climate", "Climat"),
        ("terrain", "Terrain"),
    ],
)
def test_category_explanation_uses_french_category_labels(
    category,
    expected,
):
    result = build_category_explanation({
        "category": category,
        "class": "UNKNOWN",
        "evaluation_status": "not_configured",
        "classification_basis": "no_requirements",
    })

    assert result["title"] == expected
    assert expected in result["message"]


def test_classified_factor_uses_neutral_profile_wording():
    result = build_factor_explanation({
        "variable": "soil_ph",
        "value": 5.2,
        "unit": "pH",
        "class": "S1",
        "status": "classified",
    })

    assert "règles d'évaluation actuellement configurées" in result["message"]
    assert "références agronomiques intégrées" not in result["message"]


def test_validator_rejects_changed_recommendation_status():
    source = {
        "suitability_class": "S1",
        "evaluation_status": "complete",
        "recommendation_status": "provisional",
    }

    explanation = {
        "message": "Système recommandé.",
        "classification": "S1",
        "status": "complete",
        "recommendation_status": "recommended",
    }

    with pytest.raises(ValueError, match="statut de recommandation"):
        validate_explanation(
            explanation,
            source,
            source_class_key="suitability_class",
            source_status_key="evaluation_status",
            source_recommendation_status_key="recommendation_status",
        )


def test_recommendation_explanation_preserves_unknown_status_without_claim():
    recommendation = {
        "production_system_name": "Système expérimental",
        "recommendation_status": "unrecognized_status",
        "suitability_class": "UNKNOWN",
        "evaluation_status": "not_evaluable",
    }

    result = build_recommendation_explanation(recommendation)

    assert result["recommendation_status"] == "unrecognized_status"
    assert result["classification"] == "UNKNOWN"
    assert "n'est pas reconnu" in result["message"]
    assert "recommandé" not in result["message"]



@pytest.mark.parametrize(
    ("status", "basis", "expected_message"),
    [
        (
            "not_configured",
            "no_requirements",
            "Aucun critère n'est actuellement configuré",
        ),
        (
            "not_applicable",
            "all_requirements_not_applicable",
            "déclarés non applicables",
        ),
    ],
)
def test_category_edge_cases_are_explained_correctly(
    status,
    basis,
    expected_message,
):
    category = {
        "category": "soil",
        "class": "UNKNOWN",
        "evaluation_status": status,
        "classification_basis": basis,
        "total_criteria": 0,
        "applicable_criteria": 0,
        "classified_criteria": 0,
        "unknown_criteria": 0,
        "not_applicable_criteria": 0,
    }

    result = build_category_explanation(category)

    assert result["classification"] == "UNKNOWN"
    assert result["status"] == status
    assert expected_message in result["message"]


def test_complete_category_with_known_unsuitable_factor_is_explained():
    category = {
        "category": "soil",
        "class": "N",
        "evaluation_status": "complete",
        "classification_basis": "known_unsuitable_factor",
        "total_criteria": 3,
        "applicable_criteria": 3,
        "classified_criteria": 3,
        "unknown_criteria": 0,
        "not_applicable_criteria": 0,
    }

    result = build_category_explanation(category)

    assert result["classification"] == "N"
    assert result["status"] == "complete"
    assert "facteur connu classé N" in result["message"]
    assert "évaluation partielle" not in result["message"]

# TESTS DE ROBUSTESSE DU BUILDER


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_factor_explanation_handles_non_finite_values(value):
    factor = {
        "variable": "soil_ph",
        "value": value,
        "unit": "pH",
        "class": "S1",
        "status": "classified",
    }

    result = build_factor_explanation(factor)

    assert "non disponible pH" in result["message"]
    assert result["classification"] == "S1"


def test_system_explanation_accepts_missing_coverage():
    system = {
        "production_system_name": "Maïs pluvial",
        "suitability_class": "UNKNOWN",
        "evaluation_status": "not_evaluable",
        "classification_basis": "no_classified_criteria",
        "coverage": None,
    }

    result = build_system_explanation(system)

    assert result["classification"] == "UNKNOWN"
    assert "Aucun critère" in result["message"]


@pytest.mark.parametrize("coverage", ["invalid", [], 12, True])
def test_system_explanation_rejects_invalid_coverage(coverage):
    system = {
        "production_system_name": "Maïs pluvial",
        "suitability_class": "UNKNOWN",
        "evaluation_status": "not_evaluable",
        "classification_basis": "no_classified_criteria",
        "coverage": coverage,
    }

    with pytest.raises(ValueError, match="couverture"):
        build_system_explanation(system)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("total_criteria", True),
        ("classified_criteria", False),
        ("unknown_criteria", 1.5),
        ("total_criteria", -1),
        ("classified_criteria", "2"),
    ],
)
def test_category_explanation_rejects_invalid_counters(field, value):
    category = {
        "category": "soil",
        "class": "UNKNOWN",
        "evaluation_status": "partial",
        "classification_basis": "insufficient_data",
        "total_criteria": 5,
        "classified_criteria": 2,
        "unknown_criteria": 3,
    }
    category[field] = value

    with pytest.raises(ValueError, match="compteur"):
        build_category_explanation(category)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("total_systems_evaluated", True),
        ("total_ranked_recommendations", 2.5),
        ("total_provisional_proposals", -1),
        ("unsuitable_systems", "3"),
    ],
)
def test_summary_explanation_rejects_invalid_counters(field, value):
    summary = {
        "total_systems_evaluated": 20,
        "total_ranked_recommendations": 3,
        "total_provisional_proposals": 4,
        "unsuitable_systems": 5,
        "insufficient_data_systems": 6,
        "excluded_from_recommendations": 2,
    }
    summary[field] = value

    with pytest.raises(ValueError, match="compteur"):
        build_summary_explanation(summary)


def test_missing_counters_are_treated_as_zero():
    result = build_summary_explanation({})

    assert result["total_systems_evaluated"] == 0
    assert result["recommendation_count"] == 0
    assert result["provisional_count"] == 0
    assert "0 système(s)" in result["message"]


@pytest.mark.parametrize("unit", [12, True, [], {}])
def test_factor_explanation_rejects_non_string_unit(unit):
    factor = {
        "variable": "soil_ph",
        "value": 5.2,
        "unit": unit,
        "class": "S1",
        "status": "classified",
    }

    with pytest.raises(ValueError, match="unité"):
        build_factor_explanation(factor)


def test_empty_unit_is_accepted():
    factor = {
        "variable": "soil_ph",
        "value": 5.2,
        "unit": "   ",
        "class": "S1",
        "status": "classified",
    }

    result = build_factor_explanation(factor)

    assert "5,2" in result["message"]
    assert "5,2  " not in result["message"]


def test_missing_category_counters_are_treated_as_zero():
    category = {
        "category": "soil",
        "class": "UNKNOWN",
        "evaluation_status": "partial",
        "classification_basis": "insufficient_data",
    }

    result = build_category_explanation(category)

    assert result["classification"] == "UNKNOWN"
    assert "0 critère(s)" in result["message"]


def test_factor_rejects_non_dictionary_input():
    with pytest.raises(ValueError, match="facteur"):
        build_factor_explanation([])


def test_category_rejects_non_dictionary_input():
    with pytest.raises(ValueError, match="catégorie"):
        build_category_explanation([])


def test_system_rejects_non_dictionary_input():
    with pytest.raises(ValueError, match="système"):
        build_system_explanation([])


def test_summary_rejects_non_dictionary_input():
    with pytest.raises(ValueError, match="résumé"):
        build_summary_explanation([])


@pytest.mark.parametrize(
    "status",
    ["temporal_mismatch", "temporal_basis_missing"],
)
def test_factor_explanation_describes_temporal_status(status):
    factor = {
        "variable": "mean_temperature",
        "value": 25,
        "unit": "C",
        "class": "UNKNOWN",
        "status": status,
        "message": "Statut technique d'origine.",
    }

    result = build_factor_explanation(factor)

    assert "période" in result["message"].lower()
