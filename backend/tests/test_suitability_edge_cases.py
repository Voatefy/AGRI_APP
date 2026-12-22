import math

import pytest

from app.schemas.crop import NumericRange, NumericRequirement
from app.services.agronomy.suitability_engine import (
    _evaluate_numeric_requirement,
)


@pytest.mark.parametrize(
    "depth",
    [
        "nan-20",
        "0-nan",
        "inf-20",
        "-5-20",
        "20-20",
        "20-0",
        {"value": "inf-20"},
    ],
)
def test_non_finite_or_invalid_observation_depth_is_unknown(depth):
    requirement = NumericRequirement(
        variable="soil_ph",
        unit="pH",
        preferred=NumericRange(minimum=5, maximum=7),
        evidence_status="documented",
        depth_cm=NumericRange(minimum=0, maximum=20),
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {"value": 6, "unit": "pH", "depth": depth},
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "depth_mismatch"


@pytest.mark.parametrize("depth", [math.nan, math.inf, -math.inf])
def test_non_finite_numeric_depth_is_unknown(depth):
    requirement = NumericRequirement(
        variable="soil_ph",
        unit="pH",
        preferred=NumericRange(minimum=5, maximum=7),
        evidence_status="documented",
        depth_cm=NumericRange(minimum=0, maximum=20),
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {"value": 6, "unit": "pH", "depth": depth},
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "depth_mismatch"
