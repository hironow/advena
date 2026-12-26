import json
from datetime import datetime
from types import SimpleNamespace
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from src.event_sourcing import workflows

BROADCAST_DAY = datetime(2025, 2, 11, 9, 0, 0, tzinfo=ZoneInfo("Asia/Tokyo"))
NG_WORD = "成人向け"


def _masterdata(metadata: dict[str, object]) -> str:
    book = {
        "title": "Title",
        "summary": "Summary",
        "isbn": "1111",
        "jp_e_code": "",
        "link": "http://example.com/1",
        "thumbnail_link": "http://example.com/1.jpg",
        "published": BROADCAST_DAY.isoformat(),
        "metadata": metadata,
    }
    return json.dumps({"http://example.com/1": book})


@pytest.fixture
def datasets(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Replace every external call and record what the LLM is given."""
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
    monkeypatch.setattr(
        workflows.entity_radio_show, "publish", lambda *args, **kwargs: None
    )
    return given


def test_unsupported_metadata_is_logged_and_left_out(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    datasets: list[str],
) -> None:
    masterdata = _masterdata({"pages": 300})
    monkeypatch.setattr(workflows, "get_json_file", lambda path: masterdata)

    workflows.exec_run_agent_and_tts_workflow("show", "private/m.json", BROADCAST_DAY)

    assert "metadata に未対応の型が含まれています: 300" in caplog.messages
    assert datasets == ["1冊目 title:Title\nsummary:Summary\nmetadata:\n\n"]


def test_ng_words_do_not_reach_the_llm(
    monkeypatch: pytest.MonkeyPatch, datasets: list[str]
) -> None:
    masterdata = _masterdata({"value": ["エッセイ", NG_WORD]})
    monkeypatch.setattr(workflows, "get_json_file", lambda path: masterdata)

    workflows.exec_run_agent_and_tts_workflow("show", "private/m.json", BROADCAST_DAY)

    assert datasets == ["1冊目 title:Title\nsummary:Summary\nmetadata:\n\n"]


def test_published_books_carry_no_cover_image(
    monkeypatch: pytest.MonkeyPatch, datasets: list[str]
) -> None:
    published: list[list[dict[str, str]]] = []
    monkeypatch.setattr(workflows, "get_json_file", lambda path: _masterdata({}))
    monkeypatch.setattr(
        workflows.entity_radio_show,
        "publish",
        lambda _id, _audio, _script, books, broadcasted_at: published.append(
            [book.model_dump() for book in books]
        ),
    )

    workflows.exec_run_agent_and_tts_workflow("show", "private/m.json", BROADCAST_DAY)

    assert published == [
        [
            {
                "title": "Title",
                "url": "http://example.com/1",
                "isbn": "1111",
                "jp_e_code": "",
            }
        ]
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
        workflows.exec_run_agent_and_tts_workflow(
            "2025-02-11", "private/m.json", BROADCAST_DAY
        )

    script, audio, second_script, _ = signatures
    assert script == audio
    assert script != second_script
    show_id, unguessable = script.split("_")
    assert show_id == "2025-02-11"
    assert UUID(unguessable).version == 4
