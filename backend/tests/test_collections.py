from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.agronomy.collection_store import (
    save_collection,
    get_collection,
    CollectionNotFoundError,
)
import pytest

client = TestClient(app)
COORDS = {"latitude": -21.45, "longitude": 47.08}


def test_collection_then_recommendation_without_provider_calls():
    soil = {
        "soil_profile": {
            "source": "iSDAsoil",
            **COORDS,
            "layers": {"0-20": {}, "0": {}},
        },
        "warnings": [],
    }
    climate = {
        "observations": {"climate": {}},
        "warnings": [],
    }

    with (
        patch("app.api.collections.get_soil", return_value=soil) as s,
        patch("app.api.collections.get_climate", return_value=climate) as c,
    ):
        response = client.post("/api/v1/agronomy/collections", json=COORDS)
        assert response.status_code == 201, response.text
        collection_id = response.json()["collection_id"]
        assert s.call_count == 1
        assert c.call_count == 1

    with (
        patch(
            "app.services.agronomy.recommendation_engine.IsdaSoilService",
            side_effect=AssertionError("Nouvel appel sol interdit"),
        ),
        patch(
            "app.services.agronomy.nasa_power_service."
            "NasaPowerService.get_climate_observations",
            side_effect=AssertionError("Nouvel appel climat interdit"),
        ),
    ):
        result = client.post(
            "/api/v1/agronomy/recommendations",
            json={**COORDS, "collection_id": collection_id},
        )
    assert result.status_code == 200, result.text
    assert "recommendations" in result.json()


def test_unknown_collection():
    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={**COORDS, "collection_id": "unknown"},
    )
    assert response.status_code == 404


def test_collection_wrong_location():
    key = save_collection(**COORDS, soil={}, climate={}, warnings=[])
    response = client.post(
        "/api/v1/agronomy/recommendations",
        json={**COORDS, "latitude": -20, "collection_id": key},
    )
    assert response.status_code == 409


def test_collection_invalid_coordinates():
    response = client.post(
        "/api/v1/agronomy/collections",
        json={"latitude": 91, "longitude": 0},
    )
    assert response.status_code == 422


def test_expiration():
    with patch(
        "app.services.agronomy.collection_store.monotonic",
        return_value=100,
    ):
        key = save_collection(**COORDS, soil={}, climate={}, warnings=[])
    with patch(
        "app.services.agronomy.collection_store.monotonic",
        return_value=1901,
    ):
        with pytest.raises(CollectionNotFoundError):
            get_collection(key, **COORDS)
