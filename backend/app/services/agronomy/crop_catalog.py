import json
from pathlib import Path

from pydantic import ValidationError

from app.schemas.crop import CropProfile, ProductionSystemProfile


CROPS_DIR = Path(__file__).resolve().parents[2] / "data" / "agronomy" / "crops"


class CropCatalogError(Exception):
    """Erreur générale liée au catalogue agronomique."""


class CropNotFoundError(CropCatalogError):
    """Culture absente du catalogue."""


class ProductionSystemNotFoundError(CropCatalogError):
    """Système de production absent du profil de culture."""


def load_crop_profiles() -> list[CropProfile]:
    """
    Charge et valide tous les profils de culture présents dans crops/.

    Chaque fichier JSON doit respecter le schéma CropProfile.
    """
    if not CROPS_DIR.exists():
        raise CropCatalogError(
            f"Le dossier des cultures est introuvable : {CROPS_DIR}"
        )

    files = sorted(CROPS_DIR.glob("*.json"))

    if not files:
        raise CropCatalogError(
            f"Aucun fichier JSON de culture trouvé dans : {CROPS_DIR}"
        )

    profiles: list[CropProfile] = []
    known_ids: set[str] = set()

    for path in files:
        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError as exc:
            raise CropCatalogError(
                f"JSON invalide dans {path.name}, ligne {exc.lineno}, "
                f"colonne {exc.colno} : {exc.msg}"
            ) from exc
        except OSError as exc:
            raise CropCatalogError(
                f"Impossible de lire le fichier {path}: {exc}"
            ) from exc

        try:
            profile = CropProfile.model_validate(data)
        except ValidationError as exc:
            raise CropCatalogError(
                f"Le profil {path.name} ne respecte pas CropProfile :\n{exc}"
            ) from exc

        if profile.id in known_ids:
            raise CropCatalogError(
                f"Identifiant de culture en double : {profile.id}"
            )

        known_ids.add(profile.id)

        known_system_ids: set[str] = set()
        for system in profile.production_systems:
            if system.id in known_system_ids:
                raise CropCatalogError(
                    f"Identifiant de système de production en double "
                    f"dans la culture {profile.id} : {system.id}"
                )
            known_system_ids.add(system.id)

        profiles.append(profile)

    return profiles


def list_crop_profiles() -> list[CropProfile]:
    """Retourne tous les profils de culture disponibles."""
    return load_crop_profiles()


def get_crop_profile(crop_id: str) -> CropProfile:
    """Retourne le profil correspondant à son identifiant."""
    for profile in load_crop_profiles():
        if profile.id == crop_id:
            return profile

    raise CropNotFoundError(
        f"Aucune culture trouvée avec l'identifiant : {crop_id}"
    )


def get_production_system(
    crop_id: str,
    system_id: str,
) -> ProductionSystemProfile:
    """Retourne un système de production appartenant à une culture."""
    profile = get_crop_profile(crop_id)

    for system in profile.production_systems:
        if system.id == system_id:
            return system

    raise ProductionSystemNotFoundError(
        f"Le système '{system_id}' n'existe pas pour la culture '{crop_id}'."
    )
