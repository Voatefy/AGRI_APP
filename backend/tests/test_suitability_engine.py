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


def test_maize_unvalidated_ph_is_not_classified():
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

    assert result["suitability_class"] == "UNKNOWN"
    assert result["observed_class"] == "UNKNOWN"
    assert result["classification_basis"] == "no_classified_criteria"
    assert result["evaluation_status"] == "not_evaluable"
    assert result["is_provisional"] is True

    assert result["coverage"]["classified_criteria"] == 0
    assert result["limiting_factors"] == []
    assert result["unvalidated_n_factors"] == []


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


def test_unvalidated_unsuitable_factor_does_not_exclude(monkeypatch):
    from app.services.agronomy import suitability_engine
    from app.services.agronomy.crop_catalog import get_crop_profile

    # Copie isolée du profil : aucun fichier agronomique n'est modifié.
    test_crop = get_crop_profile("maize").model_copy(deep=True)
    system = next(
        item for item in test_crop.production_systems
        if item.id == "maize_rainfed"
    )

    soil_ph = next(
        requirement
        for requirement in system.requirements.soil.numeric
        if requirement.variable == "soil_ph"
    )

    # Le seuil est documenté, mais son caractère éliminatoire
    # n'a pas été validé.
    soil_ph.evidence_status = "documented"
    soil_ph.elimination_validated = False

    monkeypatch.setattr(
        suitability_engine,
        "get_crop_profile",
        lambda crop_id: test_crop,
    )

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

    assert result["suitability_class"] == "UNKNOWN"
    assert result["observed_class"] == "N"
    assert result["classification_basis"] == "unvalidated_unsuitable_factor"
    assert result["evaluation_status"] == "partial"
    assert result["is_provisional"] is True

    assert result["limiting_factors"] == []
    assert any(
        factor["variable"] == "soil_ph"
        and factor["class"] == "N"
        for factor in result["unvalidated_n_factors"]
    )


def test_category_with_one_favorable_and_many_unknown_criteria_is_unknown(
    monkeypatch,
):
    from types import SimpleNamespace

    from app.services.agronomy import suitability_engine

    requirements = SimpleNamespace(
        numeric=[
            SimpleNamespace(elimination_validated=False, variable="soil_ph"),
            SimpleNamespace(elimination_validated=False, variable="organic_carbon"),
            SimpleNamespace(elimination_validated=False, variable="extractable_phosphorus"),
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
            SimpleNamespace(elimination_validated=True, variable="soil_ph"),
            SimpleNamespace(elimination_validated=True, variable="organic_carbon"),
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


def test_category_with_unvalidated_unsuitable_factor_is_unknown(
    monkeypatch,
):
    from types import SimpleNamespace

    from app.services.agronomy import suitability_engine

    requirements = SimpleNamespace(
        numeric=[
            SimpleNamespace(elimination_validated=False, variable="soil_ph"),
            SimpleNamespace(elimination_validated=False, variable="organic_carbon"),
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

    assert result["class"] == "UNKNOWN"
    assert result["evaluation_status"] == "partial"
    assert result["classification_basis"] == "unvalidated_unsuitable_factor"
    assert result["unknown_criteria"] == 1


def test_numeric_requirement_to_validate_without_observation_is_missing_data():
    requirement = NumericRequirement(
        variable="organic_carbon",
        unit="g/kg",
        preferred=NumericRange(minimum=10, maximum=20),
        evidence_status="to_validate",
    )

    result = _evaluate_numeric_requirement(requirement, None)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "missing_data"
    assert result["observation_available"] is False


def test_categorical_requirement_to_validate_without_observation_is_missing_data():
    requirement = CategoricalRequirement(
        variable="irrigation_water_availability",
        preferred_values=["available_all_season"],
        evidence_status="to_validate",
    )

    result = _evaluate_categorical_requirement(requirement, None)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == "missing_data"
    assert result["observation_available"] is False