import pytest

from app.services.agronomy.crop_catalog import (
    get_crop_profile,
    list_crop_profiles,
)
from app.services.agronomy.suitability_engine import (
    evaluate_crop,
    evaluate_production_system,
)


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

CATEGORIES = ("soil", "water", "climate", "terrain")

PRODUCTION_SYSTEM_CASES = [
    (crop.id, system.id)
    for crop in list_crop_profiles()
    for system in crop.production_systems
]


def _representative_value(interval):
    """Construit une valeur synthétique située dans un intervalle."""

    minimum = interval.minimum
    maximum = interval.maximum

    if minimum is not None and maximum is not None:
        if minimum == maximum:
            if (
                interval.minimum_inclusive
                and interval.maximum_inclusive
            ):
                return float(minimum)
            return None

        return (float(minimum) + float(maximum)) / 2

    if minimum is not None:
        value = float(minimum)
        return (
            value
            if interval.minimum_inclusive
            else value + 1.0
        )

    if maximum is not None:
        value = float(maximum)
        return (
            value
            if interval.maximum_inclusive
            else value - 1.0
        )

    return 0.0


def _observation_metadata(requirement):
    """Ajoute les métadonnées exigées par le profil."""

    metadata = {}

    if requirement.temporal_basis is not None:
        metadata["temporal_basis"] = requirement.temporal_basis

    depth = requirement.depth_cm
    if depth is not None:
        if depth.minimum is None or depth.maximum is None:
            return None

        metadata["depth"] = (
            f"{depth.minimum:g}-{depth.maximum:g}"
        )

    return metadata


def build_synthetic_observations(system):
    """
    Construit des observations artificielles à partir des
    intervalles documentés du système.

    Seules les classes S1, S2 et S3 sont utilisées ici.
    Les critères to_validate ne sont jamais classés artificiellement.
    """

    observations = {}
    generated_count = 0

    for category in CATEGORIES:
        requirements = getattr(system.requirements, category)
        category_observations = {}

        for requirement in requirements.numeric:
            if requirement.evidence_status != "documented":
                continue

            metadata = _observation_metadata(requirement)
            if metadata is None:
                continue

            selected = None

            for classification in (
                "preferred",
                "acceptable",
                "marginal",
            ):
                for interval in requirement.get_ranges(classification):
                    value = _representative_value(interval)
                    if value is not None:
                        selected = value
                        break

                if selected is not None:
                    break

            if selected is None:
                continue

            if requirement.variable in category_observations:
                continue

            category_observations[requirement.variable] = {
                "value": selected,
                "unit": requirement.unit,
                **metadata,
            }
            generated_count += 1

        for requirement in requirements.categorical:
            if requirement.evidence_status != "documented":
                continue

            metadata = _observation_metadata(requirement)
            if metadata is None:
                continue

            if requirement.variable in category_observations:
                continue

            values = (
                requirement.preferred_values
                or requirement.acceptable_values
                or requirement.marginal_values
            )

            if not values:
                continue

            category_observations[requirement.variable] = {
                "value": values[0],
                **metadata,
            }
            generated_count += 1

        if category_observations:
            observations[category] = category_observations

    return observations, generated_count


def count_pending_requirements(system):
    """Compte les critères qui restent en attente de validation."""

    count = 0

    for category in CATEGORIES:
        requirements = getattr(system.requirements, category)

        count += sum(
            requirement.evidence_status == "to_validate"
            for requirement in requirements.numeric
        )

        count += sum(
            requirement.evidence_status == "to_validate"
            for requirement in requirements.categorical
        )

    return count


def test_malagasy_catalog_contains_expected_draft_cultures():
    profiles = list_crop_profiles()
    catalog_ids = {profile.id for profile in profiles}

    assert catalog_ids == set(EXPECTED_CULTURES)

    for crop_id in EXPECTED_CULTURES:
        profile = get_crop_profile(crop_id)

        assert profile.id == crop_id
        assert profile.production_systems
        assert profile.status == "draft"


@pytest.mark.parametrize(
    ("crop_id", "system_id"),
    PRODUCTION_SYSTEM_CASES,
)
def test_synthetic_observations_respect_documentary_evidence(
    crop_id,
    system_id,
):
    crop = get_crop_profile(crop_id)
    system = next(
        item
        for item in crop.production_systems
        if item.id == system_id
    )

    observations, generated_count = build_synthetic_observations(
        system
    )

    result = evaluate_production_system(
        crop_id=crop_id,
        system_id=system_id,
        observations=observations,
    )

    pending_count = count_pending_requirements(system)

    assert result["crop_id"] == crop_id
    assert result["production_system_id"] == system_id

    # Les critères documentés et renseignés doivent être classés.
    assert (
        result["coverage"]["classified_criteria"]
        >= generated_count
    )

    # Les critères encore à valider restent inconnus.
    assert (
        result["coverage"]["unknown_criteria"]
        >= pending_count
    )

    # Un profil draft ne devient jamais un profil validé.
    assert result["is_provisional"] is True
    assert result["crop_profile_status"] == "draft"

    # Les observations synthétiques favorables ne suffisent pas
    # à produire une classe globale favorable si des critères
    # applicables restent inconnus.
    if result["coverage"]["unknown_criteria"] > 0:
        assert result["suitability_class"] == "UNKNOWN"


def test_synthetic_maize_scenario_preserves_known_limiting_factor():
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

    limiting_variables = {
        factor["variable"]
        for factor in result["limiting_factors"]
    }

    assert "soil_ph" in limiting_variables


def test_synthetic_maize_scenario_rejects_incompatible_metadata():
    result = evaluate_production_system(
        crop_id="maize",
        system_id="maize_rainfed",
        observations={
            "soil": {
                "soil_ph": {
                    "value": 6.0,
                    "unit": "pH",
                    "depth": "0-50",
                },
            },
            "climate": {
                "annual_rainfall": {
                    "value": 900,
                    "unit": "mm/year",
                    "temporal_basis": "annual_total",
                },
            },
        },
    )

    assert result["suitability_class"] == "UNKNOWN"
    assert result["observed_class"] == "UNKNOWN"
    assert result["evaluation_status"] == "not_evaluable"
    assert result["coverage"]["classified_criteria"] == 0
    assert result["coverage"]["unknown_criteria"] > 0


def test_rice_production_systems_remain_independent():
    result = evaluate_crop(
        crop_id="rice",
        observations={},
    )

    profile = get_crop_profile("rice")

    expected_ids = {
        system.id
        for system in profile.production_systems
    }
    evaluated_ids = {
        system["production_system_id"]
        for system in result["systems"]
    }

    assert result["crop_id"] == "rice"
    assert evaluated_ids == expected_ids
    assert len(result["systems"]) == len(expected_ids)

    for system_result in result["systems"]:
        assert system_result["suitability_class"] == "UNKNOWN"
        assert system_result["evaluation_status"] == "not_evaluable"
