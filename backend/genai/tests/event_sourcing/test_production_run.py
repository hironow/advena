import json
from datetime import datetime
from types import SimpleNamespace
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from src.database.firestore import db
from src.event_sourcing import workflows

BROADCAST_DAY = datetime(2025, 2, 11, 9, 0, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
NG_WORD = "成人向け"
SHOW = db.collection("radio_shows").document("2025-02-11")


def _masterdata(metadata: dict[str, object]) -> str:
    book = {
        "title": "Title",
        "isbn": "1111",
        "jp_e_code": "",
        "link": "http://example.com/1",
        "thumbnail_link": "http://example.com/1.jpg",
        "released": "2025-02-11",
        "metadata": metadata,
    }
    return json.dumps({"http://example.com/1": book})


@pytest.fixture
def datasets(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Replace every external call and record what the LLM is given."""
    SHOW.set(
        {
            "id": "2025-02-11",
            "created_at": BROADCAST_DAY,
            "status": "producing",
            "generation": 1,
            "masterdata_blob_path": "private/m.json",
        }
    )
    given: list[str] = []

    def _call_agent(dataset: str) -> str:
        given.append(dataset)
        return "<script>hello</script>"

    stored = SimpleNamespace(public_url="http://example.com/stored")
    recorded = SimpleNamespace(audio_content=b"mp3")
    monkeypatch.setattr(workflows.agent, "call_agent_with_dataset", _call_agent)
    monkeypatch.setattr(workflows.tts_google, "synthesize", lambda text: recorded)
    monkeypatch.setattr(workflows, "put_tts_script_file", lambda *args: stored)
    monkeypatch.setattr(workflows, "put_tts_audio_file", lambda *args: stored)
    return given


def _produce(generation: int = 1, broadcasted_at: datetime = BROADCAST_DAY) -> bool:
    return workflows.exec_run_agent_and_tts_workflow(
        "2025-02-11", generation, "private/m.json", broadcasted_at
    )


def test_unsupported_metadata_is_logged_and_left_out(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    datasets: list[str],
) -> None:
    masterdata = _masterdata({"pages": 300})
    monkeypatch.setattr(workflows, "get_json_file", lambda path: masterdata)

    _produce()

    assert "metadata に未対応の型が含まれています: 300" in caplog.messages
    assert datasets == ["1冊目 title:Title\nmetadata:\n\n"]


def test_ng_words_do_not_reach_the_llm(
    monkeypatch: pytest.MonkeyPatch, datasets: list[str]
) -> None:
    masterdata = _masterdata({"value": ["エッセイ", NG_WORD]})
    monkeypatch.setattr(workflows, "get_json_file", lambda path: masterdata)

    _produce()

    assert datasets == ["1冊目 title:Title\nmetadata:\n\n"]


def test_published_books_carry_no_cover_image(
    monkeypatch: pytest.MonkeyPatch, datasets: list[str]
) -> None:
    monkeypatch.setattr(workflows, "get_json_file", lambda path: _masterdata({}))

    _produce()

    assert SHOW.get().to_dict()["books"] == [
        {
            "title": "Title",
            "url": "http://example.com/1",
            "isbn": "1111",
            "jp_e_code": "",
        }
    ]


def test_public_files_cannot_be_guessed_from_the_day(
    monkeypatch: pytest.MonkeyPatch, datasets: list[str]
) -> None:
    signatures: list[str] = []

    def _put(signature: str, content: object) -> SimpleNamespace:
        signatures.append(signature)
        return SimpleNamespace(public_url=f"http://example.com/{signature}")

    monkeypatch.setattr(workflows, "get_json_file", lambda path: _masterdata({}))
    monkeypatch.setattr(workflows, "put_tts_script_file", _put)
    monkeypatch.setattr(workflows, "put_tts_audio_file", _put)

    for _ in range(2):
        _produce()

    script, audio, second_script, _ = signatures
    assert script == audio
    assert script != second_script
    show_id, unguessable = script.split("_")
    assert show_id == "2025-02-11"
    assert UUID(unguessable).version == 4


def test_a_finished_run_publishes_the_show(
    monkeypatch: pytest.MonkeyPatch, datasets: list[str]
) -> None:
    monkeypatch.setattr(workflows, "get_json_file", lambda path: _masterdata({}))

    assert _produce() is True

    show = SHOW.get().to_dict()
    assert show["status"] == "created"
    assert show["audio_url"] == "http://example.com/stored"
    assert show["broadcasted_at"] == BROADCAST_DAY


def test_a_run_that_lost_its_right_publishes_nothing(
    monkeypatch: pytest.MonkeyPatch, datasets: list[str]
) -> None:
    monkeypatch.setattr(workflows, "get_json_file", lambda path: _masterdata({}))
    SHOW.update({"generation": 2})
    held = SHOW.get().to_dict()

    assert _produce(generation=1) is False

    assert SHOW.get().to_dict() == held


def test_a_day_without_books_is_skipped_without_asking_the_llm(
    monkeypatch: pytest.MonkeyPatch, datasets: list[str]
) -> None:
    monkeypatch.setattr(workflows, "get_json_file", lambda path: "{}")

    assert _produce() is True

    assert SHOW.get().to_dict()["status"] == "skipped"
    assert datasets == []


def test_master_data_without_release_dates_is_refused(
    monkeypatch: pytest.MonkeyPatch, datasets: list[str]
) -> None:
    masterdata = _masterdata({}).replace('"released"', '"published"')
    monkeypatch.setattr(workflows, "get_json_file", lambda path: masterdata)

    with pytest.raises(ValueError, match="released"):
        _produce()

    assert datasets == []
