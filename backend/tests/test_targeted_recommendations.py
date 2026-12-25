import pytest

from app.services.agronomy import recommendation_engine as engine


class FakeSoilService:
    def get_soil_properties(self, latitude, longitude, depth):
        return {"properties": {}}


def test_targeted_analysis_only_evaluates_selected_crop(monkeypatch):
    calls = []

    def fake_evaluate_crop(crop_id, observations):
        calls.append(crop_id)
        return {
            "crop_id": crop_id,
            "crop_name": "Culture test",
            "systems": [],
        }

    def forbid_general(observations):
        pytest.fail("Le mode ciblé ne doit pas évaluer toutes les cultures.")

    monkeypatch.setattr(engine, "evaluate_crop", fake_evaluate_crop)
    monkeypatch.setattr(engine, "evaluate_all_crops", forbid_general)
    monkeypatch.setattr(
        engine,
        "map_isdasoil_to_observations",
        lambda *args, **kwargs: {},
    )

    result = engine.generate_crop_recommendations(
        latitude=-21.456444,
        longitude=47.085149,
        crop_id="rice",
        soil_service=FakeSoilService(),
    )

    assert calls == ["rice"]
    assert result["analysis_type"] == "targeted_crop_recommendation"
    assert [c["crop_id"] for c in result["crop_evaluations"]] == ["rice"]


def test_general_analysis_keeps_general_mode(monkeypatch):
    calls = []

    def fake_evaluate_all(observations):
        calls.append(True)
        return []

    monkeypatch.setattr(engine, "evaluate_all_crops", fake_evaluate_all)
    monkeypatch.setattr(
        engine,
        "map_isdasoil_to_observations",
        lambda *args, **kwargs: {},
    )

    result = engine.generate_crop_recommendations(
        latitude=-21.456444,
        longitude=47.085149,
        soil_service=FakeSoilService(),
    )

    assert calls == [True]
    assert result["analysis_type"] == "general_crop_recommendation"


def test_unknown_crop_rejected_before_soil_request():
    class ForbiddenSoilService:
        def get_soil_properties(self, **kwargs):
            pytest.fail("Aucun appel au sol ne doit être effectué.")

    with pytest.raises(ValueError, match="Culture inconnue"):
        engine.generate_crop_recommendations(
            latitude=-21.456444,
            longitude=47.085149,
            crop_id="unknown_crop_test",
            soil_service=ForbiddenSoilService(),
        )
