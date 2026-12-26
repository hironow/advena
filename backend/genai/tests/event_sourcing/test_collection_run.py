import io
import json
from datetime import UTC, date, datetime
from types import SimpleNamespace
from uuid import UUID

import pytest

from src.database.firestore import db
from src.domain.ndl_search import released_on
from src.event_sourcing import workflows
from src.event_sourcing.entity.radio_show import RadioShow

COLLECTED_AT = datetime(2026, 12, 26, 15, 0, tzinfo=UTC)
LINK = "https://ndlsearch.ndl.go.jp/books/R100000137-I978404660873"


def _search_result(issued: list[str], hits: int | None = None) -> str:
    items = "".join(
        f"<item><title>Book {n}</title><link>{LINK}{n}</link>"
        f"<dcterms:issued>{day}</dcterms:issued></item>"
        for n, day in enumerate(issued)
    )
    return f"""<rss xmlns:openSearch="http://a9.com/-/spec/opensearchrss/1.0/"
 xmlns:dcterms="http://purl.org/dc/terms/" version="2.0"><channel>
<openSearch:totalResults>{len(issued) if hits is None else hits}</openSearch:totalResults>
{items}</channel></rss>"""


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
        return _search_result(["2026-12-27"])

    stored = SimpleNamespace(
        name="private/masterdata/m.json", public_url="http://example.com/stored"
    )
    monkeypatch.setattr(workflows, "get_now", lambda: COLLECTED_AT)
    monkeypatch.setattr(workflows, "fetch_rss", _fetch)
    monkeypatch.setattr(
        workflows, "get_closest_cached_oai_pmh_file", lambda *args: None
    )
    monkeypatch.setattr(
        workflows, "get_metadata_by_isbn", lambda isbn: {"title": [isbn]}
    )
    monkeypatch.setattr(workflows, "put_oai_pmh_json", lambda *args: stored)
    monkeypatch.setattr(workflows, "put_combined_json_file", lambda *args: stored)
    monkeypatch.setattr(workflows.time, "sleep", lambda seconds: None)
    return urls


@pytest.fixture
def masterdata(monkeypatch: pytest.MonkeyPatch, fetched: list[str]) -> list[str]:
    """Record the master data that a collection stores."""
    contents: list[str] = []

    def _put(name: str, content: str) -> SimpleNamespace:
        contents.append(content)
        return SimpleNamespace(name=f"private/masterdata/{name}.json")

    monkeypatch.setattr(workflows, "put_combined_json_file", _put)
    return contents


def _collect(broadcasted_at: datetime | None = None, size: int = 300) -> None:
    workflows.exec_fetch_rss_and_oai_pmh_workflow(size, broadcasted_at)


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

    assert fetched == [released_on(date(2026, 12, 20))]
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


def test_a_collection_stores_the_books_released_on_the_day_of_the_show(
    monkeypatch: pytest.MonkeyPatch, masterdata: list[str]
) -> None:
    answer = _search_result(["2026-12-27", "2026-12", "2026-12-26", "2026-12-27"])
    monkeypatch.setattr(workflows, "fetch_rss", lambda url: answer)

    _collect()

    assert json.loads(masterdata[0]) == {
        f"{LINK}{n}": {
            "title": f"Book {n}",
            "isbn": f"978404660873{n}",
            "jp_e_code": "",
            "link": f"{LINK}{n}",
            "released": "2026-12-27",
            "metadata": {"title": [f"978404660873{n}"]},
        }
        for n in (0, 3)
    }


def test_a_collection_stores_at_most_size_books(
    monkeypatch: pytest.MonkeyPatch, masterdata: list[str]
) -> None:
    answer = _search_result(["2026-12-27"] * 3)
    monkeypatch.setattr(workflows, "fetch_rss", lambda url: answer)

    _collect(size=2)

    assert list(json.loads(masterdata[0])) == [f"{LINK}0", f"{LINK}1"]


@pytest.mark.parametrize(("hits", "warned"), [(1, False), (2, True)])
def test_hits_that_the_ndl_did_not_return_are_logged(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    fetched: list[str],
    hits: int,
    warned: bool,
) -> None:
    answer = _search_result(["2026-12-27"], hits=hits)
    monkeypatch.setattr(workflows, "fetch_rss", lambda url: answer)

    _collect()

    warnings = [r.message for r in caplog.records if r.levelname == "WARNING"]
    assert warnings == (["NDL は 2 件のうち 1 件だけを返しました。"] if warned else [])


@pytest.mark.parametrize(
    ("code", "cache_dir"), [("9784046608730", "isbn"), ("0" * 20, "jp_e_code")]
)
@pytest.mark.parametrize("is_cached", [True, False])
def test_a_collection_asks_the_ndl_only_for_metadata_that_is_not_cached(
    monkeypatch: pytest.MonkeyPatch,
    masterdata: list[str],
    code: str,
    cache_dir: str,
    is_cached: bool,
) -> None:
    link = f"https://ndlsearch.ndl.go.jp/books/R100000137-I{code}"
    answer = _search_result(["2026-12-27"]).replace(f"{LINK}0", link)
    monkeypatch.setattr(workflows, "fetch_rss", lambda url: answer)
    cached = {(code, cache_dir): b'{"from": "cache"}'} if is_cached else {}
    monkeypatch.setattr(
        workflows,
        "get_closest_cached_oai_pmh_file",
        lambda *key: io.BytesIO(cached[key]) if key in cached else None,
    )
    for kind in ("isbn", "jp_e_code"):
        monkeypatch.setattr(
            workflows,
            f"get_metadata_by_{kind}",
            lambda asked, kind=kind: {"from": f"NDL {kind} {asked}"},
        )
    stored: list[tuple[str, ...]] = []

    def _put(*args: str) -> SimpleNamespace:
        stored.append(args)
        return SimpleNamespace(public_url="http://example.com/stored")

    monkeypatch.setattr(workflows, "put_oai_pmh_json", _put)

    _collect()

    from_ndl = {"from": f"NDL {cache_dir} {code}"}
    metadata = json.loads(masterdata[0])[link]["metadata"]
    assert metadata == ({"from": "cache"} if is_cached else from_ndl)
    assert [(key, where, json.loads(body)) for key, where, body in stored] == (
        [] if is_cached else [(code, cache_dir, from_ndl)]
    )
