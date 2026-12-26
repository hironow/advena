from datetime import UTC, datetime
from xml.etree import ElementTree

import feedparser  # type: ignore
import httpx

from src.domain.feed_item import FeedItem, read_feed_item
from src.logger import logger

ISSUED = "{http://purl.org/dc/terms/}issued"
TOTAL_RESULTS = "{http://a9.com/-/spec/opensearchrss/1.0/}totalResults"


def fetch_rss(url: str) -> str:
    """httpx を使って RSS フィードを取得する関数。"""
    try:
        response = httpx.get(url, timeout=300)  # タイムアウトは 300 秒 = 5 分
        response.raise_for_status()
        raw_xml = response.text
        return raw_xml
    except Exception as e:
        logger.error(f"RSS フィードの取得に失敗しました: {url}")
        logger.error(e)
        raise e
        l


def read_feed(raw_xml: str) -> tuple[list[FeedItem], int]:
    """検索結果の項目と、当たった件数を返す。件数は、返った項目より多いことがある。"""
    root = ElementTree.fromstring(raw_xml)
    items = [
        read_feed_item(
            title=item.findtext("title", ""),
            link=item.findtext("link", ""),
            issued=item.findtext(ISSUED, ""),
        )
        for item in root.iterfind("channel/item")
    ]
    return items, int(root.findtext(f"channel/{TOTAL_RESULTS}", ""))


def parse_rss(raw_xml: str) -> tuple[feedparser.FeedParserDict, datetime | None]:
    """
    生の XML 文字列から feedparser を使って RSS フィードをパースし、
    更新日時（updated_parsed または published_parsed）を取得する関数。
    返り値の時刻は必ずUTCとして扱う。

    戻り値は、パース結果の feedparser オブジェクトと、更新日時を表す datetime オブジェクト（存在する場合）。
    """
    feed = feedparser.parse(raw_xml)  # type: ignore
    # updated_parsed がなければ published_parsed を使用
    last_build_date_struct = feed.feed.get(  # type: ignore
        "updated_parsed",
        feed.feed.get("published_parsed"),  # type: ignore
    )
    if last_build_date_struct:
        # time.struct_time（9要素）の先頭6要素 (year, month, day, hour, minute, second) から datetime を生成
        last_build_date = datetime(*last_build_date_struct[:6], tzinfo=UTC)  # type: ignore
    else:
        logger.warning("RSS フィードの更新日時が取得できませんでした。")
        last_build_date = None
    return feed, last_build_date
