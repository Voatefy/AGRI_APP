from __future__ import annotations

import calendar
import math
from typing import Any

import httpx


class NasaPowerError(Exception):
    """Erreur lors de la récupération des données NASA POWER."""


class NasaPowerService:
    """Récupère les normales climatiques ponctuelles de NASA POWER."""

    BASE_URL = (
        "https://power.larc.nasa.gov/api/temporal/"
        "climatology/point"
    )

    PARAMETERS = (
        "T2M",
        "T2M_MAX",
        "T2M_MIN",
        "PRECTOTCORR",
    )

    MONTHS = (
        "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
        "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
    )

    FIRST_YEAR = 2001
    LAST_YEAR = 2025
    CLIMATOLOGY_PERIOD = f"{FIRST_YEAR}-{LAST_YEAR}"

    def __init__(self, timeout: float = 60.0) -> None:
        self.client = httpx.Client(timeout=timeout)

    def close(self) -> None:
        self.client.close()

    def __enter__(self) -> NasaPowerService:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    @staticmethod
    def _valid_number(value: Any) -> float | None:
        """Convertit une valeur numérique et écarte les valeurs manquantes."""
        if isinstance(value, bool) or value is None:
            return None

        try:
            number = float(value)
        except (OverflowError, TypeError, ValueError):
            return None

        if not math.isfinite(number) or number == -999.0:
            return None

        return number

    @classmethod
    def _average_days_per_month(cls, month: int) -> float:
        """Nombre moyen de jours du mois sur la période 2001-2025."""
        if not 1 <= month <= 12:
            raise ValueError("Le numéro du mois doit être compris entre 1 et 12.")

        return sum(
            calendar.monthrange(year, month)[1]
            for year in range(cls.FIRST_YEAR, cls.LAST_YEAR + 1)
        ) / (cls.LAST_YEAR - cls.FIRST_YEAR + 1)

    def get_climate_observations(
        self,
        latitude: float,
        longitude: float,
    ) -> dict[str, dict[str, Any]]:
        """Récupère les normales climatiques au point géographique demandé."""

        if not -90 <= latitude <= 90:
            raise ValueError("Latitude invalide.")

        if not -180 <= longitude <= 180:
            raise ValueError("Longitude invalide.")

        params = {
            "parameters": ",".join(self.PARAMETERS),
            "community": "AG",
            "longitude": longitude,
            "latitude": latitude,
            "format": "JSON",
        }

        try:
            response = self.client.get(
                self.BASE_URL,
                params=params,
            )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise NasaPowerError(
                "Impossible de récupérer les données NASA POWER."
            ) from exc

        if not isinstance(data, dict):
            raise NasaPowerError(
                "La réponse NASA POWER possède un format inattendu."
            )

        properties = data.get("properties")
        if not isinstance(properties, dict):
            raise NasaPowerError(
                "La réponse NASA POWER possède un format inattendu."
            )

        parameters = properties.get("parameter")
        if parameters is None:
            parameters = {}
        elif not isinstance(parameters, dict):
            raise NasaPowerError(
                "La réponse NASA POWER possède un format inattendu."
            )

        metadata = data.get("parameters")
        if metadata is None:
            metadata = {}
        elif not isinstance(metadata, dict):
            raise NasaPowerError(
                "La réponse NASA POWER possède un format inattendu."
            )

        if not parameters:
            raise NasaPowerError(
                "La réponse NASA POWER ne contient aucune donnée climatique."
            )

        def parameter_unit(name: str) -> str | None:
            parameter_metadata = metadata.get(name) or {}
            if not isinstance(parameter_metadata, dict):
                return None
            return parameter_metadata.get("units")

        def annual_value(name: str) -> float | None:
            values = parameters.get(name) or {}
            if not isinstance(values, dict):
                return None
            return self._valid_number(values.get("ANN"))

        result: dict[str, dict[str, Any]] = {}

        temperature = annual_value("T2M")
        maximum = annual_value("T2M_MAX")
        minimum = annual_value("T2M_MIN")

        if temperature is not None:
            result["mean_temperature"] = {
                "value": temperature,
                "unit": parameter_unit("T2M") or "C",
                "source": "NASA POWER",
                "source_parameter": "T2M",
                "period": self.CLIMATOLOGY_PERIOD,
                "is_model_estimate": True,
                "measurement_type": "annual_climatological_mean",
                "temporal_basis": "annual_climatology",
            }

        if maximum is not None:
            result["mean_max_temperature"] = {
                "value": maximum,
                "unit": parameter_unit("T2M_MAX") or "C",
                "source": "NASA POWER",
                "source_parameter": "T2M_MAX",
                "period": self.CLIMATOLOGY_PERIOD,
                "is_model_estimate": True,
                "measurement_type": "annual_climatological_statistic",
                "temporal_basis": "annual_climatology",
                "interpretation": (
                    "Statistique climatologique annuelle fournie par NASA "
                    "POWER ; ne pas l'interpréter comme une température "
                    "maximale absolue ni comme une moyenne de saison culturale."
                ),
            }

        if minimum is not None:
            result["mean_min_temperature"] = {
                "value": minimum,
                "unit": parameter_unit("T2M_MIN") or "C",
                "source": "NASA POWER",
                "source_parameter": "T2M_MIN",
                "period": self.CLIMATOLOGY_PERIOD,
                "is_model_estimate": True,
                "measurement_type": "annual_climatological_statistic",
                "temporal_basis": "annual_climatology",
                "interpretation": (
                    "Statistique climatologique annuelle fournie par NASA "
                    "POWER ; ne pas l'interpréter comme une température "
                    "minimale absolue ni comme une moyenne de saison culturale."
                ),
            }

        precipitation = parameters.get("PRECTOTCORR") or {}
        if isinstance(precipitation, dict):
            monthly_values = {
                month: self._valid_number(precipitation.get(month))
                for month in self.MONTHS
            }
        else:
            monthly_values = {month: None for month in self.MONTHS}

        # PRECTOTCORR mensuel est exprimé en mm/jour.
        # La pondération utilise la durée moyenne réelle de chaque mois
        # sur les 25 années de la climatologie, y compris les années bissextiles.
        if all(value is not None for value in monthly_values.values()):
            annual_rainfall = sum(
                monthly_values[month] * self._average_days_per_month(index)
                for index, month in enumerate(self.MONTHS, start=1)
            )

            result["annual_rainfall"] = {
                "value": round(annual_rainfall, 2),
                "unit": "mm/year",
                "source": "NASA POWER",
                "source_parameter": "PRECTOTCORR",
                "period": self.CLIMATOLOGY_PERIOD,
                "temporal_basis": "annual_climatology",
                "measurement_type": "annual_climatological_total",
                "is_model_estimate": True,
                "calculation_method": (
                    "Somme des précipitations quotidiennes climatologiques "
                    "mensuelles multipliées par le nombre moyen de jours "
                    "de chaque mois sur la période 2001-2025."
                ),
                "monthly_values": monthly_values,
                "monthly_unit": parameter_unit("PRECTOTCORR") or "mm/day",
            }

        if not result:
            raise NasaPowerError(
                "NASA POWER n'a retourné aucune variable climatique exploitable."
            )

        return result
