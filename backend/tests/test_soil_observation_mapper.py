
import pytest

from app.services.agronomy.soil_observation_mapper import (
    map_isdasoil_to_observations,
)


def make_point(value, unit, depth, uncertainty=None):
    return {
        "depth": {
            "value": depth,
            "unit": "cm",
        },
        "value": {
            "type": "numeric",
            "unit": unit,
            "value": value,
        },
        "uncertainty": uncertainty,
    }


def test_maps_soil_ph_and_preserves_metadata():
    payload = {
        "depth": "0-20",
        "properties": {
            "ph": [
                make_point(
                    6.4,
                    None,
                    "0-20",
                    {
                        "confidence_interval": "90%",
                        "lower_bound": 5.9,
                        "upper_bound": 6.9,
                    },
                )
            ]
        },
    }

    result = map_isdasoil_to_observations(payload)

    observation = result["soil"]["soil_ph"]

    assert observation["value"] == 6.4
    assert observation["unit"] is None
    assert observation["depth"] == "0-20"
    assert observation["source"] == "iSDAsoil"
    assert observation["source_property"] == "ph"
    assert observation["is_model_estimate"] is True
    assert observation["uncertainty"]["confidence_interval"] == "90%"


def test_maps_extractable_nutrients_without_changing_units():
    payload = {
        "depth": "0-20",
        "properties": {
            "phosphorous_extractable": [
                make_point(11.2, "ppm", "0-20")
            ],
            "potassium_extractable": [
                make_point(120.5, "ppm", "0-20")
            ],
            "nitrogen_total": [
                make_point(1.0, "g/kg", "0-20")
            ],
        },
    }

    result = map_isdasoil_to_observations(payload)

    assert result["soil"]["extractable_phosphorus"]["value"] == 11.2
    assert result["soil"]["extractable_phosphorus"]["unit"] == "ppm"

    assert result["soil"]["extractable_potassium"]["value"] == 120.5
    assert result["soil"]["total_nitrogen"]["value"] == 1.0
    assert result["soil"]["total_nitrogen"]["unit"] == "g/kg"


def test_does_not_mix_soil_depths():
    payload = {
        "source": "iSDAsoil",
        "layers": {
            "0-20": {
                "ph": [make_point(6.4, None, "0-20")],
            },
            "20-50": {
                "ph": [make_point(5.8, None, "20-50")],
            },
        },
    }

    shallow = map_isdasoil_to_observations(
        payload,
        soil_depth="0-20",
    )
    deep = map_isdasoil_to_observations(
        payload,
        soil_depth="20-50",
    )

    assert shallow["soil"]["soil_ph"]["value"] == 6.4
    assert shallow["soil"]["soil_ph"]["depth"] == "0-20"

    assert deep["soil"]["soil_ph"]["value"] == 5.8
    assert deep["soil"]["soil_ph"]["depth"] == "20-50"


def test_maps_texture_as_categorical_value():
    payload = {
        "depth": "0-20",
        "properties": {
            "texture_class": [
                make_point("Sandy Clay Loam", None, "0-20")
            ],
        },
    }

    result = map_isdasoil_to_observations(payload)

    assert result["soil"]["texture_class"]["value"] == "Sandy Clay Loam"
    assert result["soil"]["texture_class"]["unit"] is None


def test_maps_surface_slope_to_terrain():
    payload = {
        "source": "iSDAsoil",
        "layers": {
            "0-20": {
                "ph": [make_point(6.4, None, "0-20")],
            },
            "0": {
                "slope_angle": [
                    make_point(0.8, "degrees", "0")
                ],
            },
        },
    }

    result = map_isdasoil_to_observations(payload)

    assert result["terrain"]["slope_angle"]["value"] == 0.8
    assert result["terrain"]["slope_angle"]["unit"] == "degrees"
    assert result["terrain"]["slope_angle"]["depth"] == "0"


def test_does_not_invent_missing_properties():
    payload = {
        "depth": "0-20",
        "properties": {
            "ph": [make_point(6.4, None, "0-20")],
        },
    }

    result = map_isdasoil_to_observations(payload)

    assert "soil_ph" in result["soil"]
    assert "soil_drainage_class" not in result["soil"]
    assert "electrical_conductivity_saturation_extract" not in result["soil"]


def test_ignores_unknown_api_properties():
    payload = {
        "depth": "0-20",
        "properties": {
            "unknown_property": [
                make_point(123, "unknown", "0-20")
            ],
        },
    }

    result = map_isdasoil_to_observations(payload)

    assert result == {}


def test_rejects_unsupported_depth():
    with pytest.raises(ValueError):
        map_isdasoil_to_observations(
            {"depth": "0-20", "properties": {}},
            soil_depth="10-30",
        )


def test_accepts_empty_response():
    result = map_isdasoil_to_observations(
        {
            "source": "iSDAsoil",
            "layers": {},
        }
    )

    assert result == {}


def test_ignores_points_from_another_depth():
    payload = {
        "depth": "0-20",
        "properties": {
            "ph": [
                make_point(5.8, None, "20-50"),
            ],
        },
    }

    result = map_isdasoil_to_observations(payload)

    assert result == {}


def test_does_not_assume_surface_depth_when_depth_is_missing():
    payload = {
        "properties": {
            "ph": [make_point(6.4, None, "0-20")],
        },
    }

    # Ici la profondeur du point est explicite : elle reste exploitable.
    result = map_isdasoil_to_observations(payload)
    assert result["soil"]["soil_ph"]["depth"] == "0-20"

    # Sans profondeur externe ni profondeur individuelle, aucune
    # observation ne doit être créée.
    payload_without_depth = {
        "properties": {
            "ph": [{"value": {"value": 6.4, "unit": None}}],
        },
    }

    assert map_isdasoil_to_observations(payload_without_depth) == {}


def test_uses_explicit_external_layer_for_point_without_depth():
    payload = {
        "depth": "0-20",
        "properties": {
            "ph": [
                {"value": {"value": 6.4, "unit": None}},
            ],
        },
    }

    result = map_isdasoil_to_observations(payload)

    assert result["soil"]["soil_ph"]["value"] == 6.4
    assert result["soil"]["soil_ph"]["depth"] == "0-20"


def test_ignores_point_with_incompatible_depth_unit():
    payload = {
        "depth": "0-20",
        "properties": {
            "ph": [
                {
                    "depth": {"value": "0-20", "unit": "mm"},
                    "value": {"value": 6.4, "unit": None},
                },
            ],
        },
    }

    assert map_isdasoil_to_observations(payload) == {}


def test_does_not_assume_depth_for_unidentified_layers():
    payload = {
        "layers": {
            "unknown": {
                "ph": [make_point(6.4, None, "0-20")],
            },
        },
    }

    assert map_isdasoil_to_observations(payload) == {}
