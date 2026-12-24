from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from app.main import app
from app.services.agronomy.isdasoil_service import IsdaSoilError, IsdaSoilAuthenticationError
from app.services.agronomy.nasa_power_service import NasaPowerError

client = TestClient(app)
coords = {"latitude": -21.45, "longitude": 47.08}


def test_soil():
    with patch("app.api.field_data.IsdaSoilService") as factory:
        service = factory.return_value.__enter__.return_value
        service.get_soil_properties.side_effect = [
            {"properties": {}}, {"properties": {}}
        ]
        response = client.get("/api/v1/agronomy/soil", params=coords)
        assert response.status_code == 200
        assert set(response.json()["soil_profile"]["layers"]) == {"0-20", "0"}
        assert service.get_soil_properties.call_count == 2


def test_soil_surface_failure():
    with patch("app.api.field_data.IsdaSoilService") as factory:
        service = factory.return_value.__enter__.return_value
        service.get_soil_properties.side_effect = [
            {"properties": {}}, IsdaSoilError()
        ]
        response = client.get("/api/v1/agronomy/soil", params=coords)
        assert response.status_code == 200
        assert response.json()["warnings"]


def test_soil_auth():
    with patch("app.api.field_data.IsdaSoilService", side_effect=IsdaSoilAuthenticationError()):
        assert client.get("/api/v1/agronomy/soil", params=coords).status_code == 503


def test_climate():
    with patch("app.api.field_data.NasaPowerService") as factory:
        service = factory.return_value.__enter__.return_value
        service.get_climate_observations.return_value = {"mean_temperature": {"value": 20}}
        response = client.get("/api/v1/agronomy/climate", params=coords)
        assert response.status_code == 200
        assert response.json()["observations"]["climate"]["mean_temperature"]["value"] == 20


def test_climate_failure():
    with patch("app.api.field_data.NasaPowerService") as factory:
        factory.return_value.__enter__.return_value.get_climate_observations.side_effect = NasaPowerError()
        assert client.get("/api/v1/agronomy/climate", params=coords).status_code == 502


def test_invalid_coordinates():
    for route in ("soil", "climate"):
        assert client.get("/api/v1/agronomy/" + route, params={"latitude": 91, "longitude": 0}).status_code == 422
