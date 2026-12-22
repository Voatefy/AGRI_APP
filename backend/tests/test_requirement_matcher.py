import math

import pytest

from app.schemas.crop import NumericRange, NumericRequirement
from app.services.agronomy.requirement_matcher import (
    classify_numeric_value,
)


@pytest.fixture
def ph_requirement():
    return NumericRequirement(
        variable="ph",
        unit="pH",
        preferred=NumericRange(minimum=6.0, maximum=7.0),
        acceptable=NumericRange(minimum=5.0, maximum=8.0),
        marginal=NumericRange(minimum=4.0, maximum=9.0),
        unsuitable=[
            NumericRange(maximum=4.0, maximum_inclusive=False),
            NumericRange(minimum=9.0, minimum_inclusive=False),
        ],
        source_ids=["TEST_REFERENCE"],
    )


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (6.5, "S1"),
        (5.5, "S2"),
        (8.5, "S3"),
        (3.5, "N"),
        (9.5, "N"),
    ],
)
def test_numeric_classification(ph_requirement, value, expected):
    result = classify_numeric_value(value, ph_requirement)

    assert result["class"] == expected
    assert result["status"] == "classified"


def test_preferred_class_has_priority(ph_requirement):
    result = classify_numeric_value(6.5, ph_requirement)

    assert result["class"] == "S1"


def test_missing_value_returns_unknown(ph_requirement):
    result = classify_numeric_value(None, ph_requirement)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "missing_data"


@pytest.mark.parametrize("value", ["abc", "invalid"])
def test_invalid_numeric_value_returns_unknown(ph_requirement, value):
    result = classify_numeric_value(value, ph_requirement)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "invalid_data"


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_non_finite_value_returns_unknown(ph_requirement, value):
    result = classify_numeric_value(value, ph_requirement)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "invalid_data"


@pytest.mark.parametrize(
    "value",
    [
        10**400,
        "9" * 10000,
    ],
)
def test_excessive_numeric_values_return_unknown(ph_requirement, value):
    result = classify_numeric_value(value, ph_requirement)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "invalid_data"


def test_value_outside_all_defined_ranges_returns_unknown():
    requirement = NumericRequirement(
        variable="organic_carbon",
        unit="g/kg",
        preferred=NumericRange(minimum=10, maximum=20),
    )

    result = classify_numeric_value(5, requirement)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "outside_defined_ranges"


def test_multiple_alternative_ranges():
    requirement = NumericRequirement(
        variable="ph",
        unit="pH",
        preferred=[
            NumericRange(minimum=5.5, maximum=6.5),
            NumericRange(minimum=7.0, maximum=7.5),
        ],
    )

    assert classify_numeric_value(6.0, requirement)["class"] == "S1"
    assert classify_numeric_value(7.2, requirement)["class"] == "S1"
    assert classify_numeric_value(6.8, requirement)["class"] == "UNKNOWN"


def test_exclusive_boundaries():
    requirement = NumericRequirement(
        variable="ph",
        unit="pH",
        acceptable=NumericRange(
            minimum=5.0,
            maximum=7.0,
            minimum_inclusive=False,
            maximum_inclusive=False,
        ),
    )

    assert classify_numeric_value(5.0, requirement)["class"] == "UNKNOWN"
    assert classify_numeric_value(6.0, requirement)["class"] == "S2"
    assert classify_numeric_value(7.0, requirement)["class"] == "UNKNOWN"


def test_source_ids_are_returned(ph_requirement):
    result = classify_numeric_value(6.5, ph_requirement)

    assert result["source_ids"] == ["TEST_REFERENCE"]


@pytest.mark.parametrize("value", [True, False])
def test_boolean_value_is_rejected_as_invalid_numeric_data(
    ph_requirement,
    value,
):
    result = classify_numeric_value(value, ph_requirement)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "invalid_data"
    assert result["value"] is value
