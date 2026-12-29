import pytest

from app.services.agronomy.crop_catalog import list_crop_profiles
from app.services.agronomy.suitability_engine import (
    _evaluate_numeric_requirement,
)


def find_soil_ph(obj):
    if getattr(obj, "variable", None) == "soil_ph":
        return obj
    if hasattr(type(obj), "model_fields"):
        children = (
            getattr(obj, field)
            for field in type(obj).model_fields
        )
    elif isinstance(obj, dict):
        children = obj.values()
    elif isinstance(obj, (list, tuple)):
        children = obj
    else:
        return None

    for child in children:
        result = find_soil_ph(child)
        if result is not None:
            return result
    return None


@pytest.mark.parametrize(
    ("ph", "expected_status"),
    [
        (None, "missing_data"),
        (6.0, "pending_validation"),
        (4.0, "pending_validation"),
    ],
)
def test_maize_rainfed_ph_pending_validation(ph, expected_status):
    maize = next(
        crop for crop in list_crop_profiles()
        if crop.id == "maize"
    )
    system = next(
        system for system in maize.production_systems
        if system.id == "maize_rainfed"
    )
    requirement = find_soil_ph(system)
    assert requirement is not None
    assert requirement.evidence_status == "to_validate"

    observation = None if ph is None else {
        "value": ph,
        "unit": requirement.unit,
        "depth_cm": {"min": 0, "max": 20},
    }

    result = _evaluate_numeric_requirement(requirement, observation)

    assert result["class"] == "UNKNOWN"
    assert result["status"] == expected_status
    assert result["value"] == ph
    if ph is None:
        assert "absente" in result["message"]
    else:
        assert "disponible" in result["message"]
