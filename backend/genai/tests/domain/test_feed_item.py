from datetime import UTC, date, datetime

import feedparser
import pytest

from src.domain.feed_item import (
    FeedItem,
    books_released_on,
    convert_to_entry_item,
    read_feed_item,
)

DAY = date(2026, 12, 25)
LINK = "https://ndlsearch.ndl.go.jp/books/R100000137-I"


def dummy_published_parsed():
    # published_parsed として利用する tuple。最初6要素で日時を構成する
    return (2025, 2, 9, 10, 20, 30, 0, 0, 0)


def test_convert_to_entry_item_isbn():
    """id により ISBN が抽出されるケース"""
    dummy_feed = feedparser.FeedParserDict(
        {
            "title": "Test Title",
            "title_detail": {"type": "text"},
            "links": [{"href": "http://example.com"}],
            "link": "http://example.com",
            "summary": "Test summary",
            "summary_detail": {"type": "html"},
            "id": "https://ndlsearch.ndl.go.jp/books/R100000137-I9784798073972",
            "guidislink": True,
            "tags": [{"term": "test"}],
            "published_parsed": dummy_published_parsed(),
        }
    )
    entry = convert_to_entry_item(dummy_feed)
    expected_date = datetime(2025, 2, 9, 10, 20, 30, tzinfo=UTC)
    assert entry.title == "Test Title"
    assert entry.published == expected_date
    assert entry.repo == "R100000137"
    assert entry.isbn == "9784798073972"
    assert entry.jp_e_code == ""


def test_convert_to_entry_item_jpe():
    """id により JP-eコード が抽出されるケース"""
    # JP-eコードは signature の長さが20文字の場合に抽出される
    dummy_feed = feedparser.FeedParserDict(
        {
            "title": "Test Title",
            "title_detail": {"type": "text"},
            "links": [{"href": "http://example.com"}],
            "link": "http://example.com",
            "summary": "Test summary",
            "summary_detail": {"type": "html"},
            "id": "https://ndlsearch.ndl.go.jp/books/R100000137-I01234567890123456789",
            "guidislink": True,
            "tags": [{"term": "test"}],
            "published_parsed": dummy_published_parsed(),
        }
    )
    entry = convert_to_entry_item(dummy_feed)
    assert entry.repo == "R100000137"
    assert entry.isbn == ""
    assert entry.jp_e_code == "01234567890123456789"


def test_convert_to_entry_item_empty_id():
    """id が空文字の場合、repo, isbn, jp_e_code は空文字のままであること"""
    dummy_feed = feedparser.FeedParserDict(
        {
            "title": "Test Title",
            "published_parsed": dummy_published_parsed(),
        }
    )
    entry = convert_to_entry_item(dummy_feed)
    assert entry.repo == ""
    assert entry.isbn == ""
    assert entry.jp_e_code == ""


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
