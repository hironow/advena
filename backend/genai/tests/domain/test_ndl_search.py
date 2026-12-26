from urllib.parse import parse_qs, urlparse

import pytest

from src.domain.ndl_search import latest_all, latest_with_keywords, thumbnail


def _size_in(url: str) -> str:
    return parse_qs(urlparse(url).query)["size"][0]


@pytest.mark.parametrize(
    ("size", "expected"),
    [(0, "1"), (1, "1"), (2, "2"), (999, "999"), (1000, "1000"), (1001, "1000")],
)
def test_latest_all_keeps_size_between_1_and_1000(size: int, expected: str) -> None:
    assert _size_in(latest_all(size=size)) == expected


@pytest.mark.parametrize(
    ("size", "expected"),
    [(0, "1"), (1, "1"), (2, "2"), (999, "999"), (1000, "1000"), (1001, "1000")],
)
def test_latest_with_keywords_keeps_size_between_1_and_1000(
    size: int, expected: str
) -> None:
    assert _size_in(latest_with_keywords(["AI"], size=size)) == expected


@pytest.mark.parametrize(
    ("code", "expected_file"),
    [
        ("9784422311074", "9784422311074.jpg"),
        ("978-4-422-31107-4", "9784422311074.jpg"),
        ("09D154490010d0000000", "09D154490010d0000000.jpg"),
    ],
)
def test_thumbnail_accepts_isbn_and_jp_e_code(code: str, expected_file: str) -> None:
    assert thumbnail(code) == f"https://ndlsearch.ndl.go.jp/thumbnail/{expected_file}"


@pytest.mark.parametrize("code", ["", "978442231107", "97844223110740"])
def test_thumbnail_rejects_other_lengths(code: str) -> None:
    with pytest.raises(ValueError, match="13 or 20 digits"):
        thumbnail(code)
