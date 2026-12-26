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
