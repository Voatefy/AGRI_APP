import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.api import agronomy
from app.services.agronomy import recommendation_engine as recommendation_engine_module
from app.services.agronomy.isdasoil_service import (
    IsdaSoilAuthenticationError,
    IsdaSoilError,
)
from app.services.agronomy.crop_catalog import CropCatalogError


class FakeNasaPowerService:
    instances = []

    def __init__(self):
        self.closed = False
        self.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.closed = True

    def get_climate_observations(self, latitude, longitude):
        return {
            "mean_temperature": {
                "value": 18.13,
                "unit": "C",
                "source": "NASA POWER",
            }
        }


@pytest.fixture(autouse=True)
def fake_nasa_power_service(monkeypatch):
    FakeNasaPowerService.instances = []
    monkeypatch.setattr(
        agronomy,
        "NasaPowerService",
        FakeNasaPowerService,
    )


client = TestClient(app)


class ContractFakeSoilService:
    def __init__(self, surface_error=None, shallow_error=None, include_ph=True):
        self.surface_error = surface_error
        self.shallow_error = shallow_error
        self.include_ph = include_ph
        self.calls = []

    def get_soil_properties(self, latitude, longitude, depth="0-20"):
        self.calls.append(depth)

        if depth == "0-20" and self.shallow_error is not None:
            raise self.shallow_error

        if depth == "0" and self.surface_error is not None:
            raise self.surface_error

        if depth == "0-20":
            properties = {}
            if self.include_ph:
                properties["ph"] = [{
                    "depth": {"value": "0-20", "unit": "cm"},
                    "value": {"value": 6.2, "unit": None},
                    "uncertainty": None,
                }]
            properties["texture_class"] = [{
                "depth": {"value": "0-20", "unit": "cm"},
                "value": {"value": "Sandy Clay Loam", "unit": None},
                "uncertainty": None,
            }]
            return {"depth": "0-20", "properties": properties}

        return {"depth": "0", "properties": {}}

    def close(self):
        pass


def collect_factor_results(value):
    factors = []

    if isinstance(value, dict):
        if "variable" in value and "status" in value:
            factors.append(value)
        for nested in value.values():
            factors.extend(collect_factor_results(nested))
    elif isinstance(value, list):
        for nested in value:
            factors.extend(collect_factor_results(nested))

    return factors


def valid_engine_result():
    return {
        "analysis_type": "general_crop_recommendation",
        "location": {
            "latitude": -21.456444,
            "longitude": 47.085149,
        },
        "data_sources": {
            "soil": ["iSDAsoil"],
            "climate": ["NASA POWER"],
            "additional_observations": None,
        },
        "observations": {
            "soil": {
                "soil_ph": {
                    "value": 5.8,
                    "unit": None,
                    "depth": "0-20",
                    "source": "iSDAsoil",
                    "is_model_estimate": True,
                    "uncertainty": None,
                }
            }
        },
        "summary": {
            "total_systems_evaluated": 0,
            "suitability_classes": {
                "S1": 0,
                "S2": 0,
                "S3": 0,
                "N": 0,
                "UNKNOWN": 0,
            },
            "evaluation_statuses": {
                "complete": 0,
                "partial": 0,
                "not_evaluable": 0,
            },
            "recommendation_statuses": {
                "recommended": 0,
                "provisional": 0,
                "unsuitable": 0,
                "insufficient_data": 0,
                "not_recommendable": 0,
            },
            "total_ranked_recommendations": 0,
            "total_provisional_proposals": 0,
            "unsuitable_systems": 0,
            "insufficient_data_systems": 0,
            "excluded_from_recommendations": 0,
            "has_recommendations": False,
            "has_provisional_proposals": False,
            "has_determined_suitability": False,
            "has_evaluable_system": False,
        },
        "recommendations": [],
        "crop_evaluations": [],
        "warnings": [
            "Les propriétés iSDAsoil sont des estimations modélisées."
        ],
    }


def test_catalog_endpoint_lists_17_crops_and_20_systems():
    response = client.get("/api/v1/agronomy/crops")

    assert response.status_code == 200
    data = response.json()

    assert len(data["crops"]) == 17
    assert sum(
        len(crop["production_systems"])
        for crop in data["crops"]
    ) == 20


def test_catalog_endpoint_returns_crop_and_production_system():
    crop_response = client.get("/api/v1/agronomy/crops/rice")
    system_response = client.get(
        "/api/v1/agronomy/crops/rice/systems/rice_irrigated_lowland"
    )

    assert crop_response.status_code == 200
    assert crop_response.json()["id"] == "rice"
    assert system_response.status_code == 200
    assert system_response.json()["id"] == "rice_irrigated_lowland"


def test_catalog_endpoint_returns_404_for_unknown_items():
    crop_response = client.get("/api/v1/agronomy/crops/unknown")
    system_response = client.get(
        "/api/v1/agronomy/crops/rice/systems/unknown"
    )

    assert crop_response.status_code == 404
    assert system_response.status_code == 404


def test_recommendations_endpoint_returns_typed_response(monkeypatch):
    captured = {}

    def fake_generate_crop_recommendations(
        latitude,
        longitude,
        farmer_observations=None,
        climate_service=None,
    ):
        captured["latitude"] = latitude
        captured["longitude"] = longitude
        captured["farmer_observations"] = farmer_observations
        captured["climate_service"] = climate_service
        return valid_engine_result()

    monkeypatch.setattr(
        agronomy,
        "generate_crop_recommendations",
        fake_generate_crop_recommendations,
    )

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={
            "latitude": -21.456444,
            "longitude": 47.085149,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["analysis_type"] == "general_crop_recommendation"
    assert data["location"]["latitude"] == -21.456444
    assert data["location"]["longitude"] == 47.085149
    assert data["data_sources"]["soil"] == ["iSDAsoil"]
    assert data["data_sources"]["climate"] == ["NASA POWER"]
    assert data["observations"]["soil"]["soil_ph"]["value"] == 5.8
    assert data["summary"]["total_systems_evaluated"] == 0
    assert data["recommendations"] == []
    assert data["crop_evaluations"] == []

    assert captured["latitude"] == -21.456444
    assert captured["longitude"] == 47.085149
    assert captured["farmer_observations"] is None
    assert isinstance(captured["climate_service"], FakeNasaPowerService)
    assert FakeNasaPowerService.instances[0].closed is True


def test_recommendations_endpoint_passes_farmer_observations(monkeypatch):
    farmer_observations = {
        "water": {
            "water_availability": {
                "value": "available",
            }
        }
    }

    captured = {}

    def fake_generate_crop_recommendations(
        latitude,
        longitude,
        farmer_observations=None,
        climate_service=None,
    ):
        captured["farmer_observations"] = farmer_observations
        captured["climate_service"] = climate_service
        return valid_engine_result()

    monkeypatch.setattr(
        agronomy,
        "generate_crop_recommendations",
        fake_generate_crop_recommendations,
    )

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={
            "latitude": -21.456444,
            "longitude": 47.085149,
            "farmer_observations": farmer_observations,
        },
    )

    assert response.status_code == 200
    assert captured["farmer_observations"] == farmer_observations
    assert isinstance(captured["climate_service"], FakeNasaPowerService)


def test_recommendations_endpoint_rejects_invalid_latitude():
    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={
            "latitude": 95,
            "longitude": 47.085149,
        },
    )

    assert response.status_code == 422


def test_recommendations_endpoint_rejects_invalid_observation_category():
    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={
            "latitude": -21.456444,
            "longitude": 47.085149,
            "farmer_observations": {
                "unknown_category": {
                    "some_variable": 10,
                }
            },
        },
    )

    assert response.status_code == 422


def test_recommendations_endpoint_handles_isda_authentication_error(
    monkeypatch,
):
    def fake_generate_crop_recommendations(**kwargs):
        raise IsdaSoilAuthenticationError("Authentication failed")

    monkeypatch.setattr(
        agronomy,
        "generate_crop_recommendations",
        fake_generate_crop_recommendations,
    )

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={
            "latitude": -21.456444,
            "longitude": 47.085149,
        },
    )

    assert response.status_code == 503
    assert "iSDAsoil" in response.json()["detail"]


def test_recommendations_endpoint_handles_isda_service_error(monkeypatch):
    def fake_generate_crop_recommendations(**kwargs):
        raise IsdaSoilError("Service unavailable")

    monkeypatch.setattr(
        agronomy,
        "generate_crop_recommendations",
        fake_generate_crop_recommendations,
    )

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={
            "latitude": -21.456444,
            "longitude": 47.085149,
        },
    )

    assert response.status_code == 502
    assert "iSDAsoil" in response.json()["detail"]


def test_api_preserves_shallow_soil_when_surface_layer_is_unavailable(monkeypatch):
    service = ContractFakeSoilService(
        surface_error=IsdaSoilError("surface unavailable")
    )

    monkeypatch.setattr(
        recommendation_engine_module,
        "IsdaSoilService",
        lambda: service,
    )

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={"latitude": -21.456444, "longitude": 47.085149},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["observations"]["soil"]["soil_ph"]["value"] == 6.2
    assert "terrain" not in data["observations"]
    assert any(
        "surface 0 cm" in warning and "restent inconnus" in warning
        for warning in data["warnings"]
    )

    factors = collect_factor_results(data["crop_evaluations"])
    terrain_factors = [
        factor for factor in factors
        if factor.get("category") == "terrain"
    ]
    assert terrain_factors
    assert all(factor["class"] == "UNKNOWN" for factor in terrain_factors)


def test_api_shallow_isda_error_remains_http_502(monkeypatch):
    service = ContractFakeSoilService(
        shallow_error=IsdaSoilError("shallow unavailable")
    )

    monkeypatch.setattr(
        recommendation_engine_module,
        "IsdaSoilService",
        lambda: service,
    )

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={"latitude": -21.456444, "longitude": 47.085149},
    )

    assert response.status_code == 502
    assert "iSDAsoil" in response.json()["detail"]
    assert service.calls == ["0-20"]


def test_api_rejects_missing_unit_for_ordinary_numeric_requirement(monkeypatch):
    service = ContractFakeSoilService(include_ph=False)

    monkeypatch.setattr(
        recommendation_engine_module,
        "IsdaSoilService",
        lambda: service,
    )

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={
            "latitude": -21.456444,
            "longitude": 47.085149,
            "farmer_observations": {
                "terrain": {"slope_angle": {"value": 3.0}},
            },
        },
    )

    assert response.status_code == 200
    factors = collect_factor_results(response.json()["crop_evaluations"])
    slope_factors = [
        factor for factor in factors
        if factor["variable"] == "slope_angle"
        and factor["evidence_status"] == "documented"
    ]

    assert slope_factors
    assert all(factor["status"] == "unit_missing" for factor in slope_factors)
    assert all(factor["class"] == "UNKNOWN" for factor in slope_factors)


def test_api_accepts_ph_observation_without_explicit_unit(monkeypatch):
    service = ContractFakeSoilService(include_ph=False)

    monkeypatch.setattr(
        recommendation_engine_module,
        "IsdaSoilService",
        lambda: service,
    )

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={
            "latitude": -21.456444,
            "longitude": 47.085149,
            "farmer_observations": {
                "soil": {
                    "soil_ph": {"value": 6.0, "depth": "0-20"}
                },
            },
        },
    )

    assert response.status_code == 200
    factors = collect_factor_results(response.json()["crop_evaluations"])
    ph_factors = [
        factor for factor in factors
        if factor["variable"] in {"soil_ph", "flooded_soil_ph"}
        and factor["status"] == "classified"
    ]

    assert ph_factors


def test_api_excessive_numeric_value_is_unknown_not_http_error(monkeypatch):
    service = ContractFakeSoilService(include_ph=False)

    monkeypatch.setattr(
        recommendation_engine_module,
        "IsdaSoilService",
        lambda: service,
    )

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={
            "latitude": -21.456444,
            "longitude": 47.085149,
            "farmer_observations": {
                "soil": {
                    "soil_ph": {
                        "value": 10**400,
                        "depth": "0-20",
                    }
                },
            },
        },
    )

    assert response.status_code == 200
    factors = collect_factor_results(response.json()["crop_evaluations"])
    ph_factors = [
        factor for factor in factors
        if factor["variable"] == "soil_ph"
        and factor["evidence_status"] == "documented"
    ]

    assert ph_factors
    assert all(factor["class"] == "UNKNOWN" for factor in ph_factors)
    assert all(factor["status"] == "invalid_data" for factor in ph_factors)


def test_recommendations_endpoint_handles_engine_value_error(monkeypatch):
    def fake_generate_crop_recommendations(**kwargs):
        raise ValueError("Observations invalides.")

    monkeypatch.setattr(
        agronomy,
        "generate_crop_recommendations",
        fake_generate_crop_recommendations,
    )

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={
            "latitude": -21.456444,
            "longitude": 47.085149,
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Observations invalides."


def test_recommendations_endpoint_handles_crop_catalog_error(monkeypatch):
    def fake_generate_crop_recommendations(**kwargs):
        raise CropCatalogError("Invalid catalog")

    monkeypatch.setattr(
        agronomy,
        "generate_crop_recommendations",
        fake_generate_crop_recommendations,
    )

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={
            "latitude": -21.456444,
            "longitude": 47.085149,
        },
    )

    assert response.status_code == 503


def test_recommendations_endpoint_returns_all_explanation_levels(monkeypatch):
    from copy import deepcopy

    factor = {
        "variable": "soil_ph",
        "value": 6.0,
        "unit": "pH",
        "class": "S1",
        "status": "classified",
        "message": "Résultat technique original.",
    }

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

    system = {
        "crop_id": "rice",
        "crop_name": "Riz",
        "crop_scientific_name": "Oryza sativa",
        "crop_profile_status": "validated",
        "profile_version": "1.0",
        "production_system_id": "irrigated_lowland",
        "production_system_name": "Riziculture irriguée de bas-fond",
        "recommendation_eligible": True,
        "suitability_class": "S1",
        "observed_class": "S1",
        "classification_basis": "complete_assessment",
        "evaluation_status": "complete",
        "is_provisional": False,
        "coverage": {
            "total_criteria": 1,
            "classified_criteria": 1,
            "unknown_criteria": 0,
            "coverage_ratio": 1.0,
        },
        "limiting_factors": [deepcopy(factor)],
        "categories": [category],
        "warnings": [],
        "rank": 1,
        "recommendation_status": "recommended",
    }

    engine_result = valid_engine_result()
    engine_result["summary"].update({
        "total_systems_evaluated": 1,
        "suitability_classes": {
            "S1": 1, "S2": 0, "S3": 0, "N": 0, "UNKNOWN": 0,
        },
        "evaluation_statuses": {
            "complete": 1, "partial": 0, "not_evaluable": 0,
        },
        "recommendation_statuses": {
            "recommended": 1,
            "provisional": 0,
            "unsuitable": 0,
            "insufficient_data": 0,
            "not_recommendable": 0,
        },
        "total_ranked_recommendations": 1,
        "has_recommendations": True,
        "has_determined_suitability": True,
        "has_evaluable_system": True,
    })
    engine_result["recommendations"] = [deepcopy(system)]
    engine_result["crop_evaluations"] = [
        {
            "crop_id": "rice",
            "crop_name": "Riz",
            "systems": [deepcopy(system)],
        }
    ]

    monkeypatch.setattr(
        agronomy,
        "generate_crop_recommendations",
        lambda **kwargs: engine_result,
    )

    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={
            "latitude": -21.456444,
            "longitude": 47.085149,
        },
    )

    assert response.status_code == 200, response.text
    data = response.json()

    assert data["summary"]["explanation"]["type"] == "analysis_summary"

    recommended_system = data["recommendations"][0]
    assert recommended_system["explanation"]["type"] == "production_system"
    assert recommended_system["recommendation_explanation"]["type"] == "recommendation"

    recommended_category = recommended_system["categories"][0]
    assert recommended_category["explanation"]["type"] == "category"
    assert recommended_category["factors"][0]["explanation"]["type"] == "factor"

    assert (
        recommended_system["limiting_factors"][0]["explanation"]["type"]
        == "factor"
    )

    crop_system = data["crop_evaluations"][0]["systems"][0]
    assert crop_system["explanation"]["type"] == "production_system"
    assert crop_system["recommendation_explanation"]["type"] == "recommendation"

    # Les explications restent distinctes des messages techniques.
    assert (
        recommended_category["factors"][0]["message"]
        == "Résultat technique original."
    )
