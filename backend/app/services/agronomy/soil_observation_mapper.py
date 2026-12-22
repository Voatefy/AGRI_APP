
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


SUPPORTED_DEPTHS = {
    "0-20",
    "20-50",
    "0-50",
    "0-200",
    "0",
}

SUPPORTED_DEPTH_UNITS = {
    "cm",
    "centimeter",
    "centimeters",
    "centimetre",
    "centimetres",
}


def _normalize_depth(value: Any) -> str | None:
    """Normalise une profondeur sans supposer une couche absente."""
    if value is None:
        return None

    text = str(value).strip().lower()
    text = text.replace("–", "-").replace("—", "-")
    text = text.replace("cm", "").replace(" ", "")

    if text in {"0", "0-0", "surface"}:
        return "0"

    return text or None


def _extract_depth(data_point: dict[str, Any]) -> str | None:
    """Extrait une profondeur uniquement si son unité est compatible."""
    if "depth" not in data_point:
        return None

    depth = data_point.get("depth")

    if isinstance(depth, Mapping):
        unit = depth.get("unit")

        if unit is not None:
            normalized_unit = str(unit).strip().lower()

            if normalized_unit and normalized_unit not in SUPPORTED_DEPTH_UNITS:
                return None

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
    - une réponse avec profondeur externe explicite ;
    - un profil complet avec des couches identifiées ;
    - un SoilPropertiesResponse dont les points portent leur profondeur.

    Aucune profondeur n'est supposée lorsque toutes les profondeurs
    sont absentes.
    """
    data = _as_dict(payload)

    if not data:
        return {}

    raw_layers = data.get("layers")

    if isinstance(raw_layers, Mapping):
        layers: dict[str, dict[str, Any]] = {}

        for depth, layer_data in raw_layers.items():
            normalized_depth = _normalize_depth(depth)

            if normalized_depth not in SUPPORTED_DEPTHS:
                continue

            layer = _as_dict(layer_data)
            properties = layer.get("properties", layer)

            if isinstance(properties, Mapping):
                layers[normalized_depth] = dict(properties)

        return layers

    properties = data.get("properties")

    if not isinstance(properties, Mapping):
        return {}

    external_depth = _normalize_depth(data.get("depth"))

    if external_depth is not None:
        if external_depth not in SUPPORTED_DEPTHS:
            return {}

        return {external_depth: dict(properties)}

    # Sans profondeur externe, seules les profondeurs explicitement
    # indiquées par les points individuels peuvent être utilisées.
    layers: dict[str, dict[str, Any]] = {}

    for property_name, raw_property in properties.items():
        for point in _extract_data_points(raw_property):
            if "depth" not in point:
                continue

            point_depth = _extract_depth(point)

            if point_depth not in SUPPORTED_DEPTHS:
                continue

            layers.setdefault(point_depth, {}).setdefault(
                property_name, []
            ).append(point)

    return layers


def _find_property_point(
    properties: dict[str, Any],
    property_name: str,
    selected_depth: str,
) -> dict[str, Any] | None:
    raw_property = properties.get(property_name)

    for point in _extract_data_points(raw_property):
        # Une profondeur explicitement fournie doit être valide
        # et correspondre à la couche sélectionnée.
        if "depth" in point:
            point_depth = _extract_depth(point)

            if point_depth is None or point_depth != selected_depth:
                continue

        # Si le point ne porte pas de profondeur, la couche externe
        # explicitement identifiée constitue sa référence.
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
