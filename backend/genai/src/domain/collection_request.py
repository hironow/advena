from dataclasses import dataclass
from datetime import UTC, datetime

DEFAULT_SIZE = 300


@dataclass(frozen=True)
class CollectionRequest:
    size: int
    broadcasted_at: datetime | None


def read_collection_request(
    size: int | None, broadcasted_at: str | None
) -> CollectionRequest:
    return CollectionRequest(
        size=size or DEFAULT_SIZE,
        broadcasted_at=_as_utc(broadcasted_at) if broadcasted_at else None,
    )


def _as_utc(iso_format: str) -> datetime:
    at = datetime.fromisoformat(iso_format)
    if at.tzinfo is None:
        return at.replace(tzinfo=UTC)
    return at.astimezone(UTC)
