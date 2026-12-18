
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
