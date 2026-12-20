from copy import deepcopy

import pytest

from app.services.agronomy.explanation.explanation_enrichment import (
    enrich_recommendation_result,
)


def make_factor():
    return {
        "variable": "soil_ph",
        "value": 6.0,
        "unit": "pH",
        "class": "S1",
        "status": "classified",
        "message": "Message technique d'origine.",
    }


def make_system():
    factor = make_factor()

    category = {
        "category": "soil",
        "class": "S1",
        "evaluation_status": "complete",
        "classification_basis": "complete_assessment",
        "total_criteria": 1,
        "applicable_criteria": 1,
        "classified_criteria": 1,
        "unknown_criteria": 0,
        "not_applicable_criteria": 0,
        "coverage_ratio": 1.0,
        "factors": [factor],
    }

    return {
        "crop_id": "rice",
        "crop_name": "Riz",
        "production_system_id": "irrigated_lowland",
        "production_system_name": "Riziculture irriguée de bas-fond",
        "suitability_class": "S1",
        "observed_class": "S1",
        "evaluation_status": "complete",
        "classification_basis": "complete_assessment",
        "is_provisional": False,
        "recommendation_status": "recommended",
        "rank": 1,
        "coverage": {
            "total_criteria": 1,
            "classified_criteria": 1,
            "unknown_criteria": 0,
        },
        "limiting_factors": [make_factor()],
        "categories": [category],
    }


def make_summary():
    return {
        "total_systems_evaluated": 1,
        "total_ranked_recommendations": 1,
        "total_provisional_proposals": 0,
        "unsuitable_systems": 0,
        "insufficient_data_systems": 0,
        "excluded_from_recommendations": 0,
    }


def test_enrichment_preserves_source_and_adds_explanations():
    system = make_system()
    original = {
        "summary": make_summary(),
        "recommendations": [system],
        "crop_evaluations": [
            {"crop_id": "rice", "crop_name": "Riz", "systems": [deepcopy(system)]}
        ],
    }
    original_snapshot = deepcopy(original)

    enriched = enrich_recommendation_result(original)

    # Le résultat source n'a subi aucune modification.
    assert original == original_snapshot

    result_system = enriched["recommendations"][0]
    assert result_system["explanation"]["type"] == "production_system"
    assert result_system["recommendation_explanation"]["type"] == "recommendation"

    category = result_system["categories"][0]
    assert category["explanation"]["type"] == "category"
    assert category["factors"][0]["explanation"]["type"] == "factor"

    assert result_system["limiting_factors"][0]["explanation"]["type"] == "factor"

    crop_system = enriched["crop_evaluations"][0]["systems"][0]
    assert crop_system["explanation"]["type"] == "production_system"
    assert crop_system["recommendation_explanation"]["type"] == "recommendation"

    assert enriched["summary"]["explanation"]["type"] == "analysis_summary"


def test_enrichment_does_not_change_classifications_statuses_or_messages():
    system = make_system()
    original_class = system["suitability_class"]
    original_status = system["evaluation_status"]
    original_recommendation_status = system["recommendation_status"]
    original_factor = system["categories"][0]["factors"][0]
    original_factor_class = original_factor["class"]
    original_factor_status = original_factor["status"]
    original_factor_message = original_factor["message"]

    enriched = enrich_recommendation_result({
        "summary": make_summary(),
        "recommendations": [system],
        "crop_evaluations": [],
    })

    result_system = enriched["recommendations"][0]
    result_factor = result_system["categories"][0]["factors"][0]

    assert result_system["suitability_class"] == original_class
    assert result_system["evaluation_status"] == original_status
    assert result_system["recommendation_status"] == original_recommendation_status
    assert result_factor["class"] == original_factor_class
    assert result_factor["status"] == original_factor_status
    assert result_factor["message"] == original_factor_message

    assert result_factor["explanation"]["classification"] == original_factor_class
    assert result_factor["explanation"]["status"] == original_factor_status

# TESTS DE ROBUSTESSE STRUCTURELLE


def test_enrichment_accepts_missing_optional_lists():
    result = enrich_recommendation_result({})

    assert result == {}


def test_enrichment_accepts_none_for_optional_lists():
    result = enrich_recommendation_result({
        "summary": None,
        "recommendations": None,
        "crop_evaluations": None,
    })

    assert result["summary"] is None
    assert result["recommendations"] is None
    assert result["crop_evaluations"] is None


def test_enrichment_accepts_missing_nested_lists():
    system = {
        "production_system_name": "Maïs pluvial",
        "suitability_class": "UNKNOWN",
        "evaluation_status": "not_evaluable",
        "classification_basis": "no_classified_criteria",
    }

    result = enrich_recommendation_result({
        "recommendations": [system],
    })

    enriched_system = result["recommendations"][0]

    assert enriched_system["explanation"]["type"] == "production_system"
    assert enriched_system["recommendation_explanation"]["type"] == "recommendation"


@pytest.mark.parametrize(
    "field",
    ["recommendations", "crop_evaluations"],
)
@pytest.mark.parametrize("value", ["invalid", {}, 12, True])
def test_enrichment_rejects_invalid_root_lists(field, value):
    with pytest.raises(ValueError, match="doit être une liste"):
        enrich_recommendation_result({field: value})


@pytest.mark.parametrize(
    ("result", "message"),
    [
        ({"recommendations": ["invalid"]}, "système"),
        ({"recommendations": [None]}, "système"),
        ({"crop_evaluations": ["invalid"]}, "culture"),
        ({"crop_evaluations": [None]}, "culture"),
    ],
)
def test_enrichment_rejects_invalid_root_items(result, message):
    with pytest.raises(ValueError, match=message):
        enrich_recommendation_result(result)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("systems", "invalid"),
        ("systems", {}),
        ("systems", 12),
    ],
)
def test_enrichment_rejects_invalid_crop_systems(field, value):
    crop = {
        "crop_id": "rice",
        "crop_name": "Riz",
        field: value,
    }

    with pytest.raises(ValueError, match="doit être une liste"):
        enrich_recommendation_result({
            "crop_evaluations": [crop],
        })


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("limiting_factors", "invalid"),
        ("limiting_factors", {}),
        ("categories", "invalid"),
        ("categories", {}),
    ],
)
def test_enrichment_rejects_invalid_system_lists(field, value):
    system = make_system()
    system[field] = value

    with pytest.raises(ValueError, match="doit être une liste"):
        enrich_recommendation_result({
            "recommendations": [system],
        })


@pytest.mark.parametrize(
    "factor",
    ["invalid", None, 12],
)
def test_enrichment_rejects_invalid_limiting_factor_items(factor):
    system = make_system()
    system["limiting_factors"] = [factor]

    with pytest.raises(ValueError, match="facteur"):
        enrich_recommendation_result({
            "recommendations": [system],
        })


@pytest.mark.parametrize(
    "category",
    ["invalid", None, 12],
)
def test_enrichment_rejects_invalid_category_items(category):
    system = make_system()
    system["categories"] = [category]

    with pytest.raises(ValueError, match="catégorie"):
        enrich_recommendation_result({
            "recommendations": [system],
        })


@pytest.mark.parametrize(
    "factor",
    ["invalid", None, 12],
)
def test_enrichment_rejects_invalid_category_factor_items(factor):
    system = make_system()
    system["categories"][0]["factors"] = [factor]

    with pytest.raises(ValueError, match="facteur"):
        enrich_recommendation_result({
            "recommendations": [system],
        })


@pytest.mark.parametrize(
    "value",
    ["invalid", [], 12, True],
)
def test_enrichment_rejects_invalid_summary(value):
    with pytest.raises(ValueError, match="résumé"):
        enrich_recommendation_result({
            "summary": value,
        })


def test_enrichment_rejects_non_dictionary_root():
    with pytest.raises(ValueError, match="résultat de recommandation"):
        enrich_recommendation_result([])


def test_enrichment_does_not_mutate_source_when_validation_fails():
    original = {
        "recommendations": [
            {
                **make_system(),
                "categories": ["invalid"],
            }
        ]
    }
    snapshot = deepcopy(original)

    try:
        enrich_recommendation_result(original)
    except ValueError:
        pass
    else:
        raise AssertionError("Une structure invalide aurait dû être rejetée.")

    assert original == snapshot
