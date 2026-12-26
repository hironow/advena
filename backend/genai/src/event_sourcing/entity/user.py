from datetime import datetime
from typing import Any, Literal

from google.api_core.exceptions import GoogleAPICallError, NotFound
from google.cloud.firestore import (
    DocumentReference,
    DocumentSnapshot,
    Transaction,
    transactional,
)
from pydantic import BaseModel

from src.database.firestore import db
from src.domain.user_document import upgrade_user
from src.logger import logger


# UserId は id のみを持つモデル
class UserId(BaseModel):
    id: str


# ---------------------------------------------------------------------------
# エンティティ（User）の定義
# ---------------------------------------------------------------------------
class User(UserId):
    """
    Firestore の users コレクションのドキュメントを表現するエンティティ。
    ※ __current_version__ は最新のスキーマバージョンを表す。
    """

    __collection__ = "users"  # 作成後は変更不可
    __current_version__ = 2  # マイグレーションを追加するたびに更新する

    version: int
    created_at: datetime
    updated_at: datetime | None = None

    firebase_uid: str
    status: Literal["creating"] | Literal["created"]
    last_signed_in: datetime | None = None
    continuous_login_count: int = 0
    login_count: int = 0

    # 例: マイグレーションで追加されたフィールド（version 2 で追加した場合）
    name: str | None = None


# ---------------------------------------------------------------------------
# Firestore 更新をトランザクションで行うためのヘルパー
# ---------------------------------------------------------------------------
@transactional
def update_in_transaction(
    transaction: Transaction, doc_ref: DocumentReference, new_data: dict[str, Any]
) -> None:
    """
    トランザクション内でドキュメントを更新する。
    ※現状のドキュメント内容と new_data が異なる場合に更新を実施する。
    """
    snapshot: DocumentSnapshot = doc_ref.get(transaction=transaction)
    current_data = snapshot.to_dict() or {}
    # 更新前後の差分がある場合は更新する
    if current_data != new_data:
        transaction.update(doc_ref, new_data)
        logger.info(f"Document {doc_ref.id} updated: {current_data} -> {new_data}.")


def update(user_id: str, user: User) -> None:
    """
    ユーザーを全更新する。
    ※トランザクションを用いて、同時更新時の競合リスクを低減。
    """
    try:
        doc_ref: DocumentReference = db.collection(User.__collection__).document(
            user_id
        )
        transaction: Transaction = db.transaction()
        update_in_transaction(transaction, doc_ref, user.model_dump())
    except GoogleAPICallError as e:
        logger.error(f"Error updating user {user_id}: {e}")
        raise


# ---------------------------------------------------------------------------
# マイグレーション処理
# ---------------------------------------------------------------------------
def migrate(doc: DocumentSnapshot) -> dict[str, Any]:
    """最新の版に直す。直したときは、Firestore にも書き戻す。"""
    saved = doc.to_dict() or {}
    upgraded = upgrade_user(saved)
    if upgraded == saved:
        return upgraded

    try:
        doc_ref: DocumentReference = db.collection(User.__collection__).document(doc.id)
        transaction: Transaction = db.transaction()
        update_in_transaction(transaction, doc_ref, upgraded)
        logger.info(
            f"Auto-migrated document {doc.id} to version {upgraded.get('version')}."
        )
    except GoogleAPICallError as e:
        logger.error(f"Failed to auto-migrate document {doc.id}: {e}")

    return upgraded


# ---------------------------------------------------------------------------
# ドキュメント取得用関数
# ---------------------------------------------------------------------------
def get(user_id: str) -> User | None:
    """
    ユーザーID に基づいてドキュメントを取得し、マイグレーションを適用した上で User エンティティとして返す。
    """
    try:
        doc_ref: DocumentReference = db.collection(User.__collection__).document(
            user_id
        )
        doc = doc_ref.get()
    except NotFound:
        logger.warning(f"User document {user_id} not found.")
        return None

    if not doc.exists:
        return None

    doc_dict = migrate(doc)
    try:
        return User(**doc_dict)
    except Exception as e:
        logger.error(f"Error parsing user document {doc.id}: {e}")
        raise


def get_by_firebase_uid(firebase_uid: str) -> User | None:
    """
    firebase_uid でユーザーを検索する。
    重複が見つかった場合はエラーとなるため、必要に応じた対応を検討する。
    """
    try:
        docs = list(
            db.collection(User.__collection__)
            .where("firebase_uid", "==", firebase_uid)
            .stream()
        )
    except GoogleAPICallError as e:
        logger.error(f"Error querying firebase_uid {firebase_uid}: {e}")
        return None

    if len(docs) == 1:
        doc_dict = migrate(docs[0])
        try:
            return User(**doc_dict)
        except Exception as e:
            logger.error(f"Error parsing user document {docs[0].id}: {e}")
            raise
    elif len(docs) > 1:
        logger.error(f"Multiple documents found for firebase_uid {firebase_uid}.")
        # 必要に応じて重複時の処理（例: エラー通知や削除処理等）を実装
    return None
