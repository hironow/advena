import re
from collections.abc import Sequence
from datetime import date

from pydantic import BaseModel


class FeedItem(BaseModel):
    title: str
    link: str
    isbn: str
    jp_e_code: str
    released: date | None


def read_feed_item(title: str, link: str, issued: str) -> FeedItem:
    """例: link が `https://ndlsearch.ndl.go.jp/books/R100000137-I9784798073972`
    なら、ISBN は 9784798073972"""
    code = re.search(r"/R\d+-I(\w+)$", link)
    signature = code[1] if code else ""
    return FeedItem(
        title=title,
        link=link,
        isbn=signature if len(signature) == 13 else "",
        jp_e_code=signature if len(signature) == 20 else "",
        released=_release_date(issued),
    )


def _release_date(issued: str) -> date | None:
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", issued) is None:
        return None
    try:
        return date.fromisoformat(issued)
    except ValueError:
        return None


def books_released_on(
    items: Sequence[FeedItem], day: date, size: int
) -> list[FeedItem]:
    return [item for item in items if item.released == day][: max(size, 1)]
