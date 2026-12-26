<!-- 生成物。`just generate` が `Glossary/*.lean` から作る。手で編集しない。 -->

# 実装との対応

各用語が実装のどこに当たるか。対応が切れると `just check` が落ちる。

## advena 新刊ラジオ

| 用語 | ID | ファイル | そこにあるべき文字列 |
|---|---|---|---|
| 新刊書誌フィード | `ndlFeed` | `backend/genai/src/domain/ndl_search.py` | `def released_on` |
| 新刊書誌フィード | `ndlFeed` | `backend/genai/src/domain/ndl_search.py` | `OPENSEARCH_MAX_COUNT = 500` |
| 新刊書誌フィード | `ndlFeed` | `backend/genai/src/book/feed.py` | `httpx.get(url, timeout=300)` |
| フィード項目 | `feedItem` | `backend/genai/src/domain/feed_item.py` | `class FeedItem(BaseModel)` |
| フィード項目 | `feedItem` | `backend/genai/src/domain/feed_item.py` | `def read_feed_item` |
| 発売日 | `releaseDate` | `backend/genai/src/domain/feed_item.py` | `def _release_date(issued: str)` |
| 発売日 | `releaseDate` | `backend/genai/src/book/feed.py` | `ISSUED = "{http://purl.org/dc/terms/}issued"` |
| 発売日 | `releaseDate` | `backend/genai/src/book/feed.py` | あってはならない: `pubDate` |
| 書誌メタデータ | `bibMetadata` | `backend/genai/src/book/oai_pmh.py` | `def get_metadata_by_isbn` |
| 書誌メタデータ | `bibMetadata` | `backend/genai/src/book/oai_pmh.py` | `def get_metadata_by_jp_e_code` |
| 書誌メタデータ | `bibMetadata` | `backend/genai/src/domain/bib_metadata.py` | `def bib_code(` |
| 書誌メタデータ | `bibMetadata` | `backend/genai/src/domain/bib_metadata.py` | `def newest_usable_cache(` |
| 書影 | `coverImage` | `backend/genai/src/event_sourcing/entity/radio_show.py` | あってはならない: `thumbnail_url` |
| 書影 | `coverImage` | `frontend/web/components/shelf/Bookshelf.tsx` | あってはならない: `thumbnail_url` |
| 結合マスタデータ | `masterdata` | `backend/genai/src/domain/feed_item.py` | `def books_released_on(` |
| 結合マスタデータ | `masterdata` | `backend/genai/src/domain/collection_request.py` | `DEFAULT_SIZE = 300` |
| 結合マスタデータ | `masterdata` | `backend/genai/src/blob/storage.py` | `MASTERDATA_DIR = f"{PRIVATE_DIR}/masterdata"` |
| 結合マスタデータ | `masterdata` | `backend/genai/src/event_sourcing/workflows.py` | `masterdata_name = f"{day}_{new_id()}"` |
| 収集実行 | `collectionRun` | `backend/genai/src/main.py` | `KIND_LATEST_ALL = "latest_all"` |
| 収集実行 | `collectionRun` | `backend/genai/src/event_sourcing/workflows.py` | `def exec_fetch_rss_and_oai_pmh_workflow` |
| 収集実行 | `collectionRun` | `backend/genai/src/event_sourcing/workflows.py` | `if entity_radio_show.any_broadcasted_between(` |
| 収集実行 | `collectionRun` | `backend/genai/src/event_sourcing/workflows.py` | `creating = entity_radio_show.new(` |
| 番組対象日 | `broadcastDay` | `backend/genai/src/domain/show_production.py` | `def broadcast_day(` |
| 番組対象日 | `broadcastDay` | `backend/genai/src/main.py` | `broadcast_time(doc.broadcasted_at, doc.created_at)` |
| 番組対象日 | `broadcastDay` | `backend/genai/src/event_sourcing/workflows.py` | `read_feed(fetch_rss(released_on(day)))` |
| 番組対象日 | `broadcastDay` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `broadcasted_at: datetime | None = None` |
| 放送枠 | `broadcastSlot` | `docs/zenn-article.md` | `ラジオ番組の提供は1日1回のみです` |
| 放送枠 | `broadcastSlot` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `def _create_in_transaction(` |
| 番組文書 | `radioShow` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `class RadioShow(RadioShowId)` |
| 番組文書 | `radioShow` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `__collection__ = "radio_shows"` |
| 番組文書 | `radioShow` | `backend/genai/src/event_sourcing/workflows.py` | `entity_radio_show.new(day.isoformat(), result_blob.name, show_time)` |
| 制作待ち | `showCreating` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `Literal["creating"]` |
| 制作待ち | `showCreating` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `status="creating"` |
| 文書作成イベント | `docCreatedEvent` | `scripts/bind-eventarc-invoke.sh` | `--event-filters="type=google.cloud.firestore.document.v1.created"` |
| 文書作成イベント | `docCreatedEvent` | `scripts/bind-eventarc-invoke.sh` | `--destination-run-path="/${ADD_RADIO_SHOW_PATH}"` |
| 文書作成イベント | `docCreatedEvent` | `scripts/update-eventarc-trigger.sh` | `--ack-deadline 300` |
| 再配信 | `redelivery` | `scripts/update-eventarc-trigger.sh` | `--min-retry-delay 300` |
| 再配信 | `redelivery` | `scripts/update-eventarc-trigger.sh` | `--max-retry-delay 600` |
| 配信打ち切り | `deadLetter` | `scripts/update-eventarc-trigger.sh` | `--dead-letter-topic $DEAD_LETTER_TOPIC` |
| 配信打ち切り | `deadLetter` | `scripts/update-eventarc-trigger.sh` | あってはならない: `--max-delivery-attempts` |
| 配信打ち切り | `deadLetter` | `scripts/bind-eventarc-invoke.sh` | `subscriptionは手動で作成する` |
| 番組台本 | `showScript` | `backend/genai/src/blob/storage.py` | `blob_path = f"{RADIO_SHOW_SCRIPT_DIR}/{signature}.txt"` |
| 番組台本 | `showScript` | `backend/genai/src/event_sourcing/workflows.py` | `script_blob = put_tts_script_file(signature, script)` |
| 番組台本 | `showScript` | `backend/genai/src/domain/show_script.py` | `def extract_script_block` |
| 番組音声 | `showAudio` | `backend/genai/src/blob/storage.py` | `blob_path = f"{RADIO_SHOW_AUDIO_DIR}/{signature}.mp3"` |
| 番組音声 | `showAudio` | `backend/genai/src/event_sourcing/workflows.py` | `audio_blob = put_tts_audio_file(signature, bs)` |
| 番組音声 | `showAudio` | `backend/genai/src/tts/google.py` | `VOICE_NAME = "ja-JP-Neural2-B"` |
| 制作実行 | `productionRun` | `backend/genai/src/main.py` | `right = entity_radio_show.take_production_right(radio_show_id, now)` |
| 制作実行 | `productionRun` | `backend/genai/src/main.py` | `finished = workflows.exec_run_agent_and_tts_workflow(` |
| 制作実行 | `productionRun` | `backend/genai/src/event_sourcing/workflows.py` | `def exec_run_agent_and_tts_workflow` |
| 制作実行 | `productionRun` | `backend/genai/Dockerfile.prd` | `"uvicorn", "src.main:app", "--host"` |
| 該当なし | `noItemsDay` | `backend/genai/src/event_sourcing/workflows.py` | `if must_skip(len(mst_map)):` |
| 該当なし | `noItemsDay` | `backend/genai/src/event_sourcing/workflows.py` | `return entity_radio_show.skip(radio_show_id, generation)` |
| 該当なし | `noItemsDay` | `frontend/web/components/sidebar-history.tsx` | `新刊が見つかりませんでした` |
| 該当なし | `noItemsDay` | `docs/zenn-article.md` | `新規出版がない日は提供されません` |
| 公開済み番組 | `publishedShow` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `"status": "created"` |
| 公開済み番組 | `publishedShow` | `frontend/web/lib/domain/show-list.ts` | `return ["created", "skipped"];` |
| 公開済み番組 | `publishedShow` | `frontend/web/firestore.rules` | `allow read: if isSignedIn();` |
| 制作の中断 | `productionHalt` | `backend/genai/src/main.py` | `logger.error(f"/add_radio_show endpoint error: {e}", exc_info=True)` |
| 制作の中断 | `productionHalt` | `backend/genai/src/main.py` | `entity_radio_show.return_production_right(radio_show_id, right.generation)` |
| 制作の中断 | `productionHalt` | `backend/genai/src/event_sourcing/workflows.py` | `raise ValueError("recorded が取得できませんでした。")` |
| 制作権 | `productionRight` | `backend/genai/src/domain/show_production.py` | `def take_production_right(` |
| 制作権 | `productionRight` | `backend/genai/src/domain/show_production.py` | `LEASE = timedelta(minutes=30)` |
| 制作権 | `productionRight` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `def _take_in_transaction(` |
| 制作権 | `productionRight` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `def _end_in_transaction(` |
| 制作中 | `showProducing` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `"status": "producing"` |
| skipped | `showSkipped` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `{"status": "skipped"}` |
| skipped | `showSkipped` | `frontend/web/lib/domain/show-list.ts` | `return status === "skipped";` |
| failed | `showFailed` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `"status": "failed"` |
| 回収処理 | `recoveryRun` | `backend/genai/src/event_sourcing/workflows.py` | `def exec_recovery_workflow` |
| 回収処理 | `recoveryRun` | `backend/genai/src/main.py` | `workflows.exec_recovery_workflow()` |
| 回収処理 | `recoveryRun` | `backend/genai/src/domain/show_production.py` | `def is_abandoned(` |
| 回収処理 | `recoveryRun` | `backend/genai/src/domain/show_production.py` | `RECOVERY_AGE = timedelta(hours=3)` |
| 過去日指定の収集 | `staffRerun` | `backend/genai/src/event_sourcing/entity/radio_show.py` | `過去日の指定をしたいときは datetime で作成時に指定する` |
| 過去日指定の収集 | `staffRerun` | `backend/genai/src/main.py` | `class DataForLatestAll(BaseModel)` |
| 過去日指定の収集 | `staffRerun` | `backend/genai/src/domain/collection_request.py` | `def read_collection_request(` |
| 聴取者 | `listener` | `frontend/web/lib/domain/allow-list.ts` | `export function isAllowedAccount(` |
| 聴取者 | `listener` | `frontend/web/firestore.rules` | `function isSignedIn()` |
| 利用者文書 | `userDoc` | `frontend/web/lib/firestore/admin-db.ts` | `export const addUserAdmin` |
| 利用者文書 | `userDoc` | `backend/genai/src/main.py` | `async def add_user(request: Request):` |
| 利用者文書 | `userDoc` | `backend/genai/src/domain/user_document.py` | `def is_added(` |
| 利用者文書 | `userDoc` | `backend/genai/src/domain/user_document.py` | `if user.get("status") == "creating":` |
| 登録キーワード | `userKeyword` | `backend/genai/src/event_sourcing/entity/user_keyword.py` | `class Keyword(KeywordId)` |
| 登録キーワード | `userKeyword` | `frontend/web/firestore.rules` | `match /keywords/{keywordId}` |
| キーワード番組 | `keywordShow` | `backend/genai/src/main.py` | `KIND_LATEST_WITH_KEYWORDS_BY_USER = "latest_with_keywords_by_user"` |
| キーワード番組 | `keywordShow` | `docs/zenn-article.md` | `キーワードを登録すると、そのキーワードのためのラジオ番組が提供されます` |
| 状態の命名規約 | `statusConvention` | `frontend/web/lib/firestore/admin-db.ts` | `// -ingは「command」として、-edは「event」として使われ` |
| 状態の命名規約 | `statusConvention` | `frontend/web/lib/firestore/admin-db.ts` | `// deleting: documentの削除中` |
| 状態の命名規約 | `statusConvention` | `backend/genai/src/event_sourcing/entity/radio_show.py` | あってはならない: `Literal["deleting"]` |
| 状態の命名規約 | `statusConvention` | `backend/genai/src/event_sourcing/entity/radio_show.py` | あってはならない: `Literal["error"]` |
| 状態の命名規約 | `statusConvention` | `backend/genai/src/event_sourcing/entity/user.py` | あってはならない: `Literal["deleting"]` |
| 状態の命名規約 | `statusConvention` | `backend/genai/src/event_sourcing/entity/user.py` | あってはならない: `Literal["error"]` |

