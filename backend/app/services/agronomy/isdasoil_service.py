import math
from time import monotonic
from typing import Any

import httpx

from app.core.config import settings


class IsdaSoilError(Exception):
    """Erreur générale du service iSDAsoil."""


class IsdaSoilAuthenticationError(IsdaSoilError):
    """Erreur lors de l'authentification iSDAsoil."""


class IsdaSoilService:
    """
    Client de communication avec l'API iSDAsoil.

    Le jeton JWT est conservé temporairement en mémoire.
    Les réponses brutes des propriétés sont conservées afin
    de préserver les valeurs, unités et incertitudes.
    """

    VALID_DEPTHS = {
        "0-20",
        "20-50",
        "0-50",
        "0-200",
        "0",
    }

    def __init__(self, timeout: float = 30.0):
        if not settings.ISDA_USERNAME or not settings.ISDA_PASSWORD:
            raise IsdaSoilAuthenticationError(
                "Les identifiants iSDAsoil ne sont pas configurés."
            )

        self.base_url = settings.ISDA_BASE_URL.rstrip("/")
        self.username = settings.ISDA_USERNAME
        self.password = settings.ISDA_PASSWORD.get_secret_value()

        self.client = httpx.Client(timeout=timeout)

        self._token: str | None = None
        self._token_expires_at: float = 0.0

    def close(self) -> None:
        """Ferme le client HTTP."""
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def _authenticate(self, force: bool = False) -> str:
        """
        Authentifie le client et récupère un JWT.

        Renouvelle le jeton lorsqu'il est absent ou proche
        de son expiration.
        """

        if (
            not force
            and self._token is not None
            and monotonic() < self._token_expires_at
        ):
            return self._token

        try:
            response = self.client.post(
                f"{self.base_url}/login",
                data={
                    "username": self.username,
                    "password": self.password,
                },
            )
            response.raise_for_status()

            payload = response.json()

        except httpx.HTTPError as exc:
            raise IsdaSoilAuthenticationError(
                "Impossible de contacter le service "
                "d'authentification iSDAsoil."
            ) from exc

        except ValueError as exc:
            raise IsdaSoilAuthenticationError(
                "Réponse JSON invalide lors de l'authentification."
            ) from exc

        if not isinstance(payload, dict):
            raise IsdaSoilAuthenticationError(
                "La réponse d'authentification iSDAsoil est invalide."
            )

        token = payload.get("access_token")

        if not isinstance(token, str) or not token.strip():
            raise IsdaSoilAuthenticationError(
                "Le serveur n'a pas retourné de jeton JWT."
            )

        try:
            expires_in = float(payload.get("expires_in", 3600))
        except (OverflowError, TypeError, ValueError) as exc:
            raise IsdaSoilAuthenticationError(
                "La durée de validité du jeton iSDAsoil est invalide."
            ) from exc

        if not math.isfinite(expires_in) or expires_in <= 0:
            raise IsdaSoilAuthenticationError(
                "La durée de validité du jeton iSDAsoil est invalide."
            )

        # Renouvellement anticipé pour éviter l'expiration
        # pendant une requête.
        refresh_margin = min(60.0, expires_in * 0.1)

        self._token = token
        self._token_expires_at = (
            monotonic() + max(1.0, expires_in - refresh_margin)
        )

        return self._token

    def _request_soil_properties(
        self,
        latitude: float,
        longitude: float,
        depth: str,
    ) -> dict[str, Any]:
        """
        Interroge iSDAsoil pour une profondeur donnée.

        En cas de réponse 401, renouvelle le jeton et
        réessaie une seule fois.
        """

        url = f"{self.base_url}/isdasoil/v2/soilproperty"

        params = {
            "lat": latitude,
            "lon": longitude,
            "depth": depth,
        }

        for attempt in range(2):
            token = self._authenticate(force=(attempt == 1))

            try:
                response = self.client.get(
                    url,
                    params=params,
                    headers={
                        "Authorization": f"Bearer {token}"
                    },
                )

                if response.status_code == 401:
                    if attempt == 0:
                        self._token = None
                        continue

                    raise IsdaSoilAuthenticationError(
                        "Échec de l'authentification après renouvellement du jeton."
                    )

                response.raise_for_status()

                payload = response.json()

            except httpx.TimeoutException as exc:
                raise IsdaSoilError(
                    "Délai d'attente dépassé lors de la "
                    "requête iSDAsoil."
                ) from exc

            except httpx.HTTPStatusError as exc:
                raise IsdaSoilError(
                    f"Erreur HTTP iSDAsoil : "
                    f"{exc.response.status_code}"
                ) from exc

            except httpx.RequestError as exc:
                raise IsdaSoilError(
                    "Erreur de connexion au service iSDAsoil."
                ) from exc

            except ValueError as exc:
                raise IsdaSoilError(
                    "Réponse JSON invalide de iSDAsoil."
                ) from exc

            if not isinstance(payload, dict):
                raise IsdaSoilError(
                    "Structure inattendue dans la réponse iSDAsoil."
                )

            properties = payload.get("property")

            if not isinstance(properties, dict):
                raise IsdaSoilError(
                    "Structure inattendue dans la réponse iSDAsoil."
                )

            return properties

        raise IsdaSoilAuthenticationError(
            "Échec de l'authentification après renouvellement du jeton."
        )

    def get_soil_properties(
        self,
        latitude: float,
        longitude: float,
        depth: str = "0-20",
    ) -> dict[str, Any]:
        """
        Récupère toutes les propriétés disponibles
        pour une profondeur donnée.
        """

        if not -90 <= latitude <= 90:
            raise ValueError("Latitude invalide.")

        if not -180 <= longitude <= 180:
            raise ValueError("Longitude invalide.")

        if depth not in self.VALID_DEPTHS:
            raise ValueError(
                f"Profondeur non autorisée : {depth}"
            )

        properties = self._request_soil_properties(
            latitude=latitude,
            longitude=longitude,
            depth=depth,
        )

        return {
            "depth": depth,
            "properties": properties,
        }

    def get_complete_soil_profile(
        self,
        latitude: float,
        longitude: float,
    ) -> dict[str, Any]:
        """
        Récupère les propriétés disponibles sur
        les différentes profondeurs étudiées.
        """

        depths = [
            "0-20",
            "20-50",
            "0-50",
            "0-200",
            "0",
        ]

        layers = {}

        for depth in depths:
            layers[depth] = self.get_soil_properties(
                latitude=latitude,
                longitude=longitude,
                depth=depth,
            )["properties"]

        return {
            "source": "iSDAsoil",
            "latitude": latitude,
            "longitude": longitude,
            "layers": layers,
        }
