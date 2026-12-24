"""Stockage temporaire des collectes agronomiques du prototype."""

from copy import deepcopy
from threading import Lock
from time import monotonic
from uuid import uuid4

TTL_SECONDS = 30 * 60
MAX_COLLECTIONS = 256

_lock = Lock()
_entries: dict[str, tuple[float, dict]] = {}


class CollectionNotFoundError(Exception):
    pass


class CollectionLocationError(Exception):
    pass


def _purge(now: float) -> None:
    expired = [
        key for key, (expires, _) in _entries.items()
        if expires <= now
    ]
    for key in expired:
        del _entries[key]


def save_collection(
    latitude: float,
    longitude: float,
    soil: dict,
    climate: dict,
    warnings: list[str],
) -> str:
    collection_id = str(uuid4())
    snapshot = {
        "latitude": latitude,
        "longitude": longitude,
        "soil": deepcopy(soil),
        "climate": deepcopy(climate),
        "warnings": list(warnings),
    }

    with _lock:
        now = monotonic()
        _purge(now)
        if len(_entries) >= MAX_COLLECTIONS:
            oldest = min(_entries, key=lambda key: _entries[key][0])
            del _entries[oldest]
        _entries[collection_id] = (now + TTL_SECONDS, snapshot)

    return collection_id


def get_collection(
    collection_id: str,
    latitude: float,
    longitude: float,
) -> dict:
    with _lock:
        _purge(monotonic())
        entry = _entries.get(collection_id)
        if entry is None:
            raise CollectionNotFoundError()

        snapshot = entry[1]
        if (
            snapshot["latitude"] != latitude
            or snapshot["longitude"] != longitude
        ):
            raise CollectionLocationError()

        return deepcopy(snapshot)
