import io
import json
import time
from datetime import datetime
from typing import Any

from pydantic import RootModel

from src.blob.storage import (
    ISBN_DIR,
    JP_E_CODE_DIR,
    get_closest_cached_oai_pmh_file,
    get_json_file,
    put_combined_json_file,
    put_oai_pmh_json,
    put_tts_audio_file,
    put_tts_script_file,
)
from src.book.feed import fetch_rss, read_feed
from src.book.oai_pmh import get_metadata_by_isbn, get_metadata_by_jp_e_code
from src.domain.book_prompt import convert_to_book_prompt
from src.domain.broadcast_day import MstBook
from src.domain.feed_item import books_released_on
from src.domain.ndl_search import released_on
from src.domain.show_production import (
    broadcast_day,
    broadcast_day_bounds,
    broadcast_time,
    must_skip,
)
from src.domain.show_script import extract_script_block
from src.event_sourcing.entity import radio_show as entity_radio_show
from src.llm import agent
from src.llm.ng_word import ng_word_list
from src.logger import logger
from src.tts import google as tts_google
from src.utils import get_now, new_id


class MstBooks(RootModel[dict[str, MstBook]]):
    def __getitem__(self, key: str) -> MstBook:
        return self.root[key]

    def __iter__(self):
        return iter(self.root)

    def __len__(self) -> int:
        return len(self.root)


def exec_fetch_rss_and_oai_pmh_workflow(
    size: int, broadcasted_at: datetime | None = None
) -> None:
    """番組対象日に発売される本と書誌を集め、結合マスタデータを保存して、番組文書を作る。番組文書ができると、制作が始まる。"""
    logger.info(f"start collection: size: {size}, broadcasted_at: {broadcasted_at}")
    if broadcasted_at is not None:
        # must timezone-aware
        if broadcasted_at.tzinfo is None:
            raise ValueError("broadcasted_at must be timezone-aware.")

    show_time = broadcast_time(broadcasted_at, get_now())
    day = broadcast_day(show_time)
    # NDL への数百件の問い合わせの前に確かめる
    if entity_radio_show.any_broadcasted_between(*broadcast_day_bounds(day)):
        logger.info(f"{day} の番組は既にあるので、収集しません。")
        return

    found, hits = read_feed(fetch_rss(released_on(day)))
    if hits > len(found):
        logger.warning(f"NDL は {hits} 件のうち {len(found)} 件だけを返しました。")
    items = books_released_on(found, day, size)
    logger.info(
        f"{day} の本: 検索結果 {len(found)} 件から {len(items)} 件を選びました。"
    )

    # keyはlink
    mst_map: dict[str, MstBook] = {}
    for item in items:
        # oai_pmh から書誌情報を取得する
        metadata: dict[str, Any] = {}
        if item.isbn != "":
            cached_metadata = get_closest_cached_oai_pmh_file(item.isbn, ISBN_DIR)
            if cached_metadata is None:
                metadata = get_metadata_by_isbn(item.isbn)
                # cacheする
                metadata_json_str = json.dumps(metadata, ensure_ascii=False, indent=2)
                cashed_url = put_oai_pmh_json(
                    item.isbn,
                    ISBN_DIR,
                    metadata_json_str,
                ).public_url
                logger.info(f"isbn metadata を {cashed_url} にキャッシュしました")
            else:
                metadata = json.loads(cached_metadata.read().decode("utf-8"))
                logger.info("キャッシュからisbn metadataを取得しました。")
        elif item.jp_e_code != "":
            cached_metadata = get_closest_cached_oai_pmh_file(
                item.jp_e_code, JP_E_CODE_DIR
            )
            if cached_metadata is None:
                metadata = get_metadata_by_jp_e_code(item.jp_e_code)
                # cacheする
                metadata_json_str = json.dumps(metadata, ensure_ascii=False, indent=2)
                cached_url = put_oai_pmh_json(
                    item.jp_e_code,
                    JP_E_CODE_DIR,
                    metadata_json_str,
                ).public_url
                logger.info(f"jp_e_code metadata {cached_url} にキャッシュしました")
            else:
                metadata = json.loads(cached_metadata.read().decode("utf-8"))
                logger.info("キャッシュからjp_e_code metadataを取得しました。")
        else:
            logger.error(f"isbn または jp_e_code が取得できませんでした。: {item}")

        # mapに格納
        mst_map[item.link] = MstBook(
            title=item.title,
            isbn=item.isbn,
            jp_e_code=item.jp_e_code,
            link=item.link,
            released=day,
            metadata=metadata,
        )

        # 数百件でアクセスが集中するため一定時間待つ
        time.sleep(0.1)

    # ここで、entryMapを使って、combined masterdataを作成する
    # 並行する収集が、先に作られた番組のファイルを上書きしないように、毎回違う名前にする
    masterdata_name = f"{day}_{new_id()}"
    # 作成したcombined masterdataをGCSにアップロードする
    # entityMapをまずはそのままjsonにしてみる
    mst_books = MstBooks(mst_map)
    mst_books_json_str = mst_books.model_dump_json(indent=2)
    result_blob = put_combined_json_file(masterdata_name, mst_books_json_str)
    logger.info(f"combined masterdata を '{result_blob.name}' にアップロードしました。")
    if result_blob is None:
        raise ValueError("combined masterdata がアップロードできませんでした。")

    # Firestore recordをここで creating で作成する
    creating = entity_radio_show.new(day.isoformat(), result_blob.name, show_time)
    if creating is None:
        logger.info(f"{day} の番組は、別の収集が先に作りました。")
        return
    logger.info(f"[COMMAND] radio_show.new creating: {creating}")

    # 後続処理はeventarcが行う

    return


def exec_recovery_workflow() -> None:
    """もう誰も制作しない番組を failed にする。読めない番組があっても、残りを続ける。"""
    now = get_now()
    for radio_show_id in entity_radio_show.unfinished_ids():
        try:
            failed = entity_radio_show.fail_if_abandoned(radio_show_id, now)
        except Exception:
            logger.error(f"{radio_show_id} の番組を回収できません。", exc_info=True)
            continue
        if failed:
            logger.error(f"{radio_show_id} の番組は制作できず、failed にしました。")


def exec_run_agent_and_tts_workflow(
    radio_show_id: str,
    generation: int,
    masterdata_blob_path: str,
    broadcasted_at: datetime,
) -> bool:
    """番組を制作して終える。途中で制作権を失っていれば、番組を変えずに False を返す。"""
    logger.info("start exec_run_agent_and_tts_workflow ...")
    logger.info(
        f"radio_show_id: {radio_show_id}, generation: {generation}, masterdata_blob_path: {masterdata_blob_path}, broadcasted_at: {broadcasted_at}"
    )
    if masterdata_blob_path == "":
        raise ValueError("masterdata_blob_path is empty.")
    # must timezone-aware
    if broadcasted_at.tzinfo is None:
        raise ValueError("broadcasted_at must be timezone-aware.")

    # load masterdata
    try:
        mst_json = get_json_file(masterdata_blob_path)
        mst_books_loaded = MstBooks.model_validate_json(mst_json)
        logger.info("Success to load masterdata json.")
    except Exception as e:
        logger.error(f"masterdata の読み込みに失敗しました: {e}")
        raise e

    mst_map = mst_books_loaded.root
    if must_skip(len(mst_map)):
        logger.info(f"{broadcasted_at} に放送可能な書籍がありませんでした。")
        return entity_radio_show.skip(radio_show_id, generation)

    # agent: prompting
    # 与えるcontextの順番を一律にするために、keyでソートする
    save_books: list[entity_radio_show.RadioShowBook] = []
    llm_context = ""
    for idx, mst_key in enumerate(sorted(mst_map)):
        mst_book = mst_map[mst_key]
        save_books.append(
            entity_radio_show.RadioShowBook(
                title=mst_book.title,
                url=mst_key,
                isbn=mst_book.isbn,
                jp_e_code=mst_book.jp_e_code,
            )
        )
        book_prompt = convert_to_book_prompt(mst_book, idx + 1, ng_word_list)
        for value in book_prompt.unsupported_values:
            logger.warning(f"metadata に未対応の型が含まれています: {value}")
        llm_context += book_prompt.text + "\n"
    logger.info(f"llm_context: {llm_context}")

    # agent: llm -> script
    logger.info("start agent call ...")
    result = agent.call_agent_with_dataset(llm_context)
    logger.info(f"agent call result: {result}")
    # parse script
    script = extract_script_block(result)
    if script is None:
        raise ValueError("script が取得できませんでした。")
    logger.info(f"radio show script: {script}")

    # upload: script
    # 誰でも読めるファイルなので、日付の ID だけでは URL を推測できない名前にする
    signature = f"{radio_show_id}_{new_id()}"
    script_blob = put_tts_script_file(signature, script)
    script_public_url = script_blob.public_url

    # start: script -> audio
    recorded = tts_google.synthesize(script)
    if recorded is None:
        raise ValueError("recorded が取得できませんでした。")

    bs = io.BytesIO(recorded.audio_content)
    audio_blob = put_tts_audio_file(signature, bs)
    audio_public_url = audio_blob.public_url

    # created に更新
    return entity_radio_show.publish(
        radio_show_id,
        generation,
        audio_public_url,
        script_public_url,
        save_books,
        broadcasted_at=broadcasted_at,
    )
