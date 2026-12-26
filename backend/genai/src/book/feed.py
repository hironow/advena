from xml.etree import ElementTree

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
