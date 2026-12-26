from datetime import datetime
from typing import Any

import pytest

from src.domain.book_prompt import convert_to_book_prompt
from src.domain.broadcast_day import MstBook

NG_WORD = "成人向け"


def _book(metadata: dict[str, Any]) -> MstBook:
    return MstBook(
        title="Title",
        summary="Summary",
        isbn="1111",
        jp_e_code="code",
        link="http://example.com",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata=metadata,
    )


def test_value_list_with_an_ng_word_is_left_out() -> None:
    prompt = convert_to_book_prompt(
        _book({"value": ["エッセイ", NG_WORD]}), 1, [NG_WORD]
    ).text
    assert prompt == "1冊目 title:Title\nsummary:Summary\nmetadata:\n"


def test_value_list_without_an_ng_word_is_kept() -> None:
    prompt = convert_to_book_prompt(
        _book({"value": ["エッセイ", "旅行"]}), 1, [NG_WORD]
    ).text
    assert prompt == (
        "1冊目 title:Title\nsummary:Summary\nmetadata:\n* value: エッセイ, 旅行\n"
    )


def test_ng_words_are_checked_only_in_the_value_list() -> None:
    prompt = convert_to_book_prompt(_book({"subject": [NG_WORD]}), 1, [NG_WORD]).text
    assert prompt == (
        f"1冊目 title:Title\nsummary:Summary\nmetadata:\n* subject: {NG_WORD}\n"
    )


def test_dict_with_only_null_values_is_left_out() -> None:
    prompt = convert_to_book_prompt(
        _book({"creator": {"name": None, "id": None}}), 1, [NG_WORD]
    ).text
    assert prompt == "1冊目 title:Title\nsummary:Summary\nmetadata:\n"


BLANK = "\n                "


@pytest.mark.parametrize(
    "value",
    [BLANK, [BLANK], [BLANK, None, ""], {"name": BLANK, "id": None}],
)
def test_a_key_with_only_blank_values_is_left_out(value: object) -> None:
    prompt = convert_to_book_prompt(_book({"publisher": value}), 1, [NG_WORD]).text
    assert prompt == "1冊目 title:Title\nsummary:Summary\nmetadata:\n"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ([BLANK, "Chugong 著", None], "Chugong 著"),
        ({"name": "Chugong", "id": BLANK, "role": None}, "name:Chugong"),
    ],
)
def test_blank_values_beside_others_are_left_out(value: object, expected: str) -> None:
    prompt = convert_to_book_prompt(_book({"creator": value}), 1, [NG_WORD]).text
    assert prompt == (
        f"1冊目 title:Title\nsummary:Summary\nmetadata:\n* creator: {expected}\n"
    )


def test_no_metadata():
    book = MstBook(
        title="Test Book",
        summary="A book for testing.",
        isbn="1234567890",
        jp_e_code="jp_test",
        link="http://example.com",
        published=datetime(2020, 1, 1, 12, 0, 0),
        metadata={},
    )
    expected = "1冊目 title:Test Book\nsummary:A book for testing.\nmetadata:\n"
    result = convert_to_book_prompt(book, 1, []).text
    assert result == expected


def test_metadata_string():
    book = MstBook(
        title="String Test",
        summary="Testing string metadata",
        isbn="111",
        jp_e_code="code",
        link="http://example.com",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"author": "John Doe"},
    )
    expected = "1冊目 title:String Test\nsummary:Testing string metadata\nmetadata:\n* author: John Doe\n"
    result = convert_to_book_prompt(book, 1, []).text
    assert result == expected


def test_metadata_string_empty():
    book = MstBook(
        title="Empty String Test",
        summary="Testing empty string metadata",
        isbn="222",
        jp_e_code="code",
        link="http://example.com",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"author": ""},
    )
    expected = "1冊目 title:Empty String Test\nsummary:Testing empty string metadata\nmetadata:\n"
    result = convert_to_book_prompt(book, 1, []).text
    assert result == expected


def test_metadata_list():
    book = MstBook(
        title="List Test",
        summary="Testing list metadata",
        isbn="333",
        jp_e_code="code",
        link="http://example.com",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"tags": ["fiction", "novel"]},
    )
    expected = "1冊目 title:List Test\nsummary:Testing list metadata\nmetadata:\n* tags: fiction, novel\n"
    result = convert_to_book_prompt(book, 1, []).text
    assert result == expected


def test_metadata_list_empty():
    book = MstBook(
        title="Empty List Test",
        summary="Testing empty list metadata",
        isbn="444",
        jp_e_code="code",
        link="http://example.com",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"tags": []},
    )
    expected = (
        "1冊目 title:Empty List Test\nsummary:Testing empty list metadata\nmetadata:\n"
    )
    result = convert_to_book_prompt(book, 1, []).text
    assert result == expected


def test_metadata_list_all_none():
    book = MstBook(
        title="List All None",
        summary="Testing list with all None values",
        isbn="555",
        jp_e_code="code",
        link="http://example.com",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"tags": [None, None]},
    )
    expected = "1冊目 title:List All None\nsummary:Testing list with all None values\nmetadata:\n"
    result = convert_to_book_prompt(book, 1, []).text
    assert result == expected


def test_metadata_dict():
    book = MstBook(
        title="Dict Test",
        summary="Testing dict metadata",
        isbn="666",
        jp_e_code="code",
        link="http://example.com",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"info": {"pages": 300, "publisher": "XYZ"}},
    )
    # dict の出力は {k:v} の順序が定義された順序で出力されるため、ここではリテラルで定義した順序を前提としています。
    expected = "1冊目 title:Dict Test\nsummary:Testing dict metadata\nmetadata:\n* info: pages:300,publisher:XYZ\n"
    result = convert_to_book_prompt(book, 1, []).text
    assert result == expected


def test_metadata_dict_empty():
    book = MstBook(
        title="Empty Dict Test",
        summary="Testing empty dict metadata",
        isbn="777",
        jp_e_code="code",
        link="http://example.com",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"info": {}},
    )
    expected = (
        "1冊目 title:Empty Dict Test\nsummary:Testing empty dict metadata\nmetadata:\n"
    )
    result = convert_to_book_prompt(book, 1, []).text
    assert result == expected


def test_skipped_keys():
    book = MstBook(
        title="Skipped Keys Test",
        summary="Testing skipped keys in metadata",
        isbn="888",
        jp_e_code="code",
        link="http://example.com",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={
            "bibRecordCategory": "Some Category",
            "publicationPlace": "Tokyo",
            "genre": "Science Fiction",
        },
    )
    # "bibRecordCategory" と "publicationPlace" はスキップされ、"genre" のみ出力される
    expected = "1冊目 title:Skipped Keys Test\nsummary:Testing skipped keys in metadata\nmetadata:\n* genre: Science Fiction\n"
    result = convert_to_book_prompt(book, 1, []).text
    assert result == expected


def test_multiple_metadata_keys_sorted():
    book = MstBook(
        title="Multiple Metadata Test",
        summary="Testing multiple metadata keys sorted",
        isbn="999",
        jp_e_code="code",
        link="http://example.com",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={
            "year": "2020",
            "author": "Alice",
            "tags": ["Fiction", "Drama"],
        },
    )
    # キーは "author", "tags", "year" の順にソートされる
    expected = (
        "1冊目 title:Multiple Metadata Test\n"
        "summary:Testing multiple metadata keys sorted\n"
        "metadata:\n"
        "* author: Alice\n"
        "* tags: Fiction, Drama\n"
        "* year: 2020\n"
    )
    result = convert_to_book_prompt(book, 1, []).text
    assert result == expected


def test_metadata_with_none_value():
    book = MstBook(
        title="None Value Test",
        summary="Testing metadata with None value",
        isbn="1010",
        jp_e_code="code",
        link="http://example.com",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"rating": None, "review": "Good book"},
    )
    # "rating" は None なのでスキップされ、"review" のみ出力される
    expected = "1冊目 title:None Value Test\nsummary:Testing metadata with None value\nmetadata:\n* review: Good book\n"
    result = convert_to_book_prompt(book, 1, []).text
    assert result == expected


def test_metadata_unsupported_type():
    book = MstBook(
        title="Unsupported Type Test",
        summary="Testing unsupported metadata type",
        isbn="1111",
        jp_e_code="code",
        link="http://example.com",
        published=datetime(2020, 1, 1, 0, 0, 0),
        metadata={"pages": 300},  # int 型は対応外
    )
    expected = "1冊目 title:Unsupported Type Test\nsummary:Testing unsupported metadata type\nmetadata:\n"
    result = convert_to_book_prompt(book, 1, [])
    assert result.text == expected
    assert result.unsupported_values == (300,)
