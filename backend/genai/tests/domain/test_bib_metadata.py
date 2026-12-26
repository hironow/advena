from datetime import UTC, datetime, timedelta

import pytest

from src.domain.bib_metadata import BibCode, bib_code, newest_usable_cache
from src.domain.feed_item import FeedItem

NOW = datetime(2026, 12, 26, 9, 0, tzinfo=UTC)


def _item(isbn: str = "", jp_e_code: str = "") -> FeedItem:
    return FeedItem(
        title="本", link="link", isbn=isbn, jp_e_code=jp_e_code, released=None
    )


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        (_item(isbn="9784065386859"), BibCode("isbn", "9784065386859")),
        (_item(jp_e_code="0" * 20), BibCode("jp_e_code", "0" * 20)),
        (
            _item(isbn="9784065386859", jp_e_code="0" * 20),
            BibCode("isbn", "9784065386859"),
        ),
        (_item(), None),
    ],
)
def test_bib_code_prefers_the_isbn(item: FeedItem, expected: BibCode | None) -> None:
    assert bib_code(item) == expected


@pytest.mark.parametrize(
    ("ages_in_days", "expected"),
    [
        ([], None),
        ([0], 0),
        ([3, 1, 2], 1),
        ([1, 1], 0),
        ([7], 0),
        ([8], None),
        ([9, 8], None),
        ([8, 7], 1),
    ],
)
def test_newest_usable_cache_is_at_most_seven_days_old(
    ages_in_days: list[int], expected: int | None
) -> None:
    created = [NOW - timedelta(days=age) for age in ages_in_days]

    assert newest_usable_cache(created, NOW) == expected


def test_newest_usable_cache_counts_calendar_days() -> None:
    just_after_midnight = datetime(2026, 12, 19, 0, 1, tzinfo=UTC)
    just_before_midnight = datetime(2026, 12, 18, 23, 59, tzinfo=UTC)

    assert newest_usable_cache([just_after_midnight], NOW) == 0
    assert newest_usable_cache([just_before_midnight], NOW) is None


def test_newest_usable_cache_takes_a_file_without_a_creation_time_as_new() -> None:
    assert newest_usable_cache([None], NOW) == 0
    assert newest_usable_cache([NOW - timedelta(days=1), None], NOW) == 1
