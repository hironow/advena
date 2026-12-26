from datetime import UTC, datetime

import feedparser

from src.domain.feed_item import convert_to_entry_item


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
