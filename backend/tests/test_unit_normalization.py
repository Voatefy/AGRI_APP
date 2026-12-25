import pytest

from app.services.agronomy.suitability_engine import _normalize_unit


@pytest.mark.parametrize(
    "unit",
    [
        "C",
        "c",
        "°C",
        "degC",
        "deg C",
        "Celsius",
        "degree Celsius",
        "degrees Celsius",
    ],
)
def test_celsius_aliases(unit):
    assert _normalize_unit(unit) == _normalize_unit("°C")


def test_fahrenheit_is_not_celsius():
    assert _normalize_unit("F") != _normalize_unit("°C")


def test_degree_aliases():
    assert _normalize_unit("°") == _normalize_unit("degrees")
    assert _normalize_unit("degree") == _normalize_unit("degrees")
