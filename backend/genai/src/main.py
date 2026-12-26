from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import google.auth as gauth
from cloudevents.v1.http import from_http  # type: ignore
from fastapi import FastAPI, Request, Response
from pydantic import BaseModel

from src import utils
from src.blob import storage
from src.database.firestore import db
from src.domain import ndl_search
from src.domain.show_production import ProductionRefusal, broadcast_time
from src.event_sourcing import workflows
from src.event_sourcing.entity import radio_show as entity_radio_show
from src.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting server...")
    # リソースを確保する
    logger.info("Started server...")
    yield
    # リソースを解放する
    logger.info("Stopping server...")


# FastAPI アプリ作成
app = FastAPI(
    lifespan=lifespan,
)


# ============================
# endpoints
# ============================
@app.post("/add_user")
async def add_user(request: Request):
    """[COMMAND] creating user"""
    try:
        # cloud event からのリクエストを受け取る
        body = await request.body()
        event = from_http(request.headers, body)  # type: ignore
        logger.info(f"event: {event}")
        document = event.get("document")
        event_id = event.get("id")

        now = utils.get_now()

        logger.info(f"{event_id}: start adding a document: {document}")
        # FIXME: 抽象化できていないので、修正が必要
        # document は "users/{userId}" の形式であると想定
        if "/" not in document or document.count("/") != 1:
            logger.error(f"{event_id}: invalid document: {document}")
            return Response(content="invalid document", status_code=400)

        users, user_id = document.split("/")
        logger.info(
            f"{event_id}: start adding collection: {users} in a user: {user_id}"
        )

        if not utils.is_valid_uuid(user_id):
            logger.error(f"{event_id}: invalid user_id: {user_id}")
            return Response(content="invalid user_id", status_code=400)

        # firestoreから取得
        user = db.collection(users).document(user_id).get()
        if not user.exists:
            logger.error(f"{event_id}: user {user_id} is not found")
            return Response(content="user not found", status_code=404)

        if user.get("status") == "created":
            logger.error(f"{event_id}: user {user_id} is already created")
            return Response(content="user already created", status_code=204)

        db.collection(users).document(user_id).update(
            {
                "status": "created",
                "updated_at": now,
            }
        )

        logger.info(f"{event_id}: finished adding a user for {user_id} as created")
        return Response(content="finished", status_code=204)
    except Exception as e:
        logger.error(f"error: {e}")
        return Response(content="error", status_code=500)


@app.post("/add_radio_show")
async def add_radio_show(request: Request):
    """[COMMAND] creating radio_show"""
    try:
        # cloud event からのリクエストを受け取る
        body = await request.body()
        event = from_http(request.headers, body)  # type: ignore
        logger.info(f"event: {event}")
        document = event.get("document")
        event_id = event.get("id")

        now = utils.get_now()

        logger.info(f"{event_id}: start adding a document: {document}")
        # FIXME: 抽象化できていないので、修正が必要
        # document は "radio_shows/{radioShowId}" の形式であると想定
        if "/" not in document or document.count("/") != 1:
            logger.error(f"{event_id}: invalid document: {document}")
            return Response(content="invalid document", status_code=400)

        radio_shows, radio_show_id = document.split("/")
        logger.info(
            f"{event_id}: start adding collection: {radio_shows} in a radio_show: {radio_show_id}"
        )
        if radio_shows != entity_radio_show.RadioShow.__collection__:
            logger.error(f"{event_id}: invalid collection: {radio_shows}")
            return Response(content="invalid collection", status_code=400)

        # firestoreから取得
        doc = entity_radio_show.get(radio_show_id)
        if doc is None:
            logger.error(f"{event_id}: radio_show {radio_show_id} is not found")
            return Response(content="radio_show not found", status_code=404)

        right = entity_radio_show.take_production_right(radio_show_id, now)
        if right is ProductionRefusal.FINISHED:
            logger.info(f"{event_id}: radio_show {radio_show_id} is already finished")
            return Response(content="radio_show already finished", status_code=204)
        if right is ProductionRefusal.HELD:
            logger.info(f"{event_id}: radio_show {radio_show_id} is in production")
            return Response(content="radio_show in production", status_code=409)

        # start workflow
        try:
            finished = workflows.exec_run_agent_and_tts_workflow(
                radio_show_id,
                right.generation,
                doc.masterdata_blob_path,
                broadcast_time(doc.broadcasted_at, doc.created_at),
            )
        except Exception:
            entity_radio_show.return_production_right(radio_show_id, right.generation)
            raise
        if not finished:
            logger.warning(f"{event_id}: radio_show {radio_show_id} was taken over")
            return Response(content="radio_show was taken over", status_code=409)

        logger.info(
            f"{event_id}: finished adding a radio_show for {radio_show_id} as created"
        )
        return Response(content="finished", status_code=204)
    except Exception as e:
        logger.error(f"/add_radio_show endpoint error: {e}", exc_info=True)
        return Response(content="error", status_code=500)


class AsyncTaskBody(BaseModel):
    kind: str
    data: dict[str, Any] | None = None  # kindに応じてkey-valueでデータを受け取る


KIND_LATEST_ALL = "latest_all"
KIND_LATEST_WITH_KEYWORDS_BY_USER = "latest_with_keywords_by_user"
# 追加案: OAI-PMHのデータを取得するのは非同期でないと時間がかかる...


class DataForLatestAll(BaseModel):
    size: int | None = 300
    broadcasted_at: str | None = None


# cloud scheduler からの非同期処理を一手に引き受けるエンドポイント
@app.post("/async_task")
async def async_task(body: AsyncTaskBody):
    """[COMMAND] async task"""
    try:
        logger.info(f"async task kind: {body.kind}, data: {body.data}")

        # TODO: cloud schedulerからの定期的な非同期処理(eventarc経由ではない)
        # NOTE: Fan-Outパターンで処理を分散するパターンも考えられる

        if body.kind == KIND_LATEST_ALL:
            workflows.exec_recovery_workflow()

            broadcasted_at: datetime | None = None
            size: int = 300
            if body.data:
                d = DataForLatestAll.construct(**body.data)
                logger.info(f"data: {d}")
                if d.broadcasted_at:
                    dt = datetime.fromisoformat(d.broadcasted_at)
                    # tzinfoが既にある場合はUTCに変換、ない場合はUTCとして解釈
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=ZoneInfo("UTC"))
                    else:
                        dt = dt.astimezone(ZoneInfo("UTC"))
                    broadcasted_at = dt

                if d.size:
                    size = d.size

            # start latest_all workflow
            url = ndl_search.latest_all(size=size)
            workflows.exec_fetch_rss_and_oai_pmh_workflow(
                url, storage.XML_LATEST_ALL_DIR_BASE, str(size), broadcasted_at
            )
        elif body.kind == KIND_LATEST_WITH_KEYWORDS_BY_USER:
            # start latest_with_keywords_by_user for each user workflow
            pass

        return Response(status_code=204)
    except Exception as e:
        logger.error(f"Error occurred during async task execution: {e}", exc_info=True)
        return Response(content="error: " + str(e), status_code=500)


@app.post("/hcheck")
async def hcheck():
    """ヘルスチェック用エンドポイント"""
    return Response(content="finished", status_code=200)


if __name__ == "__main__":
    # see: https://github.com/googleapis/google-auth-library-python/blob/main/google/auth/_default.py#L577-L595
    _, project_id = gauth.default()
    logger.info("project_id: %s", project_id)
