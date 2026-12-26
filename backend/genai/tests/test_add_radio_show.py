import json
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

import src.main as main_module
from src.database.firestore import db

SHOW_ID = "2026-12-26"
NOW = datetime(2026, 12, 26, 3, 0, tzinfo=UTC)
SHOW = db.collection("radio_shows").document(SHOW_ID)

client = TestClient(main_module.app)


@pytest.fixture(autouse=True)
def plain_events(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        main_module, "from_http", lambda headers, body: json.loads(body)
    )
    monkeypatch.setattr(main_module.utils, "get_now", lambda: NOW)


@pytest.fixture
def produced(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Replace the production run and record the generations that ran."""
    generations: list[int] = []

    def _produce(radio_show_id: str, generation: int, *args: object) -> bool:
        generations.append(generation)
        return True

    monkeypatch.setattr(
        main_module.workflows, "exec_run_agent_and_tts_workflow", _produce
    )
    return generations


def _store(status: str, **fields: Any) -> None:
    SHOW.set(
        {
            "id": SHOW_ID,
            "created_at": NOW,
            "status": status,
            "masterdata_blob_path": "private/masterdata/m.json",
            "broadcasted_at": NOW,
            **fields,
        }
    )


def _deliver() -> int:
    event = {"id": "event", "document": f"radio_shows/{SHOW_ID}"}
    return client.post("/add_radio_show", json=event).status_code


def test_a_waiting_show_is_produced(produced: list[int]) -> None:
    _store("creating")

    assert _deliver() == 204
    assert produced == [1]


@pytest.mark.parametrize("status", ["created", "skipped", "failed"])
def test_a_finished_show_is_not_produced_again(
    produced: list[int], status: str
) -> None:
    _store(status)

    assert _deliver() == 204
    assert produced == []


def test_a_delivery_during_a_run_asks_for_another_delivery(
    produced: list[int],
) -> None:
    _store("producing", generation=1, lease_expires_at=NOW + timedelta(seconds=1))

    assert _deliver() == 409
    assert produced == []


def test_the_next_delivery_produces_after_a_failed_run(
    monkeypatch: pytest.MonkeyPatch, produced: list[int]
) -> None:
    _store("creating")
    with monkeypatch.context() as broken:

        def _fail(*args: object) -> bool:
            raise ValueError("the speech service failed")

        broken.setattr(main_module.workflows, "exec_run_agent_and_tts_workflow", _fail)
        assert _deliver() == 500

    assert _deliver() == 204
    assert produced == [2]


def test_a_run_that_lost_its_right_asks_for_another_delivery(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _store("creating")
    monkeypatch.setattr(
        main_module.workflows, "exec_run_agent_and_tts_workflow", lambda *args: False
    )

    assert _deliver() == 409
