from datetime import UTC, datetime

import pytest

from src.domain.collection_request import CollectionRequest, read_collection_request


@pytest.mark.parametrize(
    ("size", "expected"), [(None, 300), (0, 300), (1, 1), (50, 50), (-1, -1)]
)
def test_read_collection_request_has_a_default_size(
    size: int | None, expected: int
) -> None:
    assert read_collection_request(size, None) == CollectionRequest(expected, None)


@pytest.mark.parametrize(
    ("broadcasted_at", "expected"),
    [
        (None, None),
        ("", None),
        ("2026-12-26T09:00:00", datetime(2026, 12, 26, 9, tzinfo=UTC)),
        ("2026-12-26T09:00:00Z", datetime(2026, 12, 26, 9, tzinfo=UTC)),
        ("2026-12-26T09:00:00+09:00", datetime(2026, 12, 26, 0, tzinfo=UTC)),
    ],
)
def test_read_collection_request_reads_the_time_as_utc(
    broadcasted_at: str | None, expected: datetime | None
) -> None:
    request = read_collection_request(None, broadcasted_at)

    assert request.broadcasted_at == expected
    if request.broadcasted_at is not None:
        assert request.broadcasted_at.tzinfo == UTC


def test_read_collection_request_refuses_a_time_it_cannot_read() -> None:
    with pytest.raises(ValueError):
        read_collection_request(None, "tomorrow")
