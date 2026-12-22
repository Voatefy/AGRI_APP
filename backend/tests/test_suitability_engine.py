import math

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

def test_partial_favorable_observation_does_not_produce_global_s1():
    result = evaluate_production_system(
        crop_id="sweet_potato",
        system_id="sweet_potato_rainfed",
        observations={
            "soil": {
                "soil_ph": {
                    "value": 6.0,
                    "unit": "pH",
                    "depth": "0-20",
                },
            },
        },
    )

    assert result["evaluation_status"] == "partial"
    assert result["suitability_class"] == "UNKNOWN"
    assert result["observed_class"] == "S1"
    assert result["classification_basis"] == "insufficient_data"
    assert result["is_provisional"] is True
    assert result["coverage"]["classified_criteria"] == 1
    assert result["coverage"]["unknown_criteria"] > 0
    assert result["limiting_factors"] == []


def test_known_unsuitable_factor_remains_n_with_missing_data():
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
            },
        },
    )

    assert result["suitability_class"] == "N"
    assert result["observed_class"] == "N"
    assert result["classification_basis"] == "known_unsuitable_factor"
    assert result["evaluation_status"] == "partial"
    assert result["is_provisional"] is True
    assert any(
        factor["class"] == "N"
        for factor in result["limiting_factors"]
    )


def test_category_with_one_favorable_and_many_unknown_criteria_is_unknown(
    monkeypatch,
):
    from types import SimpleNamespace

    from app.services.agronomy import suitability_engine

    requirements = SimpleNamespace(
        numeric=[
            SimpleNamespace(variable="soil_ph"),
            SimpleNamespace(variable="organic_carbon"),
            SimpleNamespace(variable="extractable_phosphorus"),
        ],
        categorical=[],
    )

    results = [
        {
            "variable": "soil_ph",
            "value": 6.4,
            "unit": "pH",
            "class": "S1",
            "status": "classified",
        },
        {
            "variable": "organic_carbon",
            "value": None,
            "unit": "g/kg",
            "class": "UNKNOWN",
            "status": "missing_data",
        },
        {
            "variable": "extractable_phosphorus",
            "value": None,
            "unit": "ppm",
            "class": "UNKNOWN",
            "status": "pending_validation",
        },
    ]

    monkeypatch.setattr(
        suitability_engine,
        "_get_observation",
        lambda *args: None,
    )

    monkeypatch.setattr(
        suitability_engine,
        "_evaluate_numeric_requirement",
        lambda requirement, observation: results.pop(0),
    )

    result = suitability_engine._evaluate_requirement_category(
        "soil",
        requirements,
        {},
    )

    assert result["class"] == "UNKNOWN"
    assert result["evaluation_status"] == "partial"
    assert result["classification_basis"] == "insufficient_data"
    assert result["total_criteria"] == 3
    assert result["classified_criteria"] == 1
    assert result["unknown_criteria"] == 2
    assert result["coverage_ratio"] == 0.3333


def test_category_with_known_unsuitable_factor_remains_n_when_data_missing(
    monkeypatch,
):
    from types import SimpleNamespace

    from app.services.agronomy import suitability_engine

    requirements = SimpleNamespace(
        numeric=[
            SimpleNamespace(variable="soil_ph"),
            SimpleNamespace(variable="organic_carbon"),
        ],
        categorical=[],
    )

    results = [
        {
            "variable": "soil_ph",
            "value": 3.0,
            "unit": "pH",
            "class": "N",
            "status": "classified",
        },
        {
            "variable": "organic_carbon",
            "value": None,
            "unit": "g/kg",
            "class": "UNKNOWN",
            "status": "missing_data",
        },
    ]

    monkeypatch.setattr(
        suitability_engine,
        "_get_observation",
        lambda *args: None,
    )

    monkeypatch.setattr(
        suitability_engine,
        "_evaluate_numeric_requirement",
        lambda requirement, observation: results.pop(0),
    )

    result = suitability_engine._evaluate_requirement_category(
        "soil",
        requirements,
        {},
    )

    assert result["class"] == "N"
    assert result["evaluation_status"] == "partial"
    assert result["classification_basis"] == "known_unsuitable_factor"
    assert result["unknown_criteria"] == 1


def test_empty_category_is_marked_not_configured():
    from types import SimpleNamespace

    from app.services.agronomy.suitability_engine import (
        _evaluate_requirement_category,
    )

    requirements = SimpleNamespace(
        numeric=[],
        categorical=[],
    )

    result = _evaluate_requirement_category(
        "terrain",
        requirements,
        {},
    )

    assert result["class"] == "UNKNOWN"
    assert result["evaluation_status"] == "not_configured"
    assert result["classification_basis"] == "no_requirements"
    assert result["total_criteria"] == 0
    assert result["coverage_ratio"] == 0.0


def test_rank_production_systems_flattens_crop_evaluations():
    from app.services.agronomy.suitability_engine import (
        rank_production_systems,
    )

    evaluations = [
        {
            "crop_id": "maize",
            "crop_name": "Maïs",
            "systems": [
                {
                    "production_system_id": "maize_rainfed",
                    "suitability_class": "UNKNOWN",
                    "coverage": {"coverage_ratio": 0.5},
                },
                {
                    "production_system_id": "maize_irrigated",
                    "suitability_class": "S2",
                    "coverage": {"coverage_ratio": 0.7},
                },
            ],
        },
        {
            "crop_id": "beans",
            "crop_name": "Haricot commun",
            "systems": [
                {
                    "production_system_id": "beans_rainfed",
                    "suitability_class": "S1",
                    "coverage": {"coverage_ratio": 0.4},
                },
            ],
        },
    ]

    ranked = rank_production_systems(evaluations)

    assert len(ranked) == 3

    assert [
        item["production_system_id"]
        for item in ranked
    ] == [
        "beans_rainfed",
        "maize_irrigated",
        "maize_rainfed",
    ]


def test_numeric_requirement_accepts_equivalent_degree_unit():
    requirement = NumericRequirement(
        variable="slope_angle",
        unit="degrees",
        preferred=NumericRange(minimum=0, maximum=5),
        evidence_status="documented",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {
            "value": 0.8,
            "unit": "°",
            "source": "iSDAsoil",
        },
    )

    assert result["class"] == "S1"
    assert result["status"] == "classified"
    assert result["observation_metadata"]["unit"] == "°"


def test_numeric_ph_requirement_accepts_missing_observation_unit():
    requirement = NumericRequirement(
        variable="soil_ph",
        unit="pH",
        preferred=NumericRange(minimum=5.5, maximum=6.5),
        evidence_status="documented",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {"value": 6.0, "unit": None, "depth": "0-20"},
    )

    assert result["class"] == "S1"
    assert result["status"] == "classified"


def test_numeric_requirement_without_unit_accepts_missing_observation_unit():
    requirement = NumericRequirement(
        variable="unitless_indicator",
        unit="",
        preferred=NumericRange(minimum=1, maximum=2),
        evidence_status="documented",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {"value": 1.5, "unit": None},
    )

    assert result["class"] == "S1"
    assert result["status"] == "classified"


def test_numeric_requirement_with_unit_rejects_missing_observation_unit():
    requirement = NumericRequirement(
        variable="slope_angle",
        unit="degrees",
        preferred=NumericRange(minimum=0, maximum=5),
        evidence_status="documented",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {"value": 0.8, "unit": None},
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "unit_missing"


def test_numeric_requirement_still_rejects_incompatible_unit():
    requirement = NumericRequirement(
        variable="slope_angle",
        unit="degrees",
        preferred=NumericRange(minimum=0, maximum=5),
        evidence_status="documented",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {
            "value": 0.8,
            "unit": "g/kg",
        },
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "unit_mismatch"


@pytest.mark.parametrize("observed_unit", [12, True, [], {}])
def test_numeric_requirement_rejects_unexpected_observed_unit_type(
    observed_unit,
):
    requirement = NumericRequirement(
        variable="slope_angle",
        unit="degrees",
        preferred=NumericRange(minimum=0, maximum=5),
        evidence_status="documented",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {"value": 0.8, "unit": observed_unit},
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "unit_mismatch"



# VOLIKO_TEMPORAL_COMPATIBILITY_TESTS

def test_numeric_requirement_rejects_annual_climatology_for_campaign():
    requirement = NumericRequirement(
        variable="mean_temperature",
        unit="C",
        preferred=NumericRange(minimum=20, maximum=30),
        evidence_status="documented",
        temporal_basis="campaign",
    )

    observation = {
        "value": 25,
        "unit": "C",
        "temporal_basis": "annual_climatology",
        "source": "NASA POWER",
    }

    result = _evaluate_numeric_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "temporal_mismatch"
    assert result["value"] == 25
    assert result["observation_metadata"]["temporal_basis"] == "annual_climatology"


def test_numeric_requirement_rejects_climatology_for_annual_total():
    requirement = NumericRequirement(
        variable="annual_rainfall",
        unit="mm/year",
        preferred=NumericRange(minimum=800, maximum=1500),
        evidence_status="documented",
        temporal_basis="annual_total",
    )

    observation = {
        "value": 1200,
        "unit": "mm/year",
        "temporal_basis": "annual_climatology",
    }

    result = _evaluate_numeric_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "temporal_mismatch"
    assert result["value"] == 1200


def test_numeric_requirement_rejects_observation_without_temporal_basis():
    requirement = NumericRequirement(
        variable="mean_temperature",
        unit="C",
        preferred=NumericRange(minimum=20, maximum=30),
        evidence_status="documented",
        temporal_basis="campaign",
    )

    observation = {
        "value": 25,
        "unit": "C",
        "source": "Source de test",
    }

    result = _evaluate_numeric_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "temporal_basis_missing"
    assert result["value"] == 25


def test_numeric_requirement_accepts_matching_temporal_basis():
    requirement = NumericRequirement(
        variable="mean_temperature",
        unit="C",
        preferred=NumericRange(minimum=20, maximum=30),
        evidence_status="documented",
        temporal_basis="campaign",
    )

    observation = {
        "value": 25,
        "unit": "C",
        "temporal_basis": "campaign",
    }

    result = _evaluate_numeric_requirement(requirement, observation)

    assert result["class"] == "S1"
    assert result["status"] == "classified"


def test_categorical_requirement_rejects_temporal_mismatch():
    requirement = CategoricalRequirement(
        variable="rainfall_regime",
        preferred_values=["regular"],
        unsuitable_values=["irregular"],
        evidence_status="documented",
        temporal_basis="growing_season",
    )

    observation = {
        "value": "regular",
        "temporal_basis": "annual_climatology",
        "source": "Source de test",
    }

    result = _evaluate_categorical_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "temporal_mismatch"
    assert result["value"] == "regular"
    assert (
        result["observation_metadata"]["temporal_basis"]
        == "annual_climatology"
    )


def test_categorical_requirement_accepts_matching_temporal_basis():
    requirement = CategoricalRequirement(
        variable="rainfall_regime",
        preferred_values=["regular"],
        unsuitable_values=["irregular"],
        evidence_status="documented",
        temporal_basis="growing_season",
    )

    observation = {
        "value": "regular",
        "temporal_basis": "growing_season",
    }

    result = _evaluate_categorical_requirement(requirement, observation)

    assert result["class"] == "S1"
    assert result["status"] == "classified"


def test_categorical_requirement_pending_validation_is_not_classified():
    requirement = CategoricalRequirement(
        variable="soil_drainage_class",
        preferred_values=["well_drained"],
        unsuitable_values=["poorly_drained"],
        evidence_status="to_validate",
    )

    result = _evaluate_categorical_requirement(
        requirement,
        "well_drained",
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "pending_validation"
    assert result["evidence_status"] == "to_validate"
    assert result["observation_available"] is True


def test_not_applicable_criteria_are_excluded_from_coverage():
    from types import SimpleNamespace

    from app.services.agronomy.suitability_engine import (
        _evaluate_requirement_category,
    )

    requirements = SimpleNamespace(
        numeric=[
            NumericRequirement(
                variable="soil_ph",
                unit="pH",
                preferred=NumericRange(minimum=5.5, maximum=6.5),
                evidence_status="documented",
            ),
            NumericRequirement(
                variable="organic_carbon",
                unit="g/kg",
                evidence_status="not_applicable",
            ),
        ],
        categorical=[
            CategoricalRequirement(
                variable="soil_drainage_class",
                evidence_status="not_applicable",
            ),
        ],
    )

    result = _evaluate_requirement_category(
        "soil",
        requirements,
        {
            "soil": {
                "soil_ph": {
                    "value": 6.0,
                    "unit": "pH",
                },
            },
        },
    )

    assert result["class"] == "S1"
    assert result["evaluation_status"] == "complete"
    assert result["classification_basis"] == "complete_assessment"

    assert result["total_criteria"] == 3
    assert result["applicable_criteria"] == 1
    assert result["classified_criteria"] == 1
    assert result["unknown_criteria"] == 0
    assert result["not_applicable_criteria"] == 2
    assert result["coverage_ratio"] == 1.0

def test_temperature_unit_accepts_c_when_requirement_uses_celsius():
    requirement = NumericRequirement(
        variable="mean_temperature",
        unit="°C",
        preferred=NumericRange(minimum=20, maximum=30),
        evidence_status="documented",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {"value": 25, "unit": "C"},
    )

    assert result["class"] == "S1"
    assert result["status"] == "classified"
    assert result["observation_metadata"]["unit"] == "C"


def test_temperature_unit_accepts_celsius_symbol_when_requirement_uses_c():
    requirement = NumericRequirement(
        variable="mean_temperature",
        unit="C",
        preferred=NumericRange(minimum=20, maximum=30),
        evidence_status="documented",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {"value": 25, "unit": "°C"},
    )

    assert result["class"] == "S1"
    assert result["status"] == "classified"
    assert result["observation_metadata"]["unit"] == "°C"


def test_temperature_unit_still_rejects_fahrenheit():
    requirement = NumericRequirement(
        variable="mean_temperature",
        unit="°C",
        preferred=NumericRange(minimum=20, maximum=30),
        evidence_status="documented",
    )

    result = _evaluate_numeric_requirement(
        requirement,
        {"value": 25, "unit": "°F"},
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "unit_mismatch"


# VOLIKO_OBSERVATION_METADATA_RETENTION_TESTS

def test_numeric_depth_mismatch_preserves_observation_metadata(monkeypatch):
    import app.services.agronomy.suitability_engine as engine

    monkeypatch.setattr(
        engine,
        "_check_depth_compatibility",
        lambda requirement, metadata: "Profondeur incompatible.",
    )

    requirement = NumericRequirement(
        variable="organic_carbon",
        unit="g/kg",
        preferred=NumericRange(minimum=1, maximum=10),
        evidence_status="documented",
    )
    observation = {
        "value": 5,
        "unit": "g/kg",
        "depth": "0-50",
        "source": "iSDAsoil",
    }

    result = _evaluate_numeric_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "depth_mismatch"
    assert result["observation_metadata"]["depth"] == "0-50"
    assert result["observation_metadata"]["source"] == "iSDAsoil"


def test_numeric_unit_mismatch_preserves_observation_metadata():
    requirement = NumericRequirement(
        variable="organic_carbon",
        unit="g/kg",
        preferred=NumericRange(minimum=1, maximum=10),
        evidence_status="documented",
    )
    observation = {
        "value": 5,
        "unit": "mg/kg",
        "source": "iSDAsoil",
        "depth": "0-20",
    }

    result = _evaluate_numeric_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "unit_mismatch"
    assert result["observation_metadata"]["source"] == "iSDAsoil"
    assert result["observation_metadata"]["depth"] == "0-20"


def test_categorical_depth_mismatch_preserves_observation_metadata(monkeypatch):
    import app.services.agronomy.suitability_engine as engine

    monkeypatch.setattr(
        engine,
        "_check_depth_compatibility",
        lambda requirement, metadata: "Profondeur incompatible.",
    )

    requirement = CategoricalRequirement(
        variable="soil_drainage_class",
        preferred_values=["well_drained"],
        evidence_status="documented",
    )
    observation = {
        "value": "well_drained",
        "depth": "0-50",
        "source": "observation_agriculteur",
    }

    result = _evaluate_categorical_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "depth_mismatch"
    assert result["observation_metadata"]["depth"] == "0-50"
    assert result["observation_metadata"]["source"] == "observation_agriculteur"


def test_categorical_unrecognized_value_preserves_observation_metadata():
    requirement = CategoricalRequirement(
        variable="soil_drainage_class",
        preferred_values=["well_drained"],
        unsuitable_values=["poorly_drained"],
        evidence_status="documented",
    )
    observation = {
        "value": "unknown_drainage",
        "source": "observation_agriculteur",
        "method": "observation_directe",
    }

    result = _evaluate_categorical_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "unrecognized_value"
    assert result["observation_metadata"]["source"] == "observation_agriculteur"
    assert result["observation_metadata"]["method"] == "observation_directe"

# VOLIKO_INCOMPLETE_OBSERVATION_METADATA_TESTS

# VOLIKO_INCOMPLETE_OBSERVATION_METADATA_TESTS

def test_numeric_insufficient_profile_preserves_observed_value_and_metadata():
    requirement = NumericRequirement(
        variable="organic_carbon",
        unit="g/kg",
        evidence_status="documented",
    )
    observation = {
        "value": 5.2,
        "unit": "g/kg",
        "depth": "0-20",
        "source": "iSDAsoil",
        "method": "estimation",
    }

    result = _evaluate_numeric_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "insufficient_profile"
    assert result["value"] == 5.2
    assert result["unit"] == "g/kg"
    assert result["observation_available"] is True
    assert result["data_status"] == "available"
    assert result["observation_metadata"]["depth"] == "0-20"
    assert result["observation_metadata"]["source"] == "iSDAsoil"
    assert result["observation_metadata"]["method"] == "estimation"


def test_numeric_missing_value_preserves_available_metadata():
    requirement = NumericRequirement(
        variable="organic_carbon",
        unit="g/kg",
        preferred=NumericRange(minimum=1, maximum=10),
        evidence_status="documented",
    )
    observation = {
        "value": None,
        "unit": "g/kg",
        "depth": "0-20",
        "source": "iSDAsoil",
        "method": "estimation",
    }

    result = _evaluate_numeric_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "missing_data"
    assert result["value"] is None
    assert result["unit"] == "g/kg"
    assert result["observation_available"] is False
    assert result["data_status"] == "missing"
    assert result["observation_metadata"]["depth"] == "0-20"
    assert result["observation_metadata"]["source"] == "iSDAsoil"
    assert result["observation_metadata"]["method"] == "estimation"


def test_categorical_insufficient_profile_preserves_observed_value_and_metadata():
    requirement = CategoricalRequirement(
        variable="soil_drainage_class",
        evidence_status="documented",
    )
    observation = {
        "value": "well_drained",
        "source": "observation_agriculteur",
        "method": "observation_directe",
    }

    result = _evaluate_categorical_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "insufficient_profile"
    assert result["value"] == "well_drained"
    assert result["observation_available"] is True
    assert result["data_status"] == "available"
    assert result["observation_metadata"]["source"] == "observation_agriculteur"
    assert result["observation_metadata"]["method"] == "observation_directe"


def test_categorical_missing_value_preserves_available_metadata():
    requirement = CategoricalRequirement(
        variable="soil_drainage_class",
        preferred_values=["well_drained"],
        evidence_status="documented",
    )
    observation = {
        "value": None,
        "source": "observation_agriculteur",
        "method": "observation_directe",
    }

    result = _evaluate_categorical_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "missing_data"
    assert result["value"] is None
    assert result["observation_available"] is False
    assert result["data_status"] == "missing"
    assert result["observation_metadata"]["source"] == "observation_agriculteur"
    assert result["observation_metadata"]["method"] == "observation_directe"


@pytest.mark.parametrize(
    "value",
    ["abc", True, math.nan, math.inf, -math.inf],
)
def test_numeric_invalid_observation_preserves_availability_and_metadata(
    value,
):
    requirement = NumericRequirement(
        variable="soil_ph",
        unit="pH",
        preferred=NumericRange(minimum=5.0, maximum=7.0),
        evidence_status="documented",
        source_ids=["TEST_SOURCE"],
    )

    observation = {
        "value": value,
        "unit": "pH",
        "source": "iSDAsoil",
        "depth": "0-20",
        "method": "estimation",
    }

    result = _evaluate_numeric_requirement(
        requirement,
        observation,
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "invalid_data"
    assert result["observation_available"] is True
    assert result["data_status"] == "available"
    assert result["observation_metadata"]["source"] == "iSDAsoil"
    assert result["observation_metadata"]["depth"] == "0-20"
    assert result["observation_metadata"]["method"] == "estimation"


def test_numeric_outside_ranges_preserves_availability_and_metadata():
    requirement = NumericRequirement(
        variable="soil_ph",
        unit="pH",
        preferred=NumericRange(minimum=5.0, maximum=7.0),
        evidence_status="documented",
        source_ids=["TEST_SOURCE"],
    )

    observation = {
        "value": 3.0,
        "unit": "pH",
        "source": "iSDAsoil",
        "depth": "0-20",
        "method": "estimation",
    }

    result = _evaluate_numeric_requirement(
        requirement,
        observation,
    )

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "outside_defined_ranges"
    assert result["observation_available"] is True
    assert result["data_status"] == "available"
    assert result["observation_metadata"]["source"] == "iSDAsoil"
