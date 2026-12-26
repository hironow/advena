from typing import Any

import pytest

from src.domain.user_document import is_added, upgrade_keyword, upgrade_user


@pytest.mark.parametrize(
    ("status", "expected"), [("created", True), ("creating", False), (None, False)]
)
def test_is_added(status: str | None, expected: bool) -> None:
    assert is_added(status) is expected


NEW_USER_FIELDS = {
    "updated_at": None,
    "last_signed_in": None,
    "continuous_login_count": 0,
    "login_count": 0,
    "name": "Default Name",
}


@pytest.mark.parametrize("saved", [{}, {"version": 0}])
def test_upgrade_user_fills_a_document_without_a_version(saved: dict[str, Any]) -> None:
    assert upgrade_user({"id": "u", "status": "creating", **saved}) == {
        "id": "u",
        "status": "created",
        "version": 2,
        **NEW_USER_FIELDS,
    }


def test_upgrade_user_keeps_what_was_saved() -> None:
    saved = {
        "status": "created",
        "updated_at": "then",
        "last_signed_in": "then",
        "continuous_login_count": 3,
        "login_count": 4,
        "name": "Name",
    }

    assert upgrade_user(saved) == {**saved, "version": 2}


def test_upgrade_user_from_version_1_only_adds_the_name() -> None:
    assert upgrade_user({"version": 1, "status": "creating"}) == {
        "version": 2,
        "status": "creating",
        "name": "Default Name",
    }


@pytest.mark.parametrize("version", [2, 3])
def test_upgrade_user_leaves_a_current_document(version: int) -> None:
    saved = {"version": version, "status": "creating"}

    assert upgrade_user(saved) == saved


def test_upgrade_user_does_not_change_its_argument() -> None:
    saved = {"status": "creating"}

    upgrade_user(saved)

    assert saved == {"status": "creating"}


@pytest.mark.parametrize(
    ("saved", "expected"),
    [
        ({"text": "AI"}, {"text": "AI", "updated_at": None, "version": 1}),
        ({"version": 0, "updated_at": "then"}, {"updated_at": "then", "version": 1}),
        ({"version": 1}, {"version": 1}),
    ],
)
def test_upgrade_keyword(saved: dict[str, Any], expected: dict[str, Any]) -> None:
    assert upgrade_keyword(saved) == expected
