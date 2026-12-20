import math

import pytest

from app.services.agronomy.nasa_power_service import (
    NasaPowerError,
    NasaPowerService,
)


class FakeResponse:
    def __init__(self, payload, status_error=None):
        self.payload = payload
        self.status_error = status_error

    def raise_for_status(self):
        if self.status_error:
            raise self.status_error

    def json(self):
        return self.payload


class FakeHttpClient:
    def __init__(self, response):
        self.response = response
        self.calls = []
        self.closed = False

    def get(self, url, params):
        self.calls.append((url, params))
        return self.response

    def close(self):
        self.closed = True


def sample_payload():
    months = {
        "JAN": 12.11,
        "FEB": 10.27,
        "MAR": 7.68,
        "APR": 3.25,
        "MAY": 2.23,
        "JUN": 2.09,
        "JUL": 2.01,
        "AUG": 1.04,
        "SEP": 1.05,
        "OCT": 2.62,
        "NOV": 5.62,
        "DEC": 8.57,
    }
    return {
        "properties": {
            "parameter": {
                "T2M": {"ANN": 18.13},
                "T2M_MAX": {"ANN": 33.73},
                "T2M_MIN": {"ANN": 2.95},
                "PRECTOTCORR": months,
            }
        },
        "parameters": {
            "T2M": {"units": "C"},
            "T2M_MAX": {"units": "C"},
            "T2M_MIN": {"units": "C"},
            "PRECTOTCORR": {"units": "mm/day"},
        },
    }


def test_nasa_power_service_parses_climatology_and_builds_annual_rainfall():
    service = NasaPowerService()
    client = FakeHttpClient(FakeResponse(sample_payload()))
    service.client = client

    result = service.get_climate_observations(
        latitude=-21.456444,
        longitude=47.085149,
    )

    assert result["mean_temperature"]["value"] == 18.13
    assert result["mean_temperature"]["temporal_basis"] == "annual_climatology"
    assert result["mean_max_temperature"]["value"] == 33.73
    assert result["mean_max_temperature"]["temporal_basis"] == "annual_climatology"
    assert result["mean_min_temperature"]["temporal_basis"] == "annual_climatology"
    assert result["mean_min_temperature"]["value"] == 2.95
    assert result["annual_rainfall"]["unit"] == "mm/year"
    assert result["annual_rainfall"]["period"] == "2001-2025"
    assert result["annual_rainfall"]["temporal_basis"] == "annual_climatology"
    assert (
        result["annual_rainfall"]["measurement_type"]
        == "annual_climatological_total"
    )
    assert result["annual_rainfall"]["value"] > 0

    url, params = client.calls[0]
    assert url == service.BASE_URL
    assert params["community"] == "AG"
    assert params["latitude"] == -21.456444
    assert params["longitude"] == 47.085149
    assert params["format"] == "JSON"


def test_average_days_per_month_accounts_for_leap_years():
    # 2001-2025 contient six années bissextiles.
    assert NasaPowerService._average_days_per_month(2) == pytest.approx(
        28.24
    )
    assert NasaPowerService._average_days_per_month(1) == 31.0


def test_nasa_power_rejects_invalid_coordinates_before_http_call():
    service = NasaPowerService()
    client = FakeHttpClient(FakeResponse(sample_payload()))
    service.client = client

    with pytest.raises(ValueError, match="Latitude invalide"):
        service.get_climate_observations(95, 47)

    assert client.calls == []


def test_nasa_power_rejects_response_without_climate_parameters():
    service = NasaPowerService()
    service.client = FakeHttpClient(FakeResponse({"properties": {}}))

    with pytest.raises(NasaPowerError, match="aucune donnée climatique"):
        service.get_climate_observations(-21.4, 47.0)


def test_nasa_power_omits_annual_rainfall_when_a_month_is_missing():
    payload = sample_payload()
    payload["properties"]["parameter"]["PRECTOTCORR"]["FEB"] = -999

    service = NasaPowerService()
    service.client = FakeHttpClient(FakeResponse(payload))

    result = service.get_climate_observations(-21.4, 47.0)

    assert "mean_temperature" in result
    assert "annual_rainfall" not in result


@pytest.mark.parametrize(
    "value",
    [math.nan, math.inf, -math.inf, -999, 10**400],
    ids=[
        "nan",
        "positive-infinity",
        "negative-infinity",
        "sentinel",
        "overflow",
    ],
)
def test_nasa_power_omits_non_finite_and_sentinel_annual_temperature(value):
    payload = sample_payload()
    payload["properties"]["parameter"]["T2M"]["ANN"] = value
    service = NasaPowerService()
    service.client = FakeHttpClient(FakeResponse(payload))

    result = service.get_climate_observations(-21.4, 47.0)

    assert "mean_temperature" not in result


@pytest.mark.parametrize(
    "value",
    [math.nan, math.inf, -math.inf, -999, 10**400],
    ids=[
        "nan",
        "positive-infinity",
        "negative-infinity",
        "sentinel",
        "overflow",
    ],
)
def test_nasa_power_omits_annual_rainfall_with_non_finite_or_sentinel_month(value):
    payload = sample_payload()
    payload["properties"]["parameter"]["PRECTOTCORR"]["JAN"] = value
    service = NasaPowerService()
    service.client = FakeHttpClient(FakeResponse(payload))

    result = service.get_climate_observations(-21.4, 47.0)

    assert "mean_temperature" in result
    assert "annual_rainfall" not in result


def test_nasa_power_context_manager_closes_http_client():
    service = NasaPowerService()
    client = FakeHttpClient(FakeResponse(sample_payload()))
    service.client = client

    with service:
        pass

    assert client.closed is True

@pytest.mark.parametrize(
    ("malformed_section", "invalid_value"),
    [
        ("properties", []),
        ("parameter", []),
        ("parameters", []),
    ],
)
def test_nasa_power_rejects_malformed_nested_objects(
    malformed_section,
    invalid_value,
):
    payload = sample_payload()

    if malformed_section == "properties":
        payload["properties"] = invalid_value
    elif malformed_section == "parameter":
        payload["properties"]["parameter"] = invalid_value
    else:
        payload["parameters"] = invalid_value

    service = NasaPowerService()
    service.client = FakeHttpClient(FakeResponse(payload))

    with pytest.raises(NasaPowerError, match="format inattendu"):
        service.get_climate_observations(-21.4, 47.0)

