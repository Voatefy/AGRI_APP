
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class NumericRange(BaseModel):
    """Intervalle numérique avec bornes éventuellement inconnues."""

    minimum: Optional[float] = None
    maximum: Optional[float] = None


class NumericRequirement(BaseModel):
    """Exigence agronomique exprimée par une valeur numérique."""

    variable: str
    unit: str

    preferred: Optional[NumericRange] = None
    acceptable: Optional[NumericRange] = None

    measurement_method: Optional[str] = None
    measurement_basis: Optional[str] = None
    depth_cm: Optional[NumericRange] = None

    source_ids: List[str] = Field(default_factory=list)


class CategoricalRequirement(BaseModel):
    """Exigence agronomique exprimée par une catégorie."""

    variable: str

    preferred_values: List[str] = Field(default_factory=list)
    acceptable_values: List[str] = Field(default_factory=list)

    source_ids: List[str] = Field(default_factory=list)


class SoilRequirements(BaseModel):
    numeric: List[NumericRequirement] = Field(default_factory=list)
    categorical: List[CategoricalRequirement] = Field(default_factory=list)


class WaterRequirements(BaseModel):
    numeric: List[NumericRequirement] = Field(default_factory=list)
    categorical: List[CategoricalRequirement] = Field(default_factory=list)


class ClimateRequirements(BaseModel):
    numeric: List[NumericRequirement] = Field(default_factory=list)
    categorical: List[CategoricalRequirement] = Field(default_factory=list)


class AgronomicRequirements(BaseModel):
    soil: SoilRequirements = Field(default_factory=SoilRequirements)
    water: WaterRequirements = Field(default_factory=WaterRequirements)
    climate: ClimateRequirements = Field(default_factory=ClimateRequirements)


class ProductionSystemProfile(BaseModel):
    """Profil d'une culture dans un système de production donné."""

    id: str
    name: str
    description: Optional[str] = None

    geographical_validity: List[str] = Field(default_factory=list)

    requirements: AgronomicRequirements = Field(
        default_factory=AgronomicRequirements
    )


class CropProfile(BaseModel):
    """Profil agronomique complet d'une culture."""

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
    """Source documentaire justifiant une information agronomique."""

    id: str
    title: str
    authors: List[str] = Field(default_factory=list)
    year: Optional[int] = None
    publisher: Optional[str] = None
    url: Optional[str] = None
    geographical_scope: Optional[str] = None
    notes: Optional[str] = None
