from urllib.parse import parse_qs, urlparse

import pytest

from src.domain.ndl_search import latest_all, latest_with_keywords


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
