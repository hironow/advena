import time
from datetime import date
from xml.etree.ElementTree import ParseError

import httpx
import pytest
import tenacity

from src.book.feed import fetch_rss, read_feed
from src.domain.feed_item import FeedItem


# FakeResponse の定義（すでに定義済みの場合はそのまま利用）
class FakeResponse:
    def __init__(
        self, text: str, status_code: int = 200, raise_exception: bool = False
    ):
        self.text = text
        self.status_code = status_code
        self.raise_exception = raise_exception

    def raise_for_status(self):
        if self.raise_exception:
            # httpx.HTTPStatusError は request, response を受け取るので、ここではダミーとして None を渡す
            raise httpx.HTTPStatusError("Dummy error", request=None, response=self)


def test_fetch_rss_success(monkeypatch):
    """正常系: httpx.get で取得した RSS XML が返る"""
    dummy_xml = "<rss><channel><title>Test Feed</title></channel></rss>"

    def fake_get(url, timeout):
        return FakeResponse(dummy_xml, status_code=200)

    # httpx.get を差し替え
    monkeypatch.setattr(httpx, "get", fake_get)

    result = fetch_rss("http://dummy.url/rss")
    assert result == dummy_xml


@pytest.mark.skip("adhoc")
def test_fetch_rss_retry_failure(monkeypatch):
    """失敗系: HTTPStatusError を毎回発生させ、最終的にリトライ上限に達して RetryError が上がること、
    かつリトライ回数が 5 回であることを検証"""

    call_count = {"count": 0}

    def fake_get(url, timeout):
        call_count["count"] += 1
        return FakeResponse("", status_code=500, raise_exception=True)

    # テスト中の待ち時間をゼロにするため、time.sleep を no-op に置き換え
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    monkeypatch.setattr(httpx, "get", fake_get)

    with pytest.raises(tenacity.RetryError) as exc_info:
        fetch_rss("http://dummy.url/rss")

    # リトライ上限は 5 回（初回含めて計 5 回）なので
    assert call_count["count"] == 5

    # 内部の最後の例外が HTTPStatusError であることを確認
    assert isinstance(exc_info.value.last_attempt.exception(), httpx.HTTPStatusError)


LINK = "https://ndlsearch.ndl.go.jp/books/R100000137-I9784046608734"
RESPONSE = f"""<rss xmlns:dc="http://purl.org/dc/elements/1.1/"
 xmlns:openSearch="http://a9.com/-/spec/opensearchrss/1.0/"
 xmlns:dcterms="http://purl.org/dc/terms/" version="2.0">
<channel>
<title>jpro-book books 2026-12-25</title>
<openSearch:totalResults>872</openSearch:totalResults>
<item><title>青い鳥 &amp; １</title><link>{LINK}</link>
<pubDate>Wed, 23 Dec 2026 18:18:00 +0900</pubDate>
<dc:title>another title</dc:title><dc:date>2026-12-24</dc:date>
<dcterms:issued>2026-12-25</dcterms:issued></item>
<item><title>No date</title><link>http://example.com/2</link></item>
</channel></rss>"""


def test_read_feed_gives_the_items_and_the_number_of_hits() -> None:
    items, hits = read_feed(RESPONSE)

    assert hits == 872
    assert items == [
        FeedItem(
            title="青い鳥 & １",
            link=LINK,
            isbn="9784046608734",
            jp_e_code="",
            released=date(2026, 12, 25),
        ),
        FeedItem(
            title="No date",
            link="http://example.com/2",
            isbn="",
            jp_e_code="",
            released=None,
        ),
    ]


@pytest.mark.parametrize(
    ("answer", "error"),
    [
        ("Too many requests.", ParseError),
        ("<error><code>429</code></error>", ValueError),
    ],
)
def test_read_feed_refuses_an_answer_that_is_no_search_result(
    answer: str, error: type[Exception]
) -> None:
    with pytest.raises(error):
        read_feed(answer)
