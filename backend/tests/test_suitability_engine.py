import pytest

from app.schemas.crop import (
    NumericRange,
    NumericRequirement,
    CategoricalRequirement,
)
from app.services.agronomy.suitability_engine import (
    _evaluate_numeric_requirement,
    _evaluate_categorical_requirement,
    evaluate_production_system,
)


def test_numeric_requirement_documented_and_in_preferred_range():
    requirement = NumericRequirement(
        variable="soil_ph",
        unit="pH",
        preferred=NumericRange(minimum=5.5, maximum=6.5),
        evidence_status="documented",
        source_ids=["TEST_SOURCE"],
    )

    result = _evaluate_numeric_requirement(
        requirement,
        6.0,
    )

    assert result["class"] == "S1"
    assert result["status"] == "classified"
    assert result["source_ids"] == ["TEST_SOURCE"]


def test_numeric_requirement_pending_validation_is_not_classified():
    requirement = NumericRequirement(
        variable="organic_carbon",
        unit="g/kg",
        preferred=NumericRange(minimum=10, maximum=20),
        evidence_status="to_validate",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        15,
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "pending_validation"


def test_numeric_requirement_missing_observation():
    requirement = NumericRequirement(
        variable="soil_ph",
        unit="pH",
        preferred=NumericRange(minimum=5.5, maximum=6.5),
        evidence_status="documented",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        None,
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "missing_data"


def test_numeric_requirement_rejects_incompatible_unit():
    requirement = NumericRequirement(
        variable="soil_ph",
        unit="pH",
        preferred=NumericRange(minimum=5.5, maximum=6.5),
        evidence_status="documented",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {
            "value": 6.0,
            "unit": "g/kg",
        },
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "unit_mismatch"


def test_categorical_requirement_preferred_value():
    requirement = CategoricalRequirement(
        variable="soil_drainage_class",
        preferred_values=["well_drained"],
        unsuitable_values=["poorly_drained"],
        evidence_status="documented",
    )

    result = _evaluate_categorical_requirement(
        requirement,
        " WELL_DRAINED ",
    )

    assert result["class"] == "S1"
    assert result["status"] == "classified"


def test_categorical_requirement_unsuitable_value():
    requirement = CategoricalRequirement(
        variable="soil_drainage_class",
        preferred_values=["well_drained"],
        unsuitable_values=["poorly_drained"],
        evidence_status="documented",
    )

    result = _evaluate_categorical_requirement(
        requirement,
        "poorly_drained",
    )

    assert result["class"] == "N"
    assert result["status"] == "classified"


def test_categorical_requirement_unknown_value_is_not_automatically_N():
    requirement = CategoricalRequirement(
        variable="soil_drainage_class",
        preferred_values=["well_drained"],
        unsuitable_values=["poorly_drained"],
        evidence_status="documented",
    )

    result = _evaluate_categorical_requirement(
        requirement,
        "unknown_drainage",
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "unrecognized_value"


def test_maize_system_uses_limiting_factor():
    result = evaluate_production_system(
        crop_id="maize",
        system_id="maize_rainfed",
        observations={
            "soil": {
                "soil_ph": {
                    "value": 4.0,
                    "unit": "pH",
                    "depth": "0-20",
                },
                "effective_soil_depth": 60,
                "soil_drainage_class": "well_drained",
            },
            "climate": {
                "mean_temperature": 25,
                "annual_rainfall": 900,
            },
        },
    )

    assert result["suitability_class"] == "N"
    assert result["evaluation_status"] == "partial"
    assert result["is_provisional"] is True

    limiting_variables = {
        factor["variable"]
        for factor in result["limiting_factors"]
    }

    assert "soil_ph" in limiting_variables


def test_rice_systems_are_evaluated_separately():
    result = evaluate_production_system(
        crop_id="rice",
        system_id="rice_irrigated_lowland",
        observations={},
    )

    assert result["production_system_id"] == "rice_irrigated_lowland"
    assert result["suitability_class"] == "UNKNOWN"
    assert result["evaluation_status"] == "not_evaluable"


def test_missing_observations_do_not_produce_favorable_class():
    result = evaluate_production_system(
        crop_id="cassava",
        system_id="cassava_rainfed",
        observations={},
    )

    assert result["suitability_class"] == "UNKNOWN"
    assert result["coverage"]["classified_criteria"] == 0
    assert result["coverage"]["unknown_criteria"] > 0