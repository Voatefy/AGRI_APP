
from __future__ import annotations

import math
from typing import Any, Mapping


# Propriétés iSDAsoil et variables agronomiques correspondantes.
# Les noms sont volontairement explicites : aucune conversion
# entre mesures chimiquement différentes n'est effectuée.
SOIL_PROPERTY_MAPPING = {
    "ph": "soil_ph",
    "carbon_organic": "organic_carbon",
    "nitrogen_total": "total_nitrogen",
    "phosphorous_extractable": "extractable_phosphorus",
    "potassium_extractable": "extractable_potassium",
    "magnesium_extractable": "extractable_magnesium",
    "calcium_extractable": "extractable_calcium",
    "aluminium_extractable": "extractable_aluminium",
    "iron_extractable": "extractable_iron",
    "zinc_extractable": "extractable_zinc",
    "sulphur_extractable": "extractable_sulphur",
    "bulk_density": "bulk_density",
    "stone_content": "stone_content",
    "silt_content": "silt_content",
    "clay_content": "clay_content",
    "sand_content": "sand_content",
    "texture_class": "texture_class",
    "cation_exchange_capacity": "effective_cation_exchange_capacity",
}

TERRAIN_PROPERTY_MAPPING = {
    "slope_angle": "slope_angle",
}

MEASUREMENT_METHODS = {
    "ph": (
        "Référence analytique : suspension sol/eau 1:1. "
        "La valeur retournée par l'API est une estimation modélisée."
    ),
    "nitrogen_total": (
        "Référence analytique : combustion totale. "
        "La valeur retournée par l'API est une estimation modélisée."
    ),
    "phosphorous_extractable": (
        "Référence analytique : extraction Mehlich-3. "
        "La valeur retournée par l'API est une estimation modélisée."
    ),
    "potassium_extractable": (
        "Référence analytique : extraction Mehlich-3. "
        "La valeur retournée par l'API est une estimation modélisée."
    ),
    "magnesium_extractable": (
        "Référence analytique : extraction Mehlich-3. "
        "La valeur retournée par l'API est une estimation modélisée."
    ),
    "calcium_extractable": (
        "Référence analytique : extraction Mehlich-3. "
        "La valeur retournée par l'API est une estimation modélisée."
    ),
    "aluminium_extractable": (
        "Référence analytique : extraction Mehlich-3. "
        "La valeur retournée par l'API est une estimation modélisée."
    ),
    "iron_extractable": (
        "Référence analytique : extraction Mehlich-3. "
        "La valeur retournée par l'API est une estimation modélisée."
    ),
    "zinc_extractable": (
        "Référence analytique : extraction Mehlich-3. "
        "La valeur retournée par l'API est une estimation modélisée."
    ),
    "sulphur_extractable": (
        "Référence analytique : extraction Mehlich-3. "
        "La valeur retournée par l'API est une estimation modélisée."
    ),
    "cation_exchange_capacity": (
        "Référence analytique : extraction Mehlich-3. "
        "La valeur retournée par l'API est une estimation modélisée."
    ),
}


def _as_dict(value: Any) -> dict[str, Any]:
    """Convertit un objet Pydantic ou un mapping en dictionnaire."""
    if isinstance(value, Mapping):
        return dict(value)

    if hasattr(value, "model_dump"):
        return value.model_dump()

    return {}


def _normalize_depth(value: Any) -> str | None:
    """Normalise les profondeurs sans confondre deux couches."""
    if value is None:
        return None

    text = str(value).strip().lower()
    text = text.replace("cm", "").replace(" ", "")

    if text in {"0", "0-0", "surface"}:
        return "0"

    return text


def _extract_depth(data_point: dict[str, Any]) -> str | None:
    depth = data_point.get("depth")

    if isinstance(depth, Mapping):
        return _normalize_depth(depth.get("value"))

    return _normalize_depth(depth)


def _extract_value(data_point: dict[str, Any]) -> tuple[Any, str | None]:
    """
    Extrait valeur et unité depuis la structure SoilDataPoint.

    Accepte également une valeur directement représentée
    sous la forme {"value": ..., "unit": ...}.
    """
    raw_value = data_point.get("value")

    if isinstance(raw_value, Mapping):
        return raw_value.get("value"), raw_value.get("unit")

    return raw_value, data_point.get("unit")


def _extract_data_points(raw_property: Any) -> list[dict[str, Any]]:
    if isinstance(raw_property, list):
        return [
            _as_dict(item)
            for item in raw_property
            if isinstance(item, Mapping) or hasattr(item, "model_dump")
        ]

    if isinstance(raw_property, Mapping):
        return [dict(raw_property)]

    return []


def _get_layers(payload: Any) -> dict[str, dict[str, Any]]:
    """
    Accepte :
    - une réponse simple : {"depth": "0-20", "properties": {...}}
    - un profil complet : {"layers": {"0-20": {...}, ...}}
    - un SoilPropertiesResponse Pydantic.
    """
    data = _as_dict(payload)

    if not data:
        return {}

    raw_layers = data.get("layers")

    if isinstance(raw_layers, Mapping):
        layers: dict[str, dict[str, Any]] = {}

        for depth, layer_data in raw_layers.items():
            layer = _as_dict(layer_data)

            # Le service actuel stocke directement le dictionnaire
            # des propriétés dans chaque couche.
            properties = layer.get("properties", layer)

            if isinstance(properties, Mapping):
                layers[_normalize_depth(depth) or str(depth)] = dict(
                    properties
                )

        return layers

    properties = data.get("properties")

    if isinstance(properties, Mapping):
        depth = _normalize_depth(data.get("depth")) or "0-20"
        return {depth: dict(properties)}

    # Réponse SoilPropertiesResponse sans profondeur externe.
    if isinstance(data.get("properties"), dict):
        return {"0-20": data["properties"]}

    return {}


def _find_property_point(
    properties: dict[str, Any],
    property_name: str,
    selected_depth: str,
) -> dict[str, Any] | None:
    raw_property = properties.get(property_name)

    for point in _extract_data_points(raw_property):
        point_depth = _extract_depth(point)

        # Une profondeur absente dans le point est tolérée :
        # la couche externe sélectionnée sert alors de référence.
        if point_depth is not None and point_depth != selected_depth:
            continue

        return point

    return None


def _build_observation(
    property_name: str,
    variable_name: str,
    point: dict[str, Any],
    selected_depth: str,
) -> dict[str, Any] | None:
    value, unit = _extract_value(point)

    if value is None:
        return None

    if isinstance(value, float) and not math.isfinite(value):
        # La valeur reste traçable ; le moteur la classera invalide.
        pass

    return {
        "value": value,
        "unit": unit,
        "depth": selected_depth,
        "source": "iSDAsoil",
        "source_property": property_name,
        "is_model_estimate": True,
        "measurement_method": MEASUREMENT_METHODS.get(
            property_name,
            "Estimation modélisée iSDAsoil ; méthode analytique "
            "de référence non précisée ici.",
        ),
        "uncertainty": point.get("uncertainty"),
    }


def map_isdasoil_to_observations(
    payload: Any,
    soil_depth: str = "0-20",
) -> dict[str, dict[str, dict[str, Any]]]:
    """
    Transforme une réponse iSDAsoil en observations utilisables
    par le moteur d'aptitude.

    La couche du sol est choisie explicitement. Les données de
    profondeur différente ne sont jamais mélangées.

    La pente est recherchée dans la couche de surface "0"
    lorsqu'elle est disponible dans un profil complet.

    Les propriétés non reconnues sont ignorées.
    """
    selected_depth = _normalize_depth(soil_depth)

    if selected_depth not in {"0-20", "20-50", "0-50", "0-200", "0"}:
        raise ValueError(f"Profondeur non prise en charge : {soil_depth}")

    layers = _get_layers(payload)
    observations: dict[str, dict[str, dict[str, Any]]] = {}

    soil_properties = layers.get(selected_depth, {})

    for property_name, variable_name in SOIL_PROPERTY_MAPPING.items():
        point = _find_property_point(
            soil_properties,
            property_name,
            selected_depth,
        )

        if point is None:
            continue

        observation = _build_observation(
            property_name,
            variable_name,
            point,
            selected_depth,
        )

        if observation is not None:
            observations.setdefault("soil", {})[variable_name] = observation

    # La pente est une propriété de terrain à profondeur 0,
    # et non une propriété de la couche de sol 0-20 cm.
    surface_properties = layers.get("0", {})

    for property_name, variable_name in TERRAIN_PROPERTY_MAPPING.items():
        point = _find_property_point(
            surface_properties,
            property_name,
            "0",
        )

        if point is None:
            continue

        observation = _build_observation(
            property_name,
            variable_name,
            point,
            "0",
        )

        if observation is not None:
            observations.setdefault("terrain", {})[variable_name] = observation

    return observations
