from app.schemas.crop import (
    CropProfile,
    ProductionSystemProfile,
    SoilRequirements,
    NumericRequirement,
    NumericRange,
    CategoricalRequirement,
)
from app.services.agronomy.suitability_engine import (
    _evaluate_requirement_category,
    _aggregate_system_result,
)


def numeric_decision():
    return NumericRequirement(
        variable="soil_ph",
        unit="pH",
        preferred=NumericRange(minimum=5, maximum=7),
        evidence_status="documented",
    )


def category_result(requirements, observations):
    return _evaluate_requirement_category(
        "soil", requirements, {"soil": observations}
    )


def system_result(category):
    crop = CropProfile(
        id="test",
        name="Culture de test",
        profile_version="test",
        status="draft",
    )
    system = ProductionSystemProfile(
        id="test_system",
        name="Système de test",
    )
    return _aggregate_system_result(crop, system, [category])


def test_informative_unknown_does_not_block():
    requirements = SoilRequirements(
        numeric=[
            numeric_decision(),
            NumericRequirement(
                variable="organic_carbon",
                unit="%",
                role="informative",
                evidence_status="to_validate",
            ),
        ]
    )
    category = category_result(requirements, {"soil_ph": 6})
    result = system_result(category)

    assert category["class"] == "S1"
    assert category["informative_criteria"] == 1
    assert category["applicable_criteria"] == 1
    assert result["suitability_class"] == "S1"
    assert result["coverage"]["coverage_ratio"] == 1.0
    assert result["coverage"]["informative_criteria"] == 1
    assert len(category["factors"]) == 2


def test_decision_unknown_still_blocks():
    requirements = SoilRequirements(
        numeric=[
            numeric_decision(),
            NumericRequirement(
                variable="organic_carbon",
                unit="%",
                evidence_status="to_validate",
            ),
        ]
    )
    category = category_result(requirements, {"soil_ph": 6})
    result = system_result(category)

    assert category["class"] == "UNKNOWN"
    assert result["suitability_class"] == "UNKNOWN"
    assert result["coverage"]["coverage_ratio"] == 0.5


def test_informative_n_cannot_exclude():
    requirements = SoilRequirements(
        numeric=[numeric_decision()],
        categorical=[
            CategoricalRequirement(
                variable="test_indicator",
                unsuitable_values=["bad"],
                evidence_status="documented",
                elimination_validated=True,
                role="informative",
            )
        ],
    )
    category = category_result(
        requirements,
        {"soil_ph": 6, "test_indicator": "bad"},
    )
    result = system_result(category)

    assert category["factors"][1]["class"] == "N"
    assert category["class"] == "S1"
    assert result["suitability_class"] == "S1"
    assert result["observed_class"] == "S1"
    assert result["limiting_factors"] == []
    assert result["coverage"]["total_criteria"] == 1


def test_only_informative_cannot_produce_favorable_class():
    requirements = SoilRequirements(
        categorical=[
            CategoricalRequirement(
                variable="test_indicator",
                preferred_values=["good"],
                evidence_status="documented",
                role="informative",
            )
        ]
    )
    category = category_result(
        requirements, {"test_indicator": "good"}
    )
    result = system_result(category)

    assert category["class"] == "UNKNOWN"
    assert result["suitability_class"] == "UNKNOWN"
    assert result["coverage"]["total_criteria"] == 0
    assert result["coverage"]["coverage_ratio"] == 0.0
