from app.schemas.recommendation import CropRecommendationResponse
from app.services.agronomy.explanation.explanation_enrichment import (
    enrich_recommendation_result,
)


def test_observation_metadata_survives_enrichment_validation_and_serialization():
    factor = {
        "variable": "organic_carbon",
        "value": 15.2,
        "unit": "g/kg",
        "class": "S1",
        "status": "classified",
        "message": "Teneur en carbone organique favorable.",
        "source_ids": ["ISDA_SOIL_REFERENCE"],
        "evidence_status": "documented",
        "observation_metadata": {
            "source": "iSDAsoil",
            "depth": "0-20",
            "method": "estimation",
            "unit": "g/kg",
            "is_model_estimate": True,
            "temporal_basis": "unspecified",
        },
    }

    system = {
        "crop_id": "maize",
        "crop_name": "Maïs",
        "crop_profile_status": "draft",
        "profile_version": "1.0",
        "production_system_id": "rainfed",
        "production_system_name": "Maïs pluvial",
        "recommendation_eligible": True,
        "suitability_class": "S1",
        "observed_class": "S1",
        "classification_basis": "complete_assessment",
        "evaluation_status": "complete",
        "is_provisional": True,
        "recommendation_status": "provisional",
        "rank": 1,
        "coverage": {
            "total_criteria": 1,
            "classified_criteria": 1,
            "unknown_criteria": 0,
            "coverage_ratio": 1.0,
        },
        "limiting_factors": [factor.copy()],
        "categories": [
            {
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
                "factors": [factor.copy()],
            }
        ],
        "warnings": [],
    }

    payload = {
        "analysis_type": "general_crop_recommendation",
        "location": {
            "latitude": -18.9,
            "longitude": 47.5,
        },
        "data_sources": {
            "soil": ["iSDAsoil"],
            "climate": ["NASA POWER"],
            "additional_observations": "farmer",
        },
        "observations": {
            "soil": {},
            "water": {},
            "climate": {},
            "terrain": {},
        },
        "summary": {
            "total_systems_evaluated": 1,
            "suitability_classes": {"S1": 1},
            "evaluation_statuses": {"complete": 1},
            "recommendation_statuses": {"provisional": 1},
            "total_ranked_recommendations": 1,
            "total_provisional_proposals": 1,
            "unsuitable_systems": 0,
            "insufficient_data_systems": 0,
            "excluded_from_recommendations": 0,
            "has_recommendations": False,
            "has_provisional_proposals": True,
            "has_determined_suitability": True,
            "has_evaluable_system": True,
        },
        "recommendations": [system],
        "crop_evaluations": [
            {
                "crop_id": "maize",
                "crop_name": "Maïs",
                "systems": [system.copy()],
            }
        ],
        "warnings": [],
    }

    enriched = enrich_recommendation_result(payload)
    response = CropRecommendationResponse.model_validate(enriched)
    serialized = response.model_dump(by_alias=True)

    for path in (
        serialized["recommendations"][0]["categories"][0]["factors"][0],
        serialized["recommendations"][0]["limiting_factors"][0],
    ):
        assert path["source_ids"] == ["ISDA_SOIL_REFERENCE"]
        assert path["evidence_status"] == "documented"
        assert path["observation_metadata"]["source"] == "iSDAsoil"
        assert path["observation_metadata"]["depth"] == "0-20"
        assert path["observation_metadata"]["method"] == "estimation"
        assert path["observation_metadata"]["is_model_estimate"] is True
