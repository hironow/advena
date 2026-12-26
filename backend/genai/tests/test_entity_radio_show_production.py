from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from src.database.firestore import db
from src.domain.show_production import LEASE, ProductionRefusal, ProductionRight
from src.event_sourcing.entity import radio_show as entity_radio_show

SHOW_ID = "2026-12-26"
NOW = datetime(2026, 12, 26, 3, 0, tzinfo=UTC)
SHOW = db.collection(entity_radio_show.RadioShow.__collection__).document(SHOW_ID)


@pytest.fixture(autouse=True)
def waiting_show() -> None:
    SHOW.set(
        {
            "id": SHOW_ID,
            "created_at": NOW,
            "status": "creating",
            "masterdata_blob_path": "private/masterdata/m.json",
            "broadcasted_at": NOW,
        }
    )


def _show() -> dict[str, Any]:
    return SHOW.get().to_dict()


def test_taking_the_right_is_recorded_in_the_show() -> None:
    right = entity_radio_show.take_production_right(SHOW_ID, NOW)

    assert right == ProductionRight(generation=1, lease_expires_at=NOW + LEASE)
    show = _show()
    assert show["status"] == "producing"
    assert show["generation"] == 1
    assert show["lease_expires_at"] == NOW + LEASE


def test_a_held_right_cannot_be_taken() -> None:
    entity_radio_show.take_production_right(SHOW_ID, NOW)
    held = _show()

    second = entity_radio_show.take_production_right(
        SHOW_ID, NOW + LEASE - timedelta(seconds=1)
    )

    assert second is ProductionRefusal.HELD
    assert _show() == held


def test_the_right_can_be_taken_again_after_the_lease() -> None:
    entity_radio_show.take_production_right(SHOW_ID, NOW)

    second = entity_radio_show.take_production_right(SHOW_ID, NOW + LEASE)

    assert second == ProductionRight(generation=2, lease_expires_at=NOW + 2 * LEASE)


def test_a_returned_right_can_be_taken_at_once() -> None:
    entity_radio_show.take_production_right(SHOW_ID, NOW)

    assert entity_radio_show.return_production_right(SHOW_ID, 1) is True

    assert _show()["status"] == "producing"
    assert entity_radio_show.take_production_right(SHOW_ID, NOW) == ProductionRight(
        generation=2, lease_expires_at=NOW + LEASE
    )


def test_a_show_without_books_is_skipped_for_good() -> None:
    entity_radio_show.take_production_right(SHOW_ID, NOW)

    assert entity_radio_show.skip(SHOW_ID, 1) is True

    show = _show()
    assert show["status"] == "skipped"
    assert show["lease_expires_at"] is None
    assert (
        entity_radio_show.take_production_right(SHOW_ID, NOW)
        is ProductionRefusal.FINISHED
    )


def test_a_lost_right_can_neither_be_returned_nor_skip_the_show() -> None:
    entity_radio_show.take_production_right(SHOW_ID, NOW)
    entity_radio_show.take_production_right(SHOW_ID, NOW + LEASE)
    held = _show()

    assert entity_radio_show.return_production_right(SHOW_ID, 1) is False
    assert entity_radio_show.skip(SHOW_ID, 1) is False
    assert _show() == held


def test_a_deleted_show_cannot_be_skipped() -> None:
    entity_radio_show.take_production_right(SHOW_ID, NOW)
    SHOW.delete()

    assert entity_radio_show.skip(SHOW_ID, 1) is False
    assert not SHOW.get().exists
