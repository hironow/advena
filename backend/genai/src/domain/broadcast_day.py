from datetime import date
from typing import Any
from zoneinfo import ZoneInfo

from pydantic import BaseModel

JST = ZoneInfo("Asia/Tokyo")


class MstBook(BaseModel):
    title: str
    isbn: str
    jp_e_code: str
    link: str
    released: date
    metadata: dict[str, Any] = {}
