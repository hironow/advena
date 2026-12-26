import json
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

import src.main as main_module
from src.database.firestore import db
from src.event_sourcing import workflows
from src.main import KIND_LATEST_ALL, KIND_LATEST_WITH_KEYWORDS_BY_USER


# cloudevnts からのリクエストボディを dict に変換する関数をモックする
@pytest.fixture(autouse=True)
def patch_from_http(monkeypatch):
    def fake_from_http(headers, body):
        # テストでは、リクエストボディの JSON をそのまま dict として扱う
        return json.loads(body)

    monkeypatch.setattr(main_module, "from_http", fake_from_http)


# /async_task 内で利用されるワークフロー関数をパッチする
@pytest.fixture(autouse=True)
def patch_exec_fetch_workflow(monkeypatch):
    def fake_exec_fetch_rss_and_oai_pmh_workflow(size, broadcasted_at):
        # ダミー処理（実際のワークフロー処理は行わない）
        return None

    monkeypatch.setattr(
        main_module.workflows,
        "exec_fetch_rss_and_oai_pmh_workflow",
        fake_exec_fetch_rss_and_oai_pmh_workflow,
    )


# /add_radio_show 内で利用されるワークフロー関数をパッチする
@pytest.fixture(autouse=True)
def patch_exec_run_agent_workflow(monkeypatch):
    def fake_exec_run_agent_and_tts_workflow(
        radio_show_id, generation, masterdata_blob_path, broadcasted_at
    ):
        # ダミー処理
        return True

    monkeypatch.setattr(
        main_module.workflows,
        "exec_run_agent_and_tts_workflow",
        fake_exec_run_agent_and_tts_workflow,
    )


# tests for endpoints
client = TestClient(main_module.app)


def test_add_user(monkeypatch):
    # given
    dummy_id = str(uuid4())
    # ユーザードキュメントは空ではなく、何かしらのフィールドを入れて作成する
    user_doc = db.collection("users").document(dummy_id)
    user_doc.set({"status": "creating"})

    # when
    payload = {"id": "event1", "document": "users/" + dummy_id}
    response = client.post(
        "/add_user",
        data=json.dumps(payload),
        headers={"Content-Type": "application/json"},
    )

    # then
    assert response.status_code == 204


def test_add_radio_show(monkeypatch):
    # given
    dummy_id = str(uuid4())
    # ラジオ番組ドキュメントは空ではなく、何かしらのフィールドを入れて作成する
    radio_show_doc = db.collection("radio_shows").document(dummy_id)
    radio_show_doc.set(
        {
            "id": dummy_id,
            "created_at": datetime.now(),
            "status": "creating",
            "masterdata_blob_path": "dummy/path",
            "broadcasted_at": datetime.now(),
        }
    )

    # when
    payload = {"id": "event1", "document": "radio_shows/" + dummy_id}
    response = client.post(
        "/add_radio_show",
        data=json.dumps(payload),
        headers={"Content-Type": "application/json"},
    )

    # then
    assert response.status_code == 204


@pytest.mark.parametrize(
    ("broadcasted_at", "expected"),
    [
        (
            datetime(2026, 12, 20, 3, 0, tzinfo=UTC),
            datetime(2026, 12, 20, 3, 0, tzinfo=UTC),
        ),
        (None, datetime(2026, 12, 26, 3, 0, tzinfo=UTC)),
    ],
)
def test_add_radio_show_produces_for_the_stored_day(
    monkeypatch, broadcasted_at, expected
):
    """
    日付を ID に持つ番組を、保存した日時（無ければ収集した日時）の番組として制作することを検証する
    """
    # given
    db.collection("radio_shows").document("2026-12-26").set(
        {
            "id": "2026-12-26",
            "created_at": datetime(2026, 12, 26, 3, 0, tzinfo=UTC),
            "status": "creating",
            "masterdata_blob_path": "dummy/path",
            "broadcasted_at": broadcasted_at,
        }
    )
    produced: list[tuple[Any, ...]] = []

    def fake_produce(*args):
        produced.append(args)
        return True

    monkeypatch.setattr(workflows, "exec_run_agent_and_tts_workflow", fake_produce)

    # when
    response = client.post(
        "/add_radio_show",
        json={"id": "event1", "document": "radio_shows/2026-12-26"},
    )

    # then
    assert response.status_code == 204
    assert produced == [("2026-12-26", 1, "dummy/path", expected)]


def test_async_task_latest_all(monkeypatch):
    """
    KIND_LATEST_ALLのリクエストを送信し、204(No Content)が返ることを検証する
    """
    payload = {"kind": KIND_LATEST_ALL, "data": {"example_key": "example_value"}}
    response = client.post("/async_task", json=payload)
    assert response.status_code == 204


def test_async_task_latest_with_keywords_by_user(monkeypatch):
    """
    KIND_LATEST_WITH_KEYWORDS_BY_USERのリクエストを送信し、204(No Content)が返ることを検証する
    """
    payload = {
        "kind": KIND_LATEST_WITH_KEYWORDS_BY_USER,
        "data": {"user_id": 42, "keywords": ["fastapi", "pytest"]},
    }
    response = client.post("/async_task", json=payload)
    assert response.status_code == 204


def test_async_task_without_optional_data(monkeypatch):
    """
    オプション項目であるdataを省略した場合でも、バリデーションエラーが発生せず204が返ることを検証する
    """
    payload = {
        "kind": KIND_LATEST_ALL
        # dataは省略可能
    }
    response = client.post("/async_task", json=payload)
    assert response.status_code == 204


def test_async_task_invalid_payload(monkeypatch):
    """
    必須項目であるkindがない場合は、リクエストボディのバリデーションエラー(422)が発生することを検証する
    """
    payload = {"data": {"some": "data"}}
    response = client.post("/async_task", json=payload)
    assert response.status_code == 422  # Unprocessable Entity


@pytest.mark.parametrize(
    "broadcasted_at_str, expected_dt, desc",
    [
        # タイムゾーン指定なしの場合：そのまま UTC として解釈
        (
            "2025-02-09T12:34:56",
            datetime.fromisoformat("2025-02-09T12:34:56").replace(
                tzinfo=ZoneInfo("UTC")
            ),
            "naiveな日時はUTCとして解釈",
        ),
        # 明示的に UTC 指定の場合
        (
            "2025-02-09T12:34:56+00:00",
            datetime.fromisoformat("2025-02-09T12:34:56+00:00").astimezone(
                ZoneInfo("UTC")
            ),
            "UTC指定の日時",
        ),
        # JST指定の場合：正しくUTCに変換されるべき（12:34:56 JST -> 03:34:56 UTC）
        (
            "2025-02-09T12:34:56+09:00",
            datetime.fromisoformat("2025-02-09T12:34:56+09:00").astimezone(
                ZoneInfo("UTC")
            ),
            "JST指定の日時がUTCに変換される",
        ),
    ],
)
def test_async_task_broadcasted_at_timezones(
    monkeypatch, broadcasted_at_str, expected_dt, desc
):
    """
    broadcasted_at に対して、タイムゾーン指定の有無や JST指定の場合に正しくUTCに変換されるか検証するテスト
    """
    workflow_calls: list[Any] = []

    def dummy_exec_fetch_rss_and_oai_pmh_workflow(size, broadcasted_at):
        workflow_calls.append(broadcasted_at)

    # ワークフロー実行部分をモックする
    monkeypatch.setattr(
        workflows,
        "exec_fetch_rss_and_oai_pmh_workflow",
        dummy_exec_fetch_rss_and_oai_pmh_workflow,
    )

    request_body = {
        "kind": "latest_all",  # 実装側の定数と合わせる必要があります
        "data": {"broadcasted_at": broadcasted_at_str},
    }

    response = client.post("/async_task", json=request_body)
    assert response.status_code == 204, f"エンドポイント呼び出し失敗: {desc}"
    assert len(workflow_calls) == 1, f"ワークフローが呼ばれていません: {desc}"
    # 実際に渡された datetime が期待通り（UTC変換済み）であることを検証
    assert workflow_calls[0] == expected_dt, (
        f"{desc} のテストで、期待値と一致しません。"
    )


@pytest.mark.parametrize(("data", "expected"), [(None, 300), ({"size": 50}, 50)])
def test_async_task_passes_the_number_of_books(monkeypatch, data, expected):
    sizes: list[int] = []
    monkeypatch.setattr(
        workflows,
        "exec_fetch_rss_and_oai_pmh_workflow",
        lambda size, broadcasted_at: sizes.append(size),
    )

    response = client.post("/async_task", json={"kind": KIND_LATEST_ALL, "data": data})

    assert response.status_code == 204
    assert sizes == [expected]
