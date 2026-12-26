from collections.abc import Mapping
from typing import Any


def upgrade_keyword(saved: Mapping[str, Any]) -> dict[str, Any]:
    keyword = {"version": 0, **saved}
    if keyword["version"] == 0:
        keyword = {"updated_at": None, **keyword, "version": 1}
    return keyword
