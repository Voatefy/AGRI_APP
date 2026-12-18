from app.schemas.crop import (
    CropProfile,
    NumericRange,
    NumericRequirement,
    CategoricalRequirement,
    ProductionSystemProfile,
)
from app.services.agronomy.suitability_engine import (
    _evaluate_numeric_requirement,
    _evaluate_categorical_requirement,
    _aggregate_system_result,
)


def make_numeric_requirement():
    return NumericRequirement(
        variable="soil_ph",
        unit="pH",
        preferred=NumericRange(minimum=5.0, maximum=7.0),
        evidence_status="documented",
        depth_cm=NumericRange(minimum=0, maximum=20),
    )


def make_categorical_requirement():
    return CategoricalRequirement(
        variable="texture_class",
        preferred_values=["loam"],
        evidence_status="documented",
        depth_cm=NumericRange(minimum=0, maximum=20),
    )


def test_numeric_requirement_accepts_matching_depth():
    result = _evaluate_numeric_requirement(
        make_numeric_requirement(),
        {"value": 6.2, "unit": "pH", "depth": "0-20"},
    )

    assert result["class"] == "S1"
    assert result["status"] == "classified"


def test_numeric_requirement_rejects_different_depth():
    result = _evaluate_numeric_requirement(
        make_numeric_requirement(),
        {"value": 6.2, "unit": "pH", "depth": "0-50"},
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "depth_mismatch"


def test_numeric_requirement_rejects_missing_depth():
    result = _evaluate_numeric_requirement(
        make_numeric_requirement(),
        {"value": 6.2, "unit": "pH"},
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "depth_mismatch"


def test_categorical_requirement_checks_depth_too():
    result = _evaluate_categorical_requirement(
        make_categorical_requirement(),
        {"value": "loam", "depth": "20-50"},
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "depth_mismatch"


def test_requirement_without_depth_constraint_remains_compatible():
    requirement = NumericRequirement(
        variable="mean_temperature",
        unit="°C",
        preferred=NumericRange(minimum=20, maximum=30),
        evidence_status="documented",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {"value": 25, "unit": "°C", "depth": "0-20"},
    )

    assert result["class"] == "S1"
    assert result["status"] == "classified"


def test_s1_result_has_no_limiting_factors():
    crop = CropProfile(
        id="test_crop",
        name="Culture test",
        status="validated",
    )
    system = ProductionSystemProfile(
        id="test_system",
        name="Système test",
    )

    result = _aggregate_system_result(
        crop,
        system,
        [
            {
                "category": "soil",
                "factors": [
                    {
                        "variable": "soil_ph",
                        "class": "S1",
                        "status": "classified",
                    }
                ],
            }
        ],
    )

    assert result["suitability_class"] == "S1"
    assert result["limiting_factors"] == []
