import json

import pytest

from app.schemas.crop import AgronomicReference
from app.services.agronomy.crop_catalog import (
    CROPS_DIR,
    CropCatalogError,
    CropNotFoundError,
    ProductionSystemNotFoundError,
    get_crop_profile,
    get_production_system,
    list_crop_profiles,
)


REFERENCES_PATH = CROPS_DIR.parent / "references.json"


def test_catalog_loads_profiles():
    profiles = list_crop_profiles()

    assert len(profiles) >= 6
    assert all(profile.id for profile in profiles)


def test_crop_ids_are_unique():
    profiles = list_crop_profiles()
    ids = [profile.id for profile in profiles]

    assert len(ids) == len(set(ids))


def test_production_system_ids_are_unique_within_each_crop():
    profiles = list_crop_profiles()

    for profile in profiles:
        ids = [system.id for system in profile.production_systems]
        assert len(ids) == len(set(ids)), (
            f"Identifiants de systèmes dupliqués dans {profile.id}"
        )


def test_active_catalog_counts():
    profiles = list_crop_profiles()
    systems = [
        system
        for profile in profiles
        for system in profile.production_systems
    ]

    assert len(profiles) == 17
    assert len(systems) == 20
    assert sum(system.recommendation_eligible for system in systems) == 19
    assert all(profile.status == "draft" for profile in profiles)


@pytest.mark.parametrize(
    "crop_id",
    ["rice", "maize", "cassava", "beans", "groundnut", "sweet_potato"],
)
def test_initial_crop_profiles_exist(crop_id):
    profile = get_crop_profile(crop_id)

    assert profile.id == crop_id
    assert profile.production_systems


def test_unknown_crop_raises_error():
    with pytest.raises(CropNotFoundError):
        get_crop_profile("crop_that_does_not_exist")


def test_production_system_belongs_to_crop():
    rice = get_crop_profile("rice")

    system = get_production_system(
        "rice",
        rice.production_systems[0].id,
    )

    assert system.id == rice.production_systems[0].id


def test_unknown_production_system_raises_error():
    with pytest.raises(ProductionSystemNotFoundError):
        get_production_system("rice", "unknown_system")


def test_all_references_are_valid_and_unique():
    with REFERENCES_PATH.open(encoding="utf-8") as file:
        data = json.load(file)

    references = [
        AgronomicReference.model_validate(item)
        for item in data
    ]

    ids = [reference.id for reference in references]

    assert ids
    assert len(ids) == len(set(ids))


def test_numeric_catalog_units_are_declared_consistently():
    pH_requirement_count = 0

    for profile in list_crop_profiles():
        for system in profile.production_systems:
            requirements = system.requirements

            for category in (
                requirements.soil,
                requirements.water,
                requirements.climate,
                requirements.terrain,
            ):
                for requirement in category.numeric:
                    assert isinstance(requirement.unit, str)
                    assert requirement.unit.strip()

                    if requirement.variable in {
                        "soil_ph",
                        "flooded_soil_ph",
                    }:
                        pH_requirement_count += 1
                        assert requirement.unit.casefold() == "ph"

    assert pH_requirement_count == 17


def test_all_crop_reference_ids_exist():
    with REFERENCES_PATH.open(encoding="utf-8") as file:
        data = json.load(file)

    known_ids = {item["id"] for item in data}

    for profile in list_crop_profiles():
        for reference_id in profile.reference_ids:
            assert reference_id in known_ids, (
                f"{profile.id}: référence inconnue {reference_id}"
            )

        for system in profile.production_systems:
            requirements = system.requirements

            for category in (
                requirements.soil,
                requirements.water,
                requirements.climate,
                requirements.terrain,
            ):
                for requirement in category.numeric + category.categorical:
                    for source_id in requirement.source_ids:
                        assert source_id in known_ids, (
                            f"{profile.id}/{system.id}: "
                            f"source inconnue {source_id}"
                        )
