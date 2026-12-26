from datetime import date

import pytest

from src.domain.feed_item import (
    FeedItem,
    books_released_on,
    read_feed_item,
)

DAY = date(2026, 12, 25)
LINK = "https://ndlsearch.ndl.go.jp/books/R100000137-I"


def _item(issued: str, signature: str = "9784798073972") -> FeedItem:
    return read_feed_item(title="Title", link=LINK + signature, issued=issued)


def test_a_signature_of_13_characters_is_an_isbn() -> None:
    item = _item("2026-12-25", "9784798073972")

    assert item.title == "Title"
    assert item.link == LINK + "9784798073972"
    assert (item.isbn, item.jp_e_code) == ("9784798073972", "")


def test_a_signature_of_20_characters_is_a_jp_e_code() -> None:
    item = _item("2026-12-25", "09D154490010d0000000")

    assert (item.isbn, item.jp_e_code) == ("", "09D154490010d0000000")


@pytest.mark.parametrize(
    "link",
    [
        "",
        LINK,
        LINK + "978479807397",
        LINK + "97847980739721",
        LINK + "9784798073972-1",
        "https://ndlsearch.ndl.go.jp/books/9784798073972",
    ],
)
def test_other_links_carry_no_code(link: str) -> None:
    item = read_feed_item(title="Title", link=link, issued="2026-12-25")

    assert (item.isbn, item.jp_e_code) == ("", "")


def test_a_date_with_year_month_and_day_is_the_release_date() -> None:
    assert _item("2026-12-25").released == DAY


@pytest.mark.parametrize(
    "issued",
    [
        "",
        "2027",
        "2027-01",
        "2027.1",
        "2027年1月",
        "20270101",
        "2027-W01-1",
        "2027-1-1",
        "2027-02-30",
        " 2027-01-01",
        "2027-01-01T00:00:00",
        "２０２７-０１-０１",
    ],
)
def test_anything_else_is_no_release_date(issued: str) -> None:
    assert _item(issued).released is None


def test_only_the_books_released_on_the_day_are_chosen() -> None:
    the_day = _item("2026-12-25")

    assert books_released_on(
        [_item("2026-12-24"), the_day, _item("2026-12-26"), _item("2026-12")], DAY, 300
    ) == [the_day]


@pytest.mark.parametrize(("size", "expected"), [(-1, 1), (0, 1), (1, 1), (2, 2)])
def test_at_most_size_books_are_chosen_and_at_least_one(
    size: int, expected: int
) -> None:
    items = [_item("2026-12-25", f"978479807397{n}") for n in range(3)]

    assert books_released_on(items, DAY, size) == items[:expected]
