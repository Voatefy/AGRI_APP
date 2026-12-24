import math
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


OBSERVATION_CATEGORIES = {
    "soil",
    "water",
    "climate",
    "terrain",
}

SuitabilityClass = Literal[
    "S1",
    "S2",
    "S3",
    "N",
    "UNKNOWN",
]

EvaluationStatus = Literal[
    "complete",
    "partial",
    "not_evaluable",
]

RecommendationStatus = Literal[
    "recommended",
    "provisional",
    "unsuitable",
    "insufficient_data",
    "not_recommendable",
]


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

    @field_validator("latitude", "longitude", mode="before")
    @classmethod
    def validate_coordinate_type(cls, value: Any) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("La coordonnée GPS doit être un nombre.")

        if not math.isfinite(float(value)):
            raise ValueError("La coordonnée GPS doit être finie.")

        return float(value)

    collection_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        description="Identifiant facultatif d'une collecte existante.",
    )

    farmer_observations: dict[str, dict[str, Any]] | None = Field(
        default=None,
        description=(
            "Observations complémentaires fournies par l'agriculteur, "
            "organisées par catégorie : soil, water, climate, terrain."
        ),
    )
    crop_id: str | None = Field(
        default=None,
        description="Identifiant facultatif d'une culture à évaluer.",
        examples=["rice"],
    )
    production_system_id: str | None = Field(
        default=None,
        description="Identifiant facultatif d'un système de production.",
        examples=["irrigated_lowland"],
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


class ExplanationResult(BaseModel):
    """Explication textuelle déterministe associée à un résultat agronomique."""

    model_config = ConfigDict(extra="allow")

    type: str
    title: str
    message: str
    classification: SuitabilityClass | None = None
    status: str | None = None
    recommendation_status: RecommendationStatus | None = None
    total_systems_evaluated: int | None = None
    recommendation_count: int | None = None
    provisional_count: int | None = None


class FactorResult(BaseModel):
    """Résultat d'évaluation d'un critère agronomique."""

    model_config = ConfigDict(extra="allow")

    variable: str
    value: Any = None
    unit: str | None = None
    classification: SuitabilityClass | None = Field(
        default=None,
        alias="class",
    )
    status: str
    message: str
    explanation: ExplanationResult | None = None
    source_ids: list[str] = Field(default_factory=list)
    evidence_status: str | None = None
    observation_metadata: dict[str, Any] | None = None


class CategoryResult(BaseModel):
    """Résultat agrégé d'une catégorie de critères."""

    model_config = ConfigDict(extra="allow")

    category: str
    classification: SuitabilityClass = Field(alias="class")
    evaluation_status: str
    classification_basis: str

    total_criteria: int = Field(ge=0)
    applicable_criteria: int = Field(ge=0)
    classified_criteria: int = Field(ge=0)
    unknown_criteria: int = Field(ge=0)
    not_applicable_criteria: int = Field(ge=0)

    coverage_ratio: float = Field(ge=0, le=1)
    factors: list[FactorResult] = Field(default_factory=list)
    explanation: ExplanationResult | None = None


class EvaluationCoverage(BaseModel):
    """Indicateurs de couverture des critères évalués."""

    model_config = ConfigDict(extra="allow")

    total_criteria: int = Field(ge=0)
    classified_criteria: int = Field(ge=0)
    unknown_criteria: int = Field(ge=0)
    coverage_ratio: float = Field(ge=0, le=1)


class ProductionSystemEvaluation(BaseModel):
    """Évaluation agronomique d'un système de production."""

    model_config = ConfigDict(extra="allow")

    crop_id: str
    crop_name: str
    crop_scientific_name: str | None = None
    crop_profile_status: str
    profile_version: str

    production_system_id: str
    production_system_name: str
    recommendation_eligible: bool

    suitability_class: SuitabilityClass
    observed_class: SuitabilityClass
    classification_basis: str
    evaluation_status: EvaluationStatus
    is_provisional: bool

    coverage: EvaluationCoverage
    limiting_factors: list[FactorResult] = Field(default_factory=list)
    categories: list[CategoryResult] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    rank: int | None = Field(default=None, ge=1)
    recommendation_status: RecommendationStatus | None = None
    explanation: ExplanationResult | None = None
    recommendation_explanation: ExplanationResult | None = None


class CropEvaluation(BaseModel):
    """Évaluations des systèmes de production d'une culture."""

    model_config = ConfigDict(extra="allow")

    crop_id: str
    crop_name: str
    systems: list[ProductionSystemEvaluation] = Field(
        default_factory=list
    )


class RecommendationSummary(BaseModel):
    """Synthèse quantitative des résultats de recommandation."""

    model_config = ConfigDict(extra="allow")

    total_systems_evaluated: int = Field(ge=0)

    suitability_classes: dict[str, int]
    evaluation_statuses: dict[str, int]
    recommendation_statuses: dict[str, int]

    total_ranked_recommendations: int = Field(ge=0)
    total_provisional_proposals: int = Field(ge=0)
    unsuitable_systems: int = Field(ge=0)
    insufficient_data_systems: int = Field(ge=0)
    excluded_from_recommendations: int = Field(ge=0)

    has_recommendations: bool
    has_provisional_proposals: bool
    has_determined_suitability: bool
    has_evaluable_system: bool
    explanation: ExplanationResult | None = None


class RecommendationDataSources(BaseModel):
    """Origine des données utilisées par l'analyse."""

    model_config = ConfigDict(extra="allow")

    soil: list[str] = Field(default_factory=list)
    climate: list[str] = Field(default_factory=list)
    additional_observations: Literal["farmer"] | None = None


class RecommendationLocation(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class CropRecommendationResponse(BaseModel):
    """Réponse complète de l'analyse générale des cultures."""

    model_config = ConfigDict(extra="allow")

    analysis_type: str
    location: RecommendationLocation
    data_sources: RecommendationDataSources

    observations: dict[str, dict[str, Any]]
    summary: RecommendationSummary

    recommendations: list[ProductionSystemEvaluation] = Field(
        default_factory=list
    )
    crop_evaluations: list[CropEvaluation] = Field(
        default_factory=list
    )
    warnings: list[str] = Field(default_factory=list)
