from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from src.domain.feed_item import FeedItem

CACHE_DAYS = 7


@dataclass(frozen=True)
class BibCode:
    kind: Literal["isbn", "jp_e_code"]
    value: str


def bib_code(item: FeedItem) -> BibCode | None:
    if item.isbn != "":
        return BibCode("isbn", item.isbn)
    if item.jp_e_code != "":
        return BibCode("jp_e_code", item.jp_e_code)
    return None


def newest_usable_cache(
    created: Sequence[datetime | None], now: datetime
) -> int | None:
    """使うファイルの位置"""
    times = [at or now for at in created]
    if not times:
        return None
    newest = max(times)
    if (now.date() - newest.date()).days > CACHE_DAYS:
        return None
    return times.index(newest)
