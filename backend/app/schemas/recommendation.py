from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


OBSERVATION_CATEGORIES = {
    "soil",
    "water",
    "climate",
    "terrain",
}


class CropRecommendationRequest(BaseModel):
    """Données nécessaires à une analyse générale de parcelle."""

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False,
    )

    latitude: float = Field(
        ge=-90,
        le=90,
        description="Latitude GPS de la parcelle.",
        examples=[-21.456444],
    )

    longitude: float = Field(
        ge=-180,
        le=180,
        description="Longitude GPS de la parcelle.",
        examples=[47.085149],
    )

    farmer_observations: dict[str, dict[str, Any]] | None = Field(
        default=None,
        description=(
            "Observations complémentaires fournies par l'agriculteur, "
            "organisées par catégorie : soil, water, climate, terrain."
        ),
    )

    @field_validator("farmer_observations")
    @classmethod
    def validate_farmer_observations(
        cls,
        observations: dict[str, dict[str, Any]] | None,
    ) -> dict[str, dict[str, Any]] | None:

        if observations is None:
            return None

        for category, values in observations.items():

            if category not in OBSERVATION_CATEGORIES:
                raise ValueError(
                    f"Catégorie inconnue : {category}. "
                    f"Catégories autorisées : "
                    f"{', '.join(sorted(OBSERVATION_CATEGORIES))}."
                )

            if not isinstance(values, dict):
                raise ValueError(
                    f"La catégorie '{category}' doit contenir "
                    "un dictionnaire d'observations."
                )

        return observations