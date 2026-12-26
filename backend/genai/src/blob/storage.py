import io
import os
from typing import Any, BinaryIO

from google.cloud import storage as gcs

from src.domain.bib_metadata import newest_usable_cache
from src.logger import logger
from src.utils import get_now

# 環境変数から GCP プロジェクトとバケット名を取得
gcp_project = os.getenv("GOOGLE_CLOUD_PROJECT", "")
storage_bucket: str
if os.getenv("USE_FIREBASE_EMULATOR") == "true":
    # Firebase のデフォルトバケット名規則に従う
    storage_bucket = f"{gcp_project}.firebasestorage.app"
else:
    storage_bucket = os.getenv("GOOGLE_CLOUD_STORAGE_BUCKET", "")


# プロジェクトが設定されている場合は project 引数を渡してクライアントを生成
storage_client = gcs.Client(project=gcp_project)

# GCS上での論理ディレクトリ構造（リーディングスラッシュは含めない）
PRIVATE_DIR = "private"
PUBLIC_DIR = "public"
# private 以下（アクセス禁止：サーバー内でのみ利用する想定）
OAI_PMH_RAW_DIR = f"{PRIVATE_DIR}/oai_pmh"
MASTERDATA_DIR = f"{PRIVATE_DIR}/masterdata"
# public 以下（認証済みユーザーに read 許可）
RADIO_SHOW_AUDIO_DIR = f"{PUBLIC_DIR}/radio_show_audio"
RADIO_SHOW_SCRIPT_DIR = f"{PUBLIC_DIR}/radio_show_script"

ISBN_DIR = "isbn"
JP_E_CODE_DIR = "jp_e_code"


def _get_bucket() -> gcs.Bucket:
    """GCSのバケットを取得する。"""
    # 1つの bucket のみでの運用を想定（user_project の指定は必要に応じて）
    logger.info(f"target bucket: {storage_bucket}")
    b = storage_client.bucket(bucket_name=storage_bucket, user_project=gcp_project)
    return b


def _upload_blob_file(
    blob_path: str,
    file: BinaryIO,
    metadata: dict[str, Any],
    content_type: str,
    acl: str | None = None,
) -> gcs.Blob:
    """ファイルを GCS にアップロードし、公開 URL を返す。"""
    blob = _get_bucket().blob(blob_path)
    blob.metadata = metadata

    logger.info(f"Uploading file to GCS: {blob_path}")
    logger.info(f"Metadata: {metadata}")
    try:
        if acl:
            blob.upload_from_file(file, content_type=content_type, predefined_acl=acl)
        else:
            blob.upload_from_file(file, content_type=content_type)
    except Exception:
        logger.error(f"Failed to upload file to GCS: {blob_path}", exc_info=True)
        raise
    return blob


def _upload_blob_string(
    blob_path: str,
    s: str,
    metadata: dict[str, Any],
    content_type: str,
    acl: str | None = None,
) -> gcs.Blob:
    """文字列を GCS にアップロードし、公開 URL を返す。"""
    blob = _get_bucket().blob(blob_path)
    blob.metadata = metadata

    logger.info(f"Uploading file to GCS: {blob_path}")
    logger.info(f"Metadata: {metadata}")
    try:
        if acl:
            blob.upload_from_string(s, content_type=content_type, predefined_acl=acl)
        else:
            blob.upload_from_string(s, content_type=content_type)
    except Exception:
        logger.error(f"Failed to upload string to GCS: {blob_path}", exc_info=True)
        raise
    return blob


def put_tts_script_file(signature: str, script: str) -> gcs.Blob:
    """
    TTS後のスクリプトファイルを GCS にアップロードし、公開 URL を返す。
    キャッシュの有効期限は 7 日間。
    アップロード先: public/radio_show_script/<signature>.txt
    """
    if signature == "" or script == "":
        raise ValueError("signature and script should not be empty.")
    blob_path = f"{RADIO_SHOW_SCRIPT_DIR}/{signature}.txt"
    metadata = {
        "Cache-Control": "public, max-age=604800",  # 7日間
        "content-type": "text/plain; charset=utf-8",
        "custom_time": get_now().isoformat(),
    }
    logger.info("start uploading script file to GCS")
    return _upload_blob_string(
        blob_path, script, metadata, content_type="text/plain", acl="publicRead"
    )


def put_tts_audio_file(signature: str, file: BinaryIO) -> gcs.Blob:
    """
    TTS後の音声ファイルを GCS にアップロードし、公開 URL を返す。
    キャッシュの有効期限は 7 日間。
    アップロード先: public/radio_show_audio/<signature>.mp3
    """
    if signature == "":
        raise ValueError("signature should not be empty.")
    blob_path = f"{RADIO_SHOW_AUDIO_DIR}/{signature}.mp3"
    metadata = {
        "Cache-Control": "public, max-age=604800",  # 7日間
        "content-type": "audio/mpeg",  # ※ メタデータとしての指定は任意
        "custom_time": get_now().isoformat(),
    }
    # 先頭へ
    file.seek(0)
    logger.info("start uploading audio file to GCS")
    return _upload_blob_file(
        blob_path, file, metadata, content_type="audio/mpeg", acl="publicRead"
    )


def put_oai_pmh_json(signature: str, prefix_dir: str, json_str: str) -> gcs.Blob:
    """
    OAI-PMH 用の JSON ファイルを GCS にアップロードし、公開 URL を返す。
    キャッシュの有効期限は 5 分間。
    アップロード先: private/oai_pmh/(isbn|jp_e_code)/<signature>.json
    """
    if signature == "" or json_str == "" or prefix_dir == "":
        raise ValueError("signature should not be empty.")
    blob_path = f"{OAI_PMH_RAW_DIR}/{prefix_dir}/{signature}.json"
    metadata = {
        "Cache-Control": "public, max-age=300",  # 5分間
        "content-type": "application/json; charset=utf-8",
        "custom_time": get_now().isoformat(),
    }
    logger.info("start uploading OAI-PMH file to GCS")
    return _upload_blob_string(
        blob_path, json_str, metadata, content_type="application/json"
    )


def put_combined_json_file(signature: str, json_str: str) -> gcs.Blob:
    """
    Masterdata ファイル (JSON) を GCS にアップロードし、公開 URL を返す。
    キャッシュの有効期限は 5 分間。
    アップロード先: private/masterdata/<signature>.json
    """
    if signature == "" or json_str == "":
        raise ValueError("signature should not be empty.")
    blob_path = f"{MASTERDATA_DIR}/{signature}.json"
    metadata = {
        "Cache-Control": "public, max-age=300",  # 5分間
        "content-type": "application/json; charset=utf-8",
        "custom_time": get_now().isoformat(),
    }
    logger.info("start uploading masterdata file to GCS")
    return _upload_blob_string(
        blob_path, json_str, metadata, content_type="application/json"
    )


def get_closest_cached_oai_pmh_file(
    target_isbn: str, prefix_dir: str
) -> io.BytesIO | None:
    if target_isbn == "" or prefix_dir == "":
        raise ValueError("target_isbn and prefix_dir should not be empty.")

    bucket = _get_bucket()
    prefix_base = f"{OAI_PMH_RAW_DIR}/{prefix_dir}"
    # ex: "private/oai_pmh/isbn/9784621310328"
    search_prefix = prefix_base + "/" + target_isbn

    logger.info(f"searching for cached OAI-PMH files...: {search_prefix}")
    blobs = list(
        bucket.list_blobs(
            prefix=search_prefix,
            max_results=10,
        )
    )
    newest = newest_usable_cache([blob.time_created for blob in blobs], get_now())
    if newest is None:
        logger.info("No usable cached OAI-PMH file found.")
        return None

    newest_blob = blobs[newest]
    logger.info(f"Found closest cached OAI-PMH file: {newest_blob.name}")

    bs = io.BytesIO()
    newest_blob.download_to_file(bs)
    # ファイルの先頭に戻す
    bs.seek(0)
    return bs


def get_json_file(blob_path: str) -> str:
    """
    Masterdata ファイル (JSON) を GCS から取得する。
    URL は private/masterdata/<signature>.json とする。
    """
    if blob_path == "":
        raise ValueError("url should not be empty.")
    bucket = _get_bucket()
    blob = bucket.blob(blob_path)
    try:
        json_str = blob.download_as_string()
    except Exception:
        logger.error(f"Failed to download string from GCS: {blob_path}", exc_info=True)
        raise
    return json_str.decode("utf-8")
