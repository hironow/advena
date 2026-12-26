from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID

import pytest

from src.database.firestore import db
from src.event_sourcing import workflows
from src.event_sourcing.entity.radio_show import RadioShow

COLLECTED_AT = datetime(2026, 12, 26, 15, 0, tzinfo=UTC)
FEED = """<rss version="2.0"><channel><title>NDL</title>
<lastBuildDate>Sat, 26 Dec 2026 09:00:00 +0900</lastBuildDate>
<item><title>Title</title><link>http://example.com/1</link>
<pubDate>Sat, 26 Dec 2026 09:00:00 +0900</pubDate></item>
</channel></rss>"""


@pytest.fixture(autouse=True)
def no_shows() -> None:
    for document in db.collection(RadioShow.__collection__).list_documents():
        document.delete()


@pytest.fixture
def fetched(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Replace every external call and record what is fetched from the NDL."""
    urls: list[str] = []

    def _fetch(url: str) -> str:
        urls.append(url)
        return FEED

    stored = SimpleNamespace(
        name="private/masterdata/m.json", public_url="http://example.com/stored"
    )
    monkeypatch.setattr(workflows, "get_now", lambda: COLLECTED_AT)
    monkeypatch.setattr(workflows, "get_closest_cached_rss_file", lambda *args: None)
    monkeypatch.setattr(workflows, "fetch_rss", _fetch)
    monkeypatch.setattr(workflows, "put_rss_xml_file", lambda **kwargs: stored)
    monkeypatch.setattr(workflows, "put_combined_json_file", lambda *args: stored)
    monkeypatch.setattr(workflows.time, "sleep", lambda seconds: None)
    return urls


def _collect(broadcasted_at: datetime | None = None) -> None:
    workflows.exec_fetch_rss_and_oai_pmh_workflow(
        "http://example.com/feed", "latest_all", "300", broadcasted_at
    )


def _shows() -> dict[str, dict[str, object]]:
    documents = db.collection(RadioShow.__collection__).stream()
    return {document.id: document.to_dict() for document in documents}


def test_a_collection_creates_the_show_of_the_day_it_ran(fetched: list[str]) -> None:
    _collect()

    shows = _shows()
    assert list(shows) == ["2026-12-27"]
    assert shows["2026-12-27"]["status"] == "creating"
    assert shows["2026-12-27"]["broadcasted_at"] == COLLECTED_AT


def test_a_requested_time_decides_the_day_of_the_show(fetched: list[str]) -> None:
    requested = datetime(2026, 12, 20, 3, 0, tzinfo=UTC)

    _collect(requested)

    shows = _shows()
    assert list(shows) == ["2026-12-20"]
    assert shows["2026-12-20"]["broadcasted_at"] == requested


def test_a_second_collection_of_a_day_fetches_and_creates_nothing(
    fetched: list[str],
) -> None:
    _collect()
    first = _shows()

    _collect()

    assert _shows() == first
    assert len(fetched) == 1


@pytest.mark.parametrize(
    "broadcasted_at",
    [
        datetime(2026, 12, 26, 15, 0, tzinfo=UTC),
        datetime(2026, 12, 27, 14, 59, 59, tzinfo=UTC),
    ],
)
def test_a_show_with_another_id_also_fills_its_day(
    fetched: list[str], broadcasted_at: datetime
) -> None:
    db.collection(RadioShow.__collection__).document("old-uuid").set(
        {"id": "old-uuid", "status": "created", "broadcasted_at": broadcasted_at}
    )

    _collect()

    assert list(_shows()) == ["old-uuid"]
    assert fetched == []


def test_a_show_of_the_next_day_does_not_fill_the_day(fetched: list[str]) -> None:
    next_day = datetime(2026, 12, 27, 15, 0, tzinfo=UTC)
    db.collection(RadioShow.__collection__).document("next").set(
        {"id": "next", "status": "created", "broadcasted_at": next_day}
    )

    _collect()

    assert set(_shows()) == {"next", "2026-12-27"}


def test_two_collections_of_a_day_never_share_a_masterdata_file(
    monkeypatch: pytest.MonkeyPatch, fetched: list[str]
) -> None:
    names: list[str] = []

    def _put(name: str, content: str) -> SimpleNamespace:
        names.append(name)
        return SimpleNamespace(name=f"private/masterdata/{name}.json")

    monkeypatch.setattr(workflows, "put_combined_json_file", _put)

    _collect()
    db.collection(RadioShow.__collection__).document("2026-12-27").delete()
    _collect()

    first, second = (name.split("_") for name in names)
    assert first[0] == second[0] == "2026-12-27"
    assert UUID(first[1]) != UUID(second[1])
    assert _shows()["2026-12-27"]["masterdata_blob_path"] == (
        f"private/masterdata/{names[1]}.json"
    )
