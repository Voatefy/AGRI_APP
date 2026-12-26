
from typing import List, Literal, Optional, Union

from pydantic import BaseModel, Field


class NumericRange(BaseModel):
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    minimum_inclusive: bool = True
    maximum_inclusive: bool = True


# Une classe agronomique peut contenir un intervalle
# ou plusieurs intervalles alternatifs.
NumericRangeSet = Union[NumericRange, List[NumericRange]]

TemporalBasis = Literal[
    "annual_climatology",
    "monthly_climatology",
    "annual_total",
    "campaign",
    "growing_season",
    "unspecified",
]


class NumericRequirement(BaseModel):
    # Participation à la décision agronomique.
    role: Literal["decision", "informative"] = "decision"

    # Validation explicite du caractère éliminatoire de N.
    elimination_validated: bool = False

    variable: str
    unit: str

    # Classes de convenance agronomique.
    # Compatibilité conservée avec les anciens profils.
    preferred: Optional[NumericRangeSet] = None
    acceptable: Optional[NumericRangeSet] = None
    marginal: Optional[NumericRangeSet] = None
    unsuitable: Optional[NumericRangeSet] = None

    measurement_method: Optional[str] = None
    measurement_basis: Optional[str] = None
    temporal_basis: Optional[TemporalBasis] = None
    depth_cm: Optional[NumericRange] = None

    # Traçabilité documentaire
    source_ids: List[str] = Field(default_factory=list)
    evidence_status: Literal[
        "documented",
        "to_validate",
        "not_applicable"
    ] = "to_validate"

    evidence_notes: Optional[str] = None

    def get_ranges(
        self,
        classification: Literal[
            "preferred",
            "acceptable",
            "marginal",
            "unsuitable"
        ]
    ) -> List[NumericRange]:
        """
        Retourne toujours une liste d'intervalles,
        même si le profil n'en contient qu'un seul.
        """
        value = getattr(self, classification)

        if value is None:
            return []

        if isinstance(value, NumericRange):
            return [value]

        return value


class CategoricalRequirement(BaseModel):
    # Participation à la décision agronomique.
    role: Literal["decision", "informative"] = "decision"

    # Validation explicite du caractère éliminatoire de N.
    elimination_validated: bool = False

    variable: str

    preferred_values: List[str] = Field(default_factory=list)
    acceptable_values: List[str] = Field(default_factory=list)
    marginal_values: List[str] = Field(default_factory=list)
    unsuitable_values: List[str] = Field(default_factory=list)

    measurement_method: Optional[str] = None
    measurement_basis: Optional[str] = None
    temporal_basis: Optional[TemporalBasis] = None
    depth_cm: Optional[NumericRange] = None

    source_ids: List[str] = Field(default_factory=list)
    evidence_status: Literal[
        "documented",
        "to_validate",
        "not_applicable"
    ] = "to_validate"

    evidence_notes: Optional[str] = None


class SoilRequirements(BaseModel):
    numeric: List[NumericRequirement] = Field(default_factory=list)
    categorical: List[CategoricalRequirement] = Field(default_factory=list)


class WaterRequirements(BaseModel):
    numeric: List[NumericRequirement] = Field(default_factory=list)
    categorical: List[CategoricalRequirement] = Field(default_factory=list)


class ClimateRequirements(BaseModel):
    numeric: List[NumericRequirement] = Field(default_factory=list)
    categorical: List[CategoricalRequirement] = Field(default_factory=list)


class TerrainRequirements(BaseModel):
    numeric: List[NumericRequirement] = Field(default_factory=list)
    categorical: List[CategoricalRequirement] = Field(default_factory=list)


class AgronomicRequirements(BaseModel):
    soil: SoilRequirements = Field(default_factory=SoilRequirements)
    water: WaterRequirements = Field(default_factory=WaterRequirements)
    climate: ClimateRequirements = Field(default_factory=ClimateRequirements)
    terrain: TerrainRequirements = Field(default_factory=TerrainRequirements)


class ProductionSystemProfile(BaseModel):
    id: str
    name: str
    description: Optional[str] = None

    geographical_validity: List[str] = Field(default_factory=list)

    # False : système conservé pour l'analyse documentaire,
    # mais exclu des recommandations culturales.
    recommendation_eligible: bool = True

    requirements: AgronomicRequirements = Field(
        default_factory=AgronomicRequirements
    )


class CropProfile(BaseModel):
    id: str
    name: str
    scientific_name: Optional[str] = None
    family: Optional[str] = None
    category: Optional[str] = None

    profile_version: str = "1.0"

    status: Literal["draft", "in_review", "validated"] = "draft"

    production_systems: List[ProductionSystemProfile] = Field(
        default_factory=list
    )

    constraints: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)

    reference_ids: List[str] = Field(default_factory=list)


class AgronomicReference(BaseModel):
    id: str
    title: str
    authors: List[str] = Field(default_factory=list)
    year: Optional[int] = None
    publisher: Optional[str] = None
    url: Optional[str] = None
    geographical_scope: Optional[str] = None
    notes: Optional[str] = None
