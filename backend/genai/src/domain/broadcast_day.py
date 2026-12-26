from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field

JST = ZoneInfo("Asia/Tokyo")


class MstBook(BaseModel):
    title: str
    isbn: str
    jp_e_code: str
    link: str
    released: date | None = None
    published: datetime | None = Field(default=None, exclude=True)
    metadata: dict[str, Any] = {}


def split_books(
    mst_books: dict[str, MstBook], target_datetime: datetime
) -> tuple[dict[str, MstBook], dict[str, MstBook], dict[str, MstBook]]:
    """mst_books の各項目の published (UTC) を JST に変換し、
    target_datetime (JST) の日付と比較して、
    過去日、当日、未来日に分類して返す。

    ※ target_datetime は JST タイムゾーンでなければ ValueError を発生させる。
    ※ published が None の場合は、その項目はスキップする。"""
    # target_datetime が timezone-aware かつ JST であるかをチェック
    if target_datetime.tzinfo is None:
        raise ValueError("target_datetime must be timezone-aware and in JST timezone.")
    if target_datetime.tzinfo != JST:
        raise ValueError("target_datetime must be in JST timezone.")

    target_date = target_datetime.astimezone(JST).date()

    past: dict[str, MstBook] = {}
    current: dict[str, MstBook] = {}
    future: dict[str, MstBook] = {}

    for link, mst_book in mst_books.items():
        if mst_book.published is None:
            continue

        published_date = mst_book.published.astimezone(JST).date()
        if published_date < target_date:
            past[link] = mst_book
        elif published_date == target_date:
            current[link] = mst_book
        else:
            future[link] = mst_book

    return past, current, future
