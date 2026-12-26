import pytest

from app.services.agronomy.recommendation_engine import _merge_observations
from app.services.agronomy.suitability_engine import _get_observation


def test_distinct_temperature_periods_are_preserved():
    campaign = {
        "value": 24, "unit": "celsius", "temporal_basis": "campaign",
        "source": "farmer",
    }
    annual = {
        "value": 19, "unit": "celsius",
        "temporal_basis": "annual_climatology", "source": "NASA POWER",
    }
    first = {"climate": {"mean_temperature": campaign}}
    second = {"climate": {"mean_temperature": annual}}
    merged = _merge_observations(first, second)
    assert _get_observation(merged, "climate", "mean_temperature", "campaign") == campaign
    assert _get_observation(merged, "climate", "mean_temperature", "annual_climatology") == annual
    assert _get_observation(merged, "climate", "mean_temperature", "other") is None
    assert _get_observation(merged, "climate", "mean_temperature") is None
    assert first["climate"]["mean_temperature"] == campaign
    reverse = _merge_observations(second, first)
    assert reverse == merged


def test_same_period_conflict_rejected():
    a = {"climate": {"mean_temperature": {"value": 20, "temporal_basis": "campaign"}}}
    b = {"climate": {"mean_temperature": {"value": 25, "temporal_basis": "campaign"}}}
    with pytest.raises(ValueError, match="Conflit"):
        _merge_observations(a, b)


def test_soil_conflict_rejected():
    with pytest.raises(ValueError, match="Conflit"):
        _merge_observations(
            {"soil": {"soil_ph": 5}},
            {"soil": {"soil_ph": 6}},
        )


def test_single_observation_unchanged():
    data = {"climate": {"mean_temperature": {"value": 22, "temporal_basis": "campaign"}}}
    merged = _merge_observations({}, data)
    assert _get_observation(merged, "climate", "mean_temperature", "campaign") == data["climate"]["mean_temperature"]
