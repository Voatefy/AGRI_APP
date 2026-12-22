import pytest

from app.services.agronomy.recommendation_engine import (
    generate_crop_recommendations,
)


class FakeSoilService:
    def __init__(self):
        self.calls = []

    def get_soil_properties(self, latitude, longitude, depth):
        self.calls.append(depth)
        return {"properties": {}}

    def close(self):
        pass


class FakeClimateService:
    def __init__(self):
        self.calls = []

    def get_climate_observations(self, latitude, longitude):
        self.calls.append((latitude, longitude))
        return {}


def test_recommendation_engine_rejects_system_without_crop():
    with pytest.raises(
        ValueError,
        match="nécessite crop_id",
    ):
        generate_crop_recommendations(
            latitude=-18.9,
            longitude=47.5,
            soil_service=FakeSoilService(),
            climate_service=FakeClimateService(),
            production_system_id="irrigated_lowland",
        )


def test_recommendation_engine_rejects_unknown_crop():
    with pytest.raises(ValueError, match="Aucune culture"):
        generate_crop_recommendations(
            latitude=-18.9,
            longitude=47.5,
            soil_service=FakeSoilService(),
            climate_service=FakeClimateService(),
            crop_id="unknown_crop",
        )


def test_recommendation_engine_rejects_unknown_system():
    with pytest.raises(ValueError, match="n'existe pas"):
        generate_crop_recommendations(
            latitude=-18.9,
            longitude=47.5,
            soil_service=FakeSoilService(),
            climate_service=FakeClimateService(),
            crop_id="rice",
            production_system_id="unknown_system",
        )


@pytest.mark.parametrize(
    "selection",
    [
        {"production_system_id": "irrigated_lowland"},
        {"crop_id": "unknown_crop"},
        {
            "crop_id": "rice",
            "production_system_id": "unknown_system",
        },
    ],
)
def test_invalid_selection_is_rejected_before_external_services(selection):
    soil_service = FakeSoilService()
    climate_service = FakeClimateService()

    with pytest.raises(ValueError):
        generate_crop_recommendations(
            latitude=-18.9,
            longitude=47.5,
            soil_service=soil_service,
            climate_service=climate_service,
            **selection,
        )

    assert soil_service.calls == []
    assert climate_service.calls == []
