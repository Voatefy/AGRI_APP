from app.services.agronomy.explanation.explanation_builder import (
    build_category_explanation,
    build_system_explanation,
)


def test_category_explanation_uses_applicable_decision_count():
    category = {
        "category": "soil",
        "class": "UNKNOWN",
        "evaluation_status": "partial",
        "classification_basis": "insufficient_data",
        "total_criteria": 5,
        "decision_criteria": 4,
        "informative_criteria": 1,
        "applicable_criteria": 3,
        "not_applicable_criteria": 1,
        "classified_criteria": 2,
        "unknown_criteria": 1,
    }

    explanation = build_category_explanation(category)

    assert "2 critère(s) classé(s) sur 3" in explanation["message"]
    assert explanation["classification"] == "UNKNOWN"


def test_informative_only_category_explanation():
    category = {
        "category": "soil",
        "class": "UNKNOWN",
        "evaluation_status": "not_configured",
        "classification_basis": "no_decision_requirements",
        "total_criteria": 2,
        "decision_criteria": 0,
        "informative_criteria": 2,
        "applicable_criteria": 0,
        "classified_criteria": 0,
        "unknown_criteria": 0,
    }

    explanation = build_category_explanation(category)

    assert "informatifs" in explanation["message"]
    assert "ne participent pas" in explanation["message"]


def test_system_explanation_uses_decision_coverage():
    system = {
        "production_system_name": "Système de test",
        "suitability_class": "UNKNOWN",
        "evaluation_status": "partial",
        "classification_basis": "insufficient_data",
        "is_provisional": True,
        "coverage": {
            "total_criteria": 3,
            "informative_criteria": 2,
            "classified_criteria": 2,
            "unknown_criteria": 1,
            "coverage_ratio": 0.6667,
        },
    }

    explanation = build_system_explanation(system)

    assert "2 critère(s) classé(s) sur 3" in explanation["message"]
    assert explanation["classification"] == "UNKNOWN"
