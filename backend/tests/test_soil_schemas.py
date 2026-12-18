import pytest
from pydantic import ValidationError

from app.schemas.soil import (
    SoilDataPoint,
    SoilDepth,
    SoilPropertiesResponse,
    SoilUncertaintyInterval,
    SoilValue,
)


def test_soil_value_accepts_numeric_measurement():
    value = SoilValue(
        type="float",
        unit="pH",
        value=6.4,
    )

    assert value.value == 6.4
    assert value.unit == "pH"


def test_soil_value_accepts_string_measurement():
    value = SoilValue(
        type="categorical",
        value="Sandy Clay Loam",
    )

    assert value.value == "Sandy Clay Loam"


def test_soil_depth():
    depth = SoilDepth(
        value="0-20",
        unit="cm",
    )

    assert depth.value == "0-20"


def test_soil_uncertainty_interval():
    uncertainty = SoilUncertaintyInterval(
        confidence_interval="90%",
        lower_bound=5.8,
        upper_bound=7.0,
    )

    assert uncertainty.lower_bound == 5.8
    assert uncertainty.upper_bound == 7.0


def test_complete_soil_data_point():
    point = SoilDataPoint(
        depth={"value": "0-20", "unit": "cm"},
        value={"type": "float", "unit": "pH", "value": 6.4},
        uncertainty=[
            {
                "confidence_interval": "90%",
                "lower_bound": 5.8,
                "upper_bound": 7.0,
            }
        ],
    )

    assert point.value.value == 6.4
    assert point.depth.value == "0-20"
    assert len(point.uncertainty) == 1


def test_soil_response():
    response = SoilPropertiesResponse(
        properties={
            "ph": [
                {
                    "depth": {"value": "0-20", "unit": "cm"},
                    "value": {"type": "float", "unit": "pH", "value": 6.4},
                }
            ]
        }
    )

    assert response.properties["ph"][0].value.value == 6.4


def test_missing_required_depth_is_rejected():
    with pytest.raises(ValidationError):
        SoilDataPoint(
            value={"type": "float", "value": 6.4},
        )
