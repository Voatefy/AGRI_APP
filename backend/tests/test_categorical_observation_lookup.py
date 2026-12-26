from app.schemas.crop import (
    CategoricalRequirement,
    SoilRequirements,
)
from app.services.agronomy.suitability_engine import (
    _evaluate_requirement_category,
)


def test_categorical_observation_is_retrieved():
    requirements = SoilRequirements(
        categorical=[
            CategoricalRequirement(
                variable="soil_drainage_class",
                preferred_values=["well_drained"],
                evidence_status="documented",
            )
        ]
    )

    result = _evaluate_requirement_category(
        "soil",
        requirements,
        {"soil": {"soil_drainage_class": "well_drained"}},
    )

    assert result["classified_criteria"] == 1
    assert result["factors"][0]["class"] == "S1"
    assert result["factors"][0]["value"] == "well_drained"


def test_missing_categorical_observation_remains_unknown():
    requirements = SoilRequirements(
        categorical=[
            CategoricalRequirement(
                variable="soil_drainage_class",
                preferred_values=["well_drained"],
                evidence_status="documented",
            )
        ]
    )

    result = _evaluate_requirement_category(
        "soil", requirements, {}
    )

    assert result["class"] == "UNKNOWN"
    assert result["unknown_criteria"] == 1
