from collections.abc import Mapping
from typing import Any


def upgrade_radio_show(saved: Mapping[str, Any]) -> dict[str, Any]:
    show = {"version": 0, **saved}
    if show["version"] == 0:
        show["version"] = 1
    return show
