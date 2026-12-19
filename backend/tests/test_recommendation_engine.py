
import pytest

from app.services.agronomy.recommendation_engine import (
    generate_crop_recommendations,
)


class FakeSoilService:
    def __init__(self):
        self.calls = []
        self.closed = False

    def get_soil_properties(self, latitude, longitude, depth="0-20"):
        self.calls.append({
            "latitude": latitude,
            "longitude": longitude,
            "depth": depth,
        })

        if depth == "0-20":
            return {
                "depth": "0-20",
                "properties": {
                    "ph": [{
                        "depth": {"value": "0-20", "unit": "cm"},
                        "value": {"value": 6.2, "unit": None},
                        "uncertainty": None,
                    }],
                    "carbon_organic": [{
                        "depth": {"value": "0-20", "unit": "cm"},
                        "value": {"value": 12.0, "unit": "g/kg"},
                        "uncertainty": None,
                    }],
                    "texture_class": [{
                        "depth": {"value": "0-20", "unit": "cm"},
                        "value": {
                            "value": "Sandy Clay Loam",
                            "unit": None,
                        },
                        "uncertainty": None,
                    }],
                    "cation_exchange_capacity": [{
                        "depth": {"value": "0-20", "unit": "cm"},
                        "value": {
                            "value": 11.2,
                            "unit": "cmol(+)/kg",
                        },
                        "uncertainty": None,
                    }],
                },
            }

        if depth == "0":
            return {
                "depth": "0",
                "properties": {
                    "slope_angle": [{
                        "depth": {"value": "0", "unit": "cm"},
                        "value": {"value": 0.8, "unit": "degrees"},
                        "uncertainty": None,
                    }],
                },
            }

        raise ValueError(f"Profondeur inattendue : {depth}")

    def close(self):
        self.closed = True


def test_general_recommendation_uses_two_isda_layers():
    service = FakeSoilService()

    result = generate_crop_recommendations(
        latitude=-17.405166,
        longitude=48.499681,
        soil_service=service,
    )

    assert len(service.calls) == 2
    assert service.calls[0]["depth"] == "0-20"
    assert service.calls[1]["depth"] == "0"

    assert result["analysis_type"] == "general_crop_recommendation"
    assert result["location"]["latitude"] == -17.405166

    assert result["observations"]["soil"]["soil_ph"]["value"] == 6.2
    assert (
        result["observations"]["soil"][
            "effective_cation_exchange_capacity"
        ]["value"]
        == 11.2
    )

    assert result["observations"]["terrain"]["slope_angle"]["value"] == 0.8

    assert len(result["recommendations"]) > 0
    assert result["summary"]["total_systems_evaluated"] > 0

    # Un service injecté appartient à l'appelant.
    assert service.closed is False


def test_farmer_observations_complete_soil_observations():
    service = FakeSoilService()

    result = generate_crop_recommendations(
        latitude=-17.405166,
        longitude=48.499681,
        farmer_observations={
            "water": {
                "seasonal_water_availability": "available",
            },
        },
        soil_service=service,
    )

    assert (
        result["observations"]["water"][
            "seasonal_water_availability"
        ]
        == "available"
    )

    assert result["data_sources"]["additional_observations"] == "farmer"


def test_duplicate_observations_are_rejected():
    service = FakeSoilService()

    with pytest.raises(ValueError, match="Conflit d'observations"):
        generate_crop_recommendations(
            latitude=-17.405166,
            longitude=48.499681,
            farmer_observations={
                "soil": {
                    "soil_ph": {
                        "value": 6.5,
                        "unit": None,
                        "depth": "0-20",
                    },
                },
            },
            soil_service=service,
        )


def test_invalid_coordinates_are_rejected():
    service = FakeSoilService()

    with pytest.raises(ValueError, match="Latitude invalide"):
        generate_crop_recommendations(
            latitude=100,
            longitude=48.499681,
            soil_service=service,
        )

    assert service.calls == []


def test_invalid_farmer_observation_category_is_rejected():
    service = FakeSoilService()

    with pytest.raises(ValueError, match="Catégorie"):
        generate_crop_recommendations(
            latitude=-17.405166,
            longitude=48.499681,
            farmer_observations={
                "unknown_category": {
                    "some_variable": 12,
                },
            },
            soil_service=service,
        )

    assert service.calls == []


def test_partial_systems_are_not_ranked_as_recommendations():
    service = FakeSoilService()

    result = generate_crop_recommendations(
        latitude=-17.405166,
        longitude=48.499681,
        soil_service=service,
    )

    recommendations = result["recommendations"]

    assert len(recommendations) > 0

    for item in recommendations:
        if item["evaluation_status"] != "complete":
            # Aucun système incomplet ne doit recevoir de rang.
            assert item["rank"] is None

            # Un système explicitement exclu conserve son statut
            # d'exclusion, même si son évaluation est incomplète.
            if item["recommendation_status"] != "not_recommendable":
                assert item["recommendation_status"] == "insufficient_data"

    assert result["summary"]["total_ranked_recommendations"] == 0
    assert result["summary"]["has_recommendations"] is False
    assert result["summary"]["insufficient_data_systems"] > 0

def test_only_complete_s1_s2_s3_systems_receive_ranks():
    from app.services.agronomy.recommendation_engine import (
        _build_ranked_recommendations,
    )

    crop_evaluations = [{
        "systems": [
            {
                "production_system_id": "system_s1",
                "suitability_class": "S1",
                "evaluation_status": "complete",
                "coverage": {"coverage_ratio": 1.0},
            },
            {
                "production_system_id": "system_s2_partial",
                "suitability_class": "UNKNOWN",
                "evaluation_status": "partial",
                "coverage": {"coverage_ratio": 0.5},
            },
            {
                "production_system_id": "system_n",
                "suitability_class": "N",
                "evaluation_status": "partial",
                "coverage": {"coverage_ratio": 0.5},
            },
            {
                "production_system_id": "system_s3",
                "suitability_class": "S3",
                "evaluation_status": "complete",
                "coverage": {"coverage_ratio": 1.0},
            },
        ],
    }]

    result = _build_ranked_recommendations(crop_evaluations)

    by_id = {
        item["production_system_id"]: item
        for item in result
    }

    assert by_id["system_s1"]["rank"] == 1
    assert by_id["system_s1"]["recommendation_status"] == "recommended"

    assert by_id["system_s3"]["rank"] == 2
    assert by_id["system_s3"]["recommendation_status"] == "recommended"

    assert by_id["system_s2_partial"]["rank"] is None
    assert by_id["system_s2_partial"]["recommendation_status"] == "insufficient_data"

    assert by_id["system_n"]["rank"] is None
    assert by_id["system_n"]["recommendation_status"] == "unsuitable"


def test_provisional_profiles_are_not_presented_as_validated_recommendations():
    from app.services.agronomy.recommendation_engine import (
        _build_ranked_recommendations,
    )

    crop_evaluations = [{
        "systems": [
            {
                "production_system_id": "draft_system",
                "recommendation_eligible": True,
                "is_provisional": True,
                "suitability_class": "S1",
                "evaluation_status": "complete",
                "coverage": {"coverage_ratio": 1.0},
            },
            {
                "production_system_id": "validated_system",
                "recommendation_eligible": True,
                "is_provisional": False,
                "suitability_class": "S2",
                "evaluation_status": "complete",
                "coverage": {"coverage_ratio": 1.0},
            },
        ],
    }]

    result = _build_ranked_recommendations(crop_evaluations)

    by_id = {
        item["production_system_id"]: item
        for item in result
    }

    assert by_id["validated_system"]["recommendation_status"] == "recommended"
    assert by_id["validated_system"]["rank"] == 1

    assert by_id["draft_system"]["recommendation_status"] == "provisional"
    assert by_id["draft_system"]["rank"] == 1


def test_non_eligible_system_is_never_recommended():
    from app.services.agronomy.recommendation_engine import (
        _build_ranked_recommendations,
    )

    crop_evaluations = [{
        "systems": [
            {
                "production_system_id": "rice_tavy",
                "recommendation_eligible": False,
                "is_provisional": True,
                "suitability_class": "S1",
                "evaluation_status": "complete",
                "coverage": {"coverage_ratio": 1.0},
            },
        ],
    }]

    result = _build_ranked_recommendations(crop_evaluations)

    assert len(result) == 1
    assert result[0]["production_system_id"] == "rice_tavy"
    assert result[0]["rank"] is None
    assert result[0]["recommendation_status"] == "not_recommendable"


def test_rice_tavy_is_excluded_but_other_rice_systems_remain_eligible():
    from app.services.agronomy.crop_catalog import get_crop_profile

    rice = get_crop_profile("rice")

    systems = {
        system.id: system
        for system in rice.production_systems
    }

    assert systems["rice_tavy"].recommendation_eligible is False

    for system_id in (
        "rice_irrigated_lowland",
        "rice_rainfed_lowland",
        "rice_rainfed_upland",
    ):
        assert systems[system_id].recommendation_eligible is True


def test_recommendation_summary_distinguishes_provisional_proposals():
    from app.services.agronomy.recommendation_engine import (
        _build_summary,
    )

    summary = _build_summary([
        {
            "suitability_class": "S1",
            "evaluation_status": "complete",
            "recommendation_status": "recommended",
        },
        {
            "suitability_class": "S2",
            "evaluation_status": "complete",
            "recommendation_status": "provisional",
        },
        {
            "suitability_class": "UNKNOWN",
            "evaluation_status": "partial",
            "recommendation_status": "insufficient_data",
        },
        {
            "suitability_class": "S1",
            "evaluation_status": "complete",
            "recommendation_status": "not_recommendable",
        },
    ])

    assert summary["total_ranked_recommendations"] == 1
    assert summary["total_provisional_proposals"] == 1
    assert summary["insufficient_data_systems"] == 1
    assert summary["excluded_from_recommendations"] == 1
    assert summary["has_recommendations"] is True
    assert summary["has_provisional_proposals"] is True
