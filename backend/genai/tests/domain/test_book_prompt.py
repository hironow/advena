from datetime import datetime
from typing import Any

from src.event_sourcing.workflows import MstBook, convert_to_book_prompt

NG_WORD = "成人向け"


def _book(metadata: dict[str, Any]) -> MstBook:
    return MstBook(
        title="Title",
        summary="Summary",
        isbn="1111",
        jp_e_code="code",
        link="http://example.com",
        thumbnail_link="http://example.com/thumbnail",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata=metadata,
    )


def test_value_list_with_an_ng_word_is_left_out() -> None:
    prompt = convert_to_book_prompt(_book({"value": ["エッセイ", NG_WORD]}), 1)
    assert prompt == "1冊目 title:Title\nsummary:Summary\nmetadata:\n"


def test_value_list_without_an_ng_word_is_kept() -> None:
    prompt = convert_to_book_prompt(_book({"value": ["エッセイ", "旅行"]}), 1)
    assert prompt == (
        "1冊目 title:Title\nsummary:Summary\nmetadata:\n* value: エッセイ, 旅行\n"
    )


def test_ng_words_are_checked_only_in_the_value_list() -> None:
    prompt = convert_to_book_prompt(_book({"subject": [NG_WORD]}), 1)
    assert prompt == (
        f"1冊目 title:Title\nsummary:Summary\nmetadata:\n* subject: {NG_WORD}\n"
    )


def test_dict_with_only_null_values_is_left_out() -> None:
    prompt = convert_to_book_prompt(_book({"creator": {"name": None, "id": None}}), 1)
    assert prompt == "1冊目 title:Title\nsummary:Summary\nmetadata:\n"


def test_no_metadata():
    book = MstBook(
        title="Test Book",
        summary="A book for testing.",
        isbn="1234567890",
        jp_e_code="jp_test",
        link="http://example.com",
        thumbnail_link="http://example.com/thumbnail",
        published=datetime(2020, 1, 1, 12, 0, 0),
        metadata={},
    )
    expected = "1冊目 title:Test Book\nsummary:A book for testing.\nmetadata:\n"
    result = convert_to_book_prompt(book, 1)
    assert result == expected


def test_metadata_string():
    book = MstBook(
        title="String Test",
        summary="Testing string metadata",
        isbn="111",
        jp_e_code="code",
        link="http://example.com",
        thumbnail_link="http://example.com/thumbnail",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"author": "John Doe"},
    )
    expected = "1冊目 title:String Test\nsummary:Testing string metadata\nmetadata:\n* author: John Doe\n"
    result = convert_to_book_prompt(book, 1)
    assert result == expected


def test_metadata_string_empty():
    book = MstBook(
        title="Empty String Test",
        summary="Testing empty string metadata",
        isbn="222",
        jp_e_code="code",
        link="http://example.com",
        thumbnail_link="http://example.com/thumbnail",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"author": ""},
    )
    expected = "1冊目 title:Empty String Test\nsummary:Testing empty string metadata\nmetadata:\n"
    result = convert_to_book_prompt(book, 1)
    assert result == expected


def test_metadata_list():
    book = MstBook(
        title="List Test",
        summary="Testing list metadata",
        isbn="333",
        jp_e_code="code",
        link="http://example.com",
        thumbnail_link="http://example.com/thumbnail",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"tags": ["fiction", "novel"]},
    )
    expected = "1冊目 title:List Test\nsummary:Testing list metadata\nmetadata:\n* tags: fiction, novel\n"
    result = convert_to_book_prompt(book, 1)
    assert result == expected


def test_metadata_list_empty():
    book = MstBook(
        title="Empty List Test",
        summary="Testing empty list metadata",
        isbn="444",
        jp_e_code="code",
        link="http://example.com",
        thumbnail_link="http://example.com/thumbnail",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"tags": []},
    )
    expected = (
        "1冊目 title:Empty List Test\nsummary:Testing empty list metadata\nmetadata:\n"
    )
    result = convert_to_book_prompt(book, 1)
    assert result == expected


def test_metadata_list_all_none():
    book = MstBook(
        title="List All None",
        summary="Testing list with all None values",
        isbn="555",
        jp_e_code="code",
        link="http://example.com",
        thumbnail_link="http://example.com/thumbnail",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"tags": [None, None]},
    )
    expected = "1冊目 title:List All None\nsummary:Testing list with all None values\nmetadata:\n"
    result = convert_to_book_prompt(book, 1)
    assert result == expected
