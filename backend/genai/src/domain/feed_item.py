import re
from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime
from typing import Any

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


class FeedEntry(BaseModel):
    title: str = ""
    title_detail: dict[str, Any] = {}
    links: list[dict[str, Any]] = []
    link: str = ""
    summary: str = ""
    summary_detail: dict[str, Any] = {}
    id: str = ""
    guidislink: bool = False
    tags: list[dict[str, Any]] = []
    published: datetime | None = None
    # このデータ用の追加フィールド
    repo: str = ""
    isbn: str = ""
    jp_e_code: str = ""

    class Config:
        # feedparser のデータは想定外のキーも持つので許容する
        extra = "allow"


def convert_to_entry_item(feed: Mapping[str, Any]) -> FeedEntry:
    """feedparser.FeedParserDict を FeedEntry に変換する関数。"""
    # published_parseを使ってutc datetimeに変換
    published_date = None
    published_parsed = feed.get("published_parsed")
    published_date = datetime(*published_parsed[:6], tzinfo=UTC)

    # linkの末尾を取り出し `https://ndlsearch.ndl.go.jp/books/R100000137-I9784798073972`
    # `R100000137-I9784798073972` のように 13桁をISBN
    # `R100000137-I09D154490010d0000000` のように 20桁をJP-eコード
    # として取り出す I が先頭についているので取り除くことに注意
    link_id: str = feed.get("id", "")
    repo = ""
    isbn = ""
    jp_e_code = ""
    if link_id != "":
        last_part = link_id.split("/")[-1]
        parts = last_part.split("-")
        if len(parts) == 2:
            parts[1] = parts[1]
            repo = parts[0]
            signature = parts[1][1:]  # 先頭の1文字(I)を取り除く
            if len(signature) == 13:  # ISBN
                isbn = signature
            elif len(signature) == 20:  # JP-eコード
                jp_e_code = signature

    data: dict[str, Any] = {
        "title": feed.get("title", ""),
        "title_detail": feed.get("title_detail", {}),
        "links": feed.get("links", []),
        "link": feed.get("link", ""),
        "summary": feed.get("summary", ""),
        "summary_detail": feed.get("summary_detail", {}),
        "id": feed.get("id", ""),
        "guidislink": feed.get("guidislink", False),
        "tags": feed.get("tags", []),
        "published": published_date,
        "repo": repo,
        "isbn": isbn,
        "jp_e_code": jp_e_code,
    }

    # NOTE: 厳密にすると今後の変更に追随できないので `construct` でゆるい型チェックにする
    return FeedEntry.construct(**data)
