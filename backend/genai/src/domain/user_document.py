from collections.abc import Mapping
from typing import Any


def is_added(status: str | None) -> bool:
    return status == "created"


def upgrade_user(saved: Mapping[str, Any]) -> dict[str, Any]:
    user = {"version": 0, **saved}
    if user["version"] == 0:
        if user.get("status") == "creating":
            user["status"] = "created"
        user = {
            "updated_at": None,
            "last_signed_in": None,
            "continuous_login_count": 0,
            "login_count": 0,
            **user,
            "version": 1,
        }
    if user["version"] == 1:
        user = {"name": "Default Name", **user, "version": 2}
    return user


def upgrade_keyword(saved: Mapping[str, Any]) -> dict[str, Any]:
    keyword = {"version": 0, **saved}
    if keyword["version"] == 0:
        keyword = {"updated_at": None, **keyword, "version": 1}
    return keyword
