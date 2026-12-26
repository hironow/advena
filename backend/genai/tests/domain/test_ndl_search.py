from datetime import date
from urllib.parse import parse_qs, urlparse

import pytest

from src.domain.ndl_search import latest_all, latest_with_keywords, released_on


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


def test_released_on_asks_for_the_paper_books_of_one_day() -> None:
    url = urlparse(released_on(date(2027, 1, 1)))

    assert url._replace(query="").geturl() == (
        "https://ndlsearch.ndl.go.jp/api/opensearch"
    )
    assert parse_qs(url.query) == {
        "dpid": ["jpro-book"],
        "mediatype": ["books"],
        "from": ["2027-01-01"],
        "until": ["2027-01-01"],
        "cnt": ["500"],
    }
