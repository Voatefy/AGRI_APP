import pytest

from app.services.agronomy.recommendation_engine import (
    generate_crop_recommendations,
)


class FakeSoilService:
    def get_soil_properties(self, latitude, longitude, depth):
        return {"properties": {}}

    def close(self):
        pass


class FakeClimateService:
    def get_climate_observations(self, latitude, longitude):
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
