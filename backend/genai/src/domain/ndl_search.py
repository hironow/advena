from datetime import date
from urllib.parse import urlencode

# 国立国会図書館サーチの RSS フィード
RSS_URL_BASE = "https://ndlsearch.ndl.go.jp/rss/ndls/bib.xml"

# 検索用 API (OpenSearch)
# see: https://ndlsearch.ndl.go.jp/file/help/api/specifications/ndlsearch_api_20260925.pdf
OPENSEARCH_URL_BASE = "https://ndlsearch.ndl.go.jp/api/opensearch"
OPENSEARCH_MAX_COUNT = 500

# OAI-PMH
# 詳細データを取る用 metadataPrefix は dcndl (DC-NDL(RDF)) の方が詳細情報が多い
# 例: https://ndlsearch.ndl.go.jp/api/oaipmh?verb=GetRecord&metadataPrefix=oai_dc&identifier=oai:ndlsearch.ndl.go.jp:R100000137-I9784621310328
# 例: https://ndlsearch.ndl.go.jp/api/oaipmh?verb=GetRecord&metadataPrefix=dcndl&identifier=oai:ndlsearch.ndl.go.jp:R100000137-I9784621310328
# see: https://ndlsearch.ndl.go.jp/help/api/oai_pmh
OAI_PMH_URL_BASE = "https://ndlsearch.ndl.go.jp/api/oaipmh"

# 出版情報登録センター (JPRO)
# see: https://ndlsearch.ndl.go.jp/help/api/provider
JPRO_REPOSITORY = "R100000137"


def released_on(day: date) -> str:
    """その日に発売される紙の本を探す URL。月だけの記録も当たる。"""
    params = {
        "dpid": "jpro-book",
        "mediatype": "books",
        "from": day.isoformat(),
        "until": day.isoformat(),
        "cnt": str(OPENSEARCH_MAX_COUNT),
    }
    return f"{OPENSEARCH_URL_BASE}?{urlencode(params)}"


def latest_with_keywords(keywords: list[str], size: int = 100) -> str:
    """最新の資料をキーワードで検索するための URL を生成する
    期待する URL query string は:
    ?cs=bib&display=panel&from=0&size=20&keyword=AI%20LLM%20%E3%82%A8%E3%83%B3%E3%82%B8%E3%83%8B%E3%82%A2&f-ht=ndl&f-ht=library

    NOTE: keywordの順序で返り値は変わらないことを期待する
    """
    if size > 1000:
        size = 1000
    if size < 1:
        size = 1

    params: dict[str, str | list[str]] = {
        "cs": "bib",
        "display": "panel",
        "from": "0",
        "size": str(size),
        "sort": "published:desc",
        "f-ht": ["ndl", "library"],
        "f-repository": JPRO_REPOSITORY,
        "f-doc_style": ["digital", "paper"],
        "f-mt": ["dtbook", "dbook"],
        "keyword": keywords,  # リストをそのまま指定
    }
    query_string = urlencode(params, doseq=True)
    return f"{RSS_URL_BASE}?{query_string}"
