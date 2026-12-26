from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

import src.main as main_module
from src.database.firestore import db
from src.domain.show_production import RECOVERY_AGE
from src.event_sourcing import workflows
from src.event_sourcing.entity.radio_show import RadioShow

NOW = datetime(2026, 12, 26, 15, 0, tzinfo=UTC)
SHOWS = db.collection(RadioShow.__collection__)


@pytest.fixture(autouse=True)
def no_shows(monkeypatch: pytest.MonkeyPatch) -> None:
    for document in SHOWS.list_documents():
        document.delete()
    monkeypatch.setattr(workflows, "get_now", lambda: NOW)


def _store(show_id: str, status: str, **fields: Any) -> None:
    SHOWS.document(show_id).set(
        {
            "id": show_id,
            "created_at": NOW - RECOVERY_AGE,
            "status": status,
            "masterdata_blob_path": "private/masterdata/m.json",
            **fields,
        }
    )


def _status(show_id: str) -> str:
    return SHOWS.document(show_id).get().to_dict()["status"]


@pytest.mark.parametrize("status", ["creating", "producing"])
def test_a_show_that_nobody_will_produce_any_more_becomes_failed(status: str) -> None:
    _store("show", status, generation=1, lease_expires_at=NOW)

    workflows.exec_recovery_workflow()

    show = SHOWS.document("show").get().to_dict()
    assert show["status"] == "failed"
    assert show["lease_expires_at"] is None
    assert show["updated_at"] == NOW


def test_shows_that_can_still_be_produced_or_are_finished_stay_as_they_are() -> None:
    young = NOW - RECOVERY_AGE + timedelta(seconds=1)
    _store("young", "creating", created_at=young)
    _store("held", "producing", lease_expires_at=NOW + timedelta(seconds=1))
    _store("created", "created")
    _store("skipped", "skipped")

    workflows.exec_recovery_workflow()

    assert {show.id: show.to_dict()["status"] for show in SHOWS.stream()} == {
        "young": "creating",
        "held": "producing",
        "created": "created",
        "skipped": "skipped",
    }


def test_an_unreadable_show_does_not_stop_the_recovery_of_the_others(
    caplog: pytest.LogCaptureFixture,
) -> None:
    SHOWS.document("a-broken").set({"id": "a-broken", "status": "creating"})
    _store("b-stuck", "creating")

    workflows.exec_recovery_workflow()

    assert _status("a-broken") == "creating"
    assert _status("b-stuck") == "failed"
    assert "a-broken" in caplog.text


def test_the_daily_collection_recovers_before_it_collects(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _store("stuck", "creating")
    seen: list[str] = []
    monkeypatch.setattr(
        main_module.workflows,
        "exec_fetch_rss_and_oai_pmh_workflow",
        lambda *args: seen.append(_status("stuck")),
    )

    response = TestClient(main_module.app).post(
        "/async_task", json={"kind": "latest_all"}
    )

    assert response.status_code == 204
    assert seen == ["failed"]
