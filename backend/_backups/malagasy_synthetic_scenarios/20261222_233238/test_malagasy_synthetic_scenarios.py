import pytest

from app.services.agronomy.crop_catalog import get_crop_profile


EXPECTED_CULTURES = [
    "rice",
    "maize",
    "cassava",
    "beans",
    "groundnut",
    "sweet_potato",
    "vanilla",
    "clove",
    "tomato",
    "onion",
    "arabica_coffee",
    "robusta_coffee",
    "cocoa",
    "litchi",
    "pepper",
    "potato",
    "sugarcane",
]


@pytest.mark.parametrize("crop_id", EXPECTED_CULTURES)
def test_malagasy_catalog_synthetic_profile_scenario(crop_id):
    profile = get_crop_profile(crop_id)

    assert profile.id == crop_id
    assert profile.production_systems
    assert profile.status == "draft"
