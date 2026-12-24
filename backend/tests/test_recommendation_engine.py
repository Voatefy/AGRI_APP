
import pytest

from app.services.agronomy.recommendation_engine import (
    _merge_observations,
    generate_crop_recommendations,
)


class FakeSoilService:
    def __init__(self):
        self.calls = []
        self.closed = False

    def get_soil_properties(self, latitude, longitude, depth="0-20"):
        self.calls.append({
            "latitude": latitude,
            "longitude": longitude,
            "depth": depth,
        })

        if depth == "0-20":
            return {
                "depth": "0-20",
                "properties": {
                    "ph": [{
                        "depth": {"value": "0-20", "unit": "cm"},
                        "value": {"value": 6.2, "unit": None},
                        "uncertainty": None,
                    }],
                    "carbon_organic": [{
                        "depth": {"value": "0-20", "unit": "cm"},
                        "value": {"value": 12.0, "unit": "g/kg"},
                        "uncertainty": None,
                    }],
                    "texture_class": [{
                        "depth": {"value": "0-20", "unit": "cm"},
                        "value": {
                            "value": "Sandy Clay Loam",
                            "unit": None,
                        },
                        "uncertainty": None,
                    }],
                    "cation_exchange_capacity": [{
                        "depth": {"value": "0-20", "unit": "cm"},
                        "value": {
                            "value": 11.2,
                            "unit": "cmol(+)/kg",
                        },
                        "uncertainty": None,
                    }],
                },
            }

        if depth == "0":
            return {
                "depth": "0",
                "properties": {
                    "slope_angle": [{
                        "depth": {"value": "0", "unit": "cm"},
                        "value": {"value": 0.8, "unit": "degrees"},
                        "uncertainty": None,
                    }],
                },
            }

        raise ValueError(f"Profondeur inattendue : {depth}")

    def close(self):
        self.closed = True


def test_general_recommendation_uses_two_isda_layers():
    service = FakeSoilService()

    result = generate_crop_recommendations(
        latitude=-17.405166,
        longitude=48.499681,
        soil_service=service,
    )

    assert len(service.calls) == 2
    assert service.calls[0]["depth"] == "0-20"
    assert service.calls[1]["depth"] == "0"

    assert result["analysis_type"] == "general_crop_recommendation"
    assert result["location"]["latitude"] == -17.405166

    assert result["observations"]["soil"]["soil_ph"]["value"] == 6.2
    assert (
        result["observations"]["soil"][
            "effective_cation_exchange_capacity"
        ]["value"]
        == 11.2
    )

    assert result["observations"]["terrain"]["slope_angle"]["value"] == 0.8

    assert len(result["recommendations"]) > 0
    assert result["summary"]["total_systems_evaluated"] > 0

    # Un service injecté appartient à l'appelant.
    assert service.closed is False


def test_farmer_observations_complete_soil_observations():
    service = FakeSoilService()

    result = generate_crop_recommendations(
        latitude=-17.405166,
        longitude=48.499681,
        farmer_observations={
            "water": {
                "seasonal_water_availability": "available",
            },
        },
        soil_service=service,
    )

    assert (
        result["observations"]["water"][
            "seasonal_water_availability"
        ]
        == "available"
    )

    assert result["data_sources"]["additional_observations"] == "farmer"


def test_external_observation_is_kept_over_compatible_farmer_value():
    merged, warnings = _merge_observations(
        {
            "soil": {
                "soil_ph": {
                    "value": 6.2,
                    "unit": None,
                    "depth": "0-20",
                    "source": "iSDAsoil",
                },
            },
        },
        {
            "soil": {
                "soil_ph": {
                    "value": 6.5,
                    "unit": "pH",
                    "depth": "0-20",
                    "source": "farmer",
                },
            },
        },
    )

    assert merged["soil"]["soil_ph"]["value"] == 6.2
    assert merged["soil"]["soil_ph"]["source"] == "iSDAsoil"
    assert any("conservée en priorité" in warning for warning in warnings)


def test_farmer_observation_is_fallback_when_external_is_absent():
    merged, warnings = _merge_observations(
        {"soil": {}},
        {
            "soil": {
                "soil_ph": {
                    "value": 6.5,
                    "unit": "pH",
                    "depth": "0-20",
                    "source": "farmer",
                },
            },
        },
    )

    assert merged["soil"]["soil_ph"]["source"] == "farmer"
    assert warnings == []


def test_farmer_temporal_conflict_is_ignored_in_favor_of_external():
    merged, warnings = _merge_observations(
        {
            "climate": {
                "mean_temperature": {
                    "value": 18.13,
                    "unit": "C",
                    "temporal_basis": "annual_climatology",
                    "source": "NASA POWER",
                },
            },
        },
        {
            "climate": {
                "mean_temperature": {
                    "value": 25.0,
                    "unit": "C",
                    "temporal_basis": "campaign",
                    "source": "farmer",
                },
            },
        },
    )

    assert merged["climate"]["mean_temperature"]["source"] == "NASA POWER"
    assert merged["climate"]["mean_temperature"]["temporal_basis"] == "annual_climatology"
    assert any("base temporelle" in warning for warning in warnings)


def test_farmer_unit_conflict_is_ignored_in_favor_of_external():
    merged, warnings = _merge_observations(
        {
            "terrain": {
                "slope_angle": {
                    "value": 3.0,
                    "unit": "degrees",
                    "depth": "0",
                    "source": "iSDAsoil",
                },
            },
        },
        {
            "terrain": {
                "slope_angle": {
                    "value": 3.0,
                    "unit": "percent",
                    "depth": "0",
                    "source": "farmer",
                },
            },
        },
    )

    assert merged["terrain"]["slope_angle"]["unit"] == "degrees"
    assert merged["terrain"]["slope_angle"]["source"] == "iSDAsoil"
    assert any("unité" in warning for warning in warnings)


def test_farmer_depth_conflict_is_ignored_in_favor_of_external():
    merged, warnings = _merge_observations(
        {
            "soil": {
                "soil_ph": {
                    "value": 6.2,
                    "unit": "pH",
                    "depth": "0-20",
                    "source": "iSDAsoil",
                },
            },
        },
        {
            "soil": {
                "soil_ph": {
                    "value": 5.8,
                    "unit": "pH",
                    "depth": "20-50",
                    "source": "farmer",
                },
            },
        },
    )

    assert merged["soil"]["soil_ph"]["depth"] == "0-20"
    assert merged["soil"]["soil_ph"]["source"] == "iSDAsoil"
    assert any("profondeur" in warning for warning in warnings)


def test_invalid_coordinates_are_rejected():
    service = FakeSoilService()

    with pytest.raises(ValueError, match="Latitude invalide"):
        generate_crop_recommendations(
            latitude=100,
            longitude=48.499681,
            soil_service=service,
        )

    assert service.calls == []


def test_invalid_farmer_observation_category_is_rejected():
    service = FakeSoilService()

    with pytest.raises(ValueError, match="Catégorie"):
        generate_crop_recommendations(
            latitude=-17.405166,
            longitude=48.499681,
            farmer_observations={
                "unknown_category": {
                    "some_variable": 12,
                },
            },
            soil_service=service,
        )

    assert service.calls == []


def test_partial_systems_are_not_ranked_as_recommendations():
    service = FakeSoilService()

    result = generate_crop_recommendations(
        latitude=-17.405166,
        longitude=48.499681,
        soil_service=service,
    )

    recommendations = result["recommendations"]

    assert len(recommendations) > 0

    for item in recommendations:
        if item["evaluation_status"] != "complete":
            # Aucun système incomplet ne doit recevoir de rang.
            assert item["rank"] is None

            # Un système explicitement exclu conserve son statut
            # d'exclusion, même si son évaluation est incomplète.
            if item["recommendation_status"] != "not_recommendable":
                assert item["recommendation_status"] == "insufficient_data"

    assert result["summary"]["total_ranked_recommendations"] == 0
    assert result["summary"]["has_recommendations"] is False
    assert result["summary"]["insufficient_data_systems"] > 0

def test_only_complete_s1_s2_s3_systems_receive_ranks():
    from app.services.agronomy.recommendation_engine import (
        _build_ranked_recommendations,
    )

    crop_evaluations = [{
        "systems": [
            {
                "production_system_id": "system_s1",
                "suitability_class": "S1",
                "evaluation_status": "complete",
                "coverage": {"coverage_ratio": 1.0},
            },
            {
                "production_system_id": "system_s2_partial",
                "suitability_class": "UNKNOWN",
                "evaluation_status": "partial",
                "coverage": {"coverage_ratio": 0.5},
            },
            {
                "production_system_id": "system_n",
                "suitability_class": "N",
                "evaluation_status": "partial",
                "coverage": {"coverage_ratio": 0.5},
            },
            {
                "production_system_id": "system_s3",
                "suitability_class": "S3",
                "evaluation_status": "complete",
                "coverage": {"coverage_ratio": 1.0},
            },
        ],
    }]

    result = _build_ranked_recommendations(crop_evaluations)

    by_id = {
        item["production_system_id"]: item
        for item in result
    }

    assert by_id["system_s1"]["rank"] == 1
    assert by_id["system_s1"]["recommendation_status"] == "recommended"

    assert by_id["system_s3"]["rank"] == 2
    assert by_id["system_s3"]["recommendation_status"] == "recommended"

    assert by_id["system_s2_partial"]["rank"] is None
    assert by_id["system_s2_partial"]["recommendation_status"] == "insufficient_data"

    assert by_id["system_n"]["rank"] is None
    assert by_id["system_n"]["recommendation_status"] == "unsuitable"


def test_provisional_profiles_are_not_presented_as_validated_recommendations():
    from app.services.agronomy.recommendation_engine import (
        _build_ranked_recommendations,
    )

    crop_evaluations = [{
        "systems": [
            {
                "production_system_id": "draft_system",
                "recommendation_eligible": True,
                "is_provisional": True,
                "suitability_class": "S1",
                "evaluation_status": "complete",
                "coverage": {"coverage_ratio": 1.0},
            },
            {
                "production_system_id": "validated_system",
                "recommendation_eligible": True,
                "is_provisional": False,
                "suitability_class": "S2",
                "evaluation_status": "complete",
                "coverage": {"coverage_ratio": 1.0},
            },
        ],
    }]

    result = _build_ranked_recommendations(crop_evaluations)

    by_id = {
        item["production_system_id"]: item
        for item in result
    }

    assert by_id["validated_system"]["recommendation_status"] == "recommended"
    assert by_id["validated_system"]["rank"] == 1

    assert by_id["draft_system"]["recommendation_status"] == "provisional"
    assert by_id["draft_system"]["rank"] == 1


def test_non_eligible_system_is_never_recommended():
    from app.services.agronomy.recommendation_engine import (
        _build_ranked_recommendations,
    )

    crop_evaluations = [{
        "systems": [
            {
                "production_system_id": "rice_tavy",
                "recommendation_eligible": False,
                "is_provisional": True,
                "suitability_class": "S1",
                "evaluation_status": "complete",
                "coverage": {"coverage_ratio": 1.0},
            },
        ],
    }]

    result = _build_ranked_recommendations(crop_evaluations)

    assert len(result) == 1
    assert result[0]["production_system_id"] == "rice_tavy"
    assert result[0]["rank"] is None
    assert result[0]["recommendation_status"] == "not_recommendable"


def test_rice_tavy_is_excluded_but_other_rice_systems_remain_eligible():
    from app.services.agronomy.crop_catalog import get_crop_profile

    rice = get_crop_profile("rice")

    systems = {
        system.id: system
        for system in rice.production_systems
    }

    assert systems["rice_tavy"].recommendation_eligible is False

    for system_id in (
        "rice_irrigated_lowland",
        "rice_rainfed_lowland",
        "rice_rainfed_upland",
    ):
        assert systems[system_id].recommendation_eligible is True


def test_recommendation_summary_distinguishes_provisional_proposals():
    from app.services.agronomy.recommendation_engine import (
        _build_summary,
    )

    summary = _build_summary([
        {
            "suitability_class": "S1",
            "evaluation_status": "complete",
            "recommendation_status": "recommended",
        },
        {
            "suitability_class": "S2",
            "evaluation_status": "complete",
            "recommendation_status": "provisional",
        },
        {
            "suitability_class": "UNKNOWN",
            "evaluation_status": "partial",
            "recommendation_status": "insufficient_data",
        },
        {
            "suitability_class": "S1",
            "evaluation_status": "complete",
            "recommendation_status": "not_recommendable",
        },
    ])

    assert summary["total_ranked_recommendations"] == 1
    assert summary["total_provisional_proposals"] == 1
    assert summary["insufficient_data_systems"] == 1
    assert summary["excluded_from_recommendations"] == 1
    assert summary["has_recommendations"] is True
    assert summary["has_provisional_proposals"] is True


def test_summary_detects_partially_evaluable_systems():
    from app.services.agronomy.recommendation_engine import (
        _build_summary,
    )

    summary = _build_summary([
        {
            "suitability_class": "UNKNOWN",
            "evaluation_status": "partial",
            "recommendation_status": "insufficient_data",
        },
        {
            "suitability_class": "UNKNOWN",
            "evaluation_status": "not_evaluable",
            "recommendation_status": "insufficient_data",
        },
    ])

    assert summary["has_evaluable_system"] is True
    assert summary["has_determined_suitability"] is False
    assert summary["has_recommendations"] is False
    assert summary["evaluation_statuses"]["partial"] == 1
    assert summary["evaluation_statuses"]["not_evaluable"] == 1


def test_summary_with_only_not_evaluable_systems():
    from app.services.agronomy.recommendation_engine import (
        _build_summary,
    )

    summary = _build_summary([
        {
            "suitability_class": "UNKNOWN",
            "evaluation_status": "not_evaluable",
            "recommendation_status": "insufficient_data",
        },
    ])

    assert summary["has_evaluable_system"] is False
    assert summary["has_determined_suitability"] is False
    assert summary["has_recommendations"] is False

class FakeClimateService:
    def __init__(self, result=None, error=None):
        self.calls = []
        self.result = result if result is not None else {
            "mean_temperature": {
                "value": 18.13,
                "unit": "C",
                "source": "NASA POWER",
                "source_parameter": "T2M",
                "period": "2001-2025",
                "is_model_estimate": True,
                "measurement_type": "annual_climatological_mean",
                "temporal_basis": "annual_climatology",
            },
            "annual_rainfall": {
                "value": 1771.92,
                "unit": "mm/year",
                "source": "NASA POWER",
                "source_parameter": "PRECTOTCORR",
                "period": "2001-2025",
                "is_model_estimate": True,
                "measurement_type": "annual_climatological_total",
                "temporal_basis": "annual_climatology",
            },
        }
        self.error = error
        self.closed = False

    def get_climate_observations(self, latitude, longitude):
        self.calls.append((latitude, longitude))
        if self.error is not None:
            raise self.error
        return self.result

    def close(self):
        self.closed = True


class PartiallyAvailableSoilService(FakeSoilService):
    def __init__(self, shallow_error=None, surface_error=None):
        super().__init__()
        self.shallow_error = shallow_error
        self.surface_error = surface_error

    def get_soil_properties(self, latitude, longitude, depth="0-20"):
        self.calls.append({
            "latitude": latitude,
            "longitude": longitude,
            "depth": depth,
        })

        if depth == "0-20" and self.shallow_error is not None:
            raise self.shallow_error
        if depth == "0" and self.surface_error is not None:
            raise self.surface_error

        return super().get_soil_properties(latitude, longitude, depth)


def test_isda_surface_failure_preserves_shallow_data_and_warns():
    from app.services.agronomy.isdasoil_service import IsdaSoilError

    service = PartiallyAvailableSoilService(
        surface_error=IsdaSoilError("Surface unavailable")
    )

    result = generate_crop_recommendations(
        latitude=-17.405166,
        longitude=48.499681,
        soil_service=service,
    )

    assert result["observations"]["soil"]["soil_ph"]["value"] == 6.2
    assert "terrain" not in result["observations"]
    assert any(
        "surface 0 cm" in warning and "restent inconnus" in warning
        for warning in result["warnings"]
    )

    for crop_evaluation in result["crop_evaluations"]:
        for system in crop_evaluation["systems"]:
            for category in system["categories"]:
                if category["category"] == "terrain":
                    for factor in category["factors"]:
                        assert factor["class"] == "UNKNOWN"


def test_isda_shallow_failure_remains_an_error():
    from app.services.agronomy.isdasoil_service import IsdaSoilError

    service = PartiallyAvailableSoilService(
        shallow_error=IsdaSoilError("Shallow unavailable")
    )

    with pytest.raises(IsdaSoilError, match="Shallow unavailable"):
        generate_crop_recommendations(
            latitude=-17.405166,
            longitude=48.499681,
            soil_service=service,
        )

    assert [call["depth"] for call in service.calls] == ["0-20"]


def test_nasa_power_observations_are_integrated_without_closing_injected_service():
    soil_service = FakeSoilService()
    climate_service = FakeClimateService()

    result = generate_crop_recommendations(
        latitude=-21.456444,
        longitude=47.085149,
        soil_service=soil_service,
        climate_service=climate_service,
    )

    climate = result["observations"]["climate"]

    assert climate["mean_temperature"]["value"] == 18.13
    assert climate["mean_temperature"]["temporal_basis"] == "annual_climatology"
    assert (
        climate["mean_temperature"]["measurement_type"]
        == "annual_climatological_mean"
    )

    assert climate["annual_rainfall"]["value"] == 1771.92
    assert climate["annual_rainfall"]["temporal_basis"] == "annual_climatology"
    assert (
        climate["annual_rainfall"]["measurement_type"]
        == "annual_climatological_total"
    )

    # Vérifier la traçabilité complète de la pluie annuelle
    # entre l'observation NASA POWER et les facteurs agronomiques.

    annual_rainfall_factors = []

    def collect_annual_rainfall(obj):
        if isinstance(obj, dict):
            if obj.get("variable") == "annual_rainfall":
                annual_rainfall_factors.append(obj)

            for value in obj.values():
                collect_annual_rainfall(value)

        elif isinstance(obj, list):
            for value in obj:
                collect_annual_rainfall(value)

    collect_annual_rainfall(result)

    assert len(annual_rainfall_factors) >= 5

    for factor in annual_rainfall_factors:
        assert factor["value"] == 1771.92
        assert factor["unit"] == "mm/year"
        expected_status_by_evidence = {
            "documented": "classified",
            "to_validate": "pending_validation",
        }

        evidence_status = factor["evidence_status"]
        assert evidence_status in expected_status_by_evidence
        assert factor["status"] == expected_status_by_evidence[evidence_status]

        # La méthode décrit l'exigence agronomique,
        # sans imposer un fournisseur météorologique.
        assert factor["measurement_method"] == (
            "Cumul annuel des précipitations exprimé en mm/an, "
            "comparé à une normale climatologique annuelle."
        )
        assert "CHIRPS" not in factor["measurement_method"]

        # Trois formulations agronomiques documentées sont acceptées :
        # - indicateur climatologique de long terme ;
        # - distinction entre cumul annuel et cumul de campagne ;
        # - normale climatologique annuelle explicitement distinguée
        #   d'une année particulière et d'une campagne agricole.
        allowed_measurement_bases = {
            (
                "Normale climatologique du cumul annuel des précipitations. "
                "Elle ne représente pas le cumul d'une année particulière "
                "ni celui d'une campagne agricole."
            ),
            (
                "Indicateur climatique de long terme. Il ne représente pas "
                "le cumul des précipitations pendant une campagne agricole "
                "particulière et ne renseigne pas sur leur répartition saisonnière."
            ),
            (
                "Cumul annuel de précipitations, distinct du cumul sur la "
                "campagne agricole. Pour une culture pluviale, la répartition "
                "saisonnière compte autant que le cumul annuel."
            ),
        }

        assert factor["measurement_basis"] in allowed_measurement_bases

        # La provenance réelle est conservée séparément.
        metadata = factor["observation_metadata"]

        assert metadata["source"] == "NASA POWER"
        assert metadata["source_parameter"] == "PRECTOTCORR"
        assert metadata["period"] == "2001-2025"
        assert metadata["measurement_type"] == "annual_climatological_total"
        assert metadata["temporal_basis"] == "annual_climatology"
        assert metadata["is_model_estimate"] is True

    assert result["data_sources"]["climate"] == ["NASA POWER"]
    assert climate_service.calls == [(-21.456444, 47.085149)]
    assert climate_service.closed is False


def test_nasa_power_failure_does_not_stop_soil_analysis():
    from app.services.agronomy.nasa_power_service import NasaPowerError

    soil_service = FakeSoilService()
    climate_service = FakeClimateService(
        error=NasaPowerError("Service indisponible")
    )

    result = generate_crop_recommendations(
        latitude=-21.456444,
        longitude=47.085149,
        soil_service=soil_service,
        climate_service=climate_service,
    )

    assert "soil" in result["observations"]
    assert result["data_sources"]["climate"] == []
    assert any(
        "NASA POWER" in warning and "indisponible" in warning
        for warning in result["warnings"]
    )


def test_empty_nasa_power_result_is_reported_without_stopping_analysis():
    soil_service = FakeSoilService()
    climate_service = FakeClimateService(result={})

    result = generate_crop_recommendations(
        latitude=-21.456444,
        longitude=47.085149,
        soil_service=soil_service,
        climate_service=climate_service,
    )

    assert "soil" in result["observations"]
    assert result["data_sources"]["climate"] == []
    assert any(
        "aucune donnée climatique exploitable" in warning
        for warning in result["warnings"]
    )
