from typing import Any

import pytest

from src.domain.show_document import upgrade_radio_show


@pytest.mark.parametrize(
    ("saved", "expected"),
    [
        ({"status": "creating"}, {"status": "creating", "version": 1}),
        ({"version": 0}, {"version": 1}),
        ({"version": 1}, {"version": 1}),
        ({"version": 2}, {"version": 2}),
    ],
)
def test_upgrade_radio_show(saved: dict[str, Any], expected: dict[str, Any]) -> None:
    assert upgrade_radio_show(saved) == expected
