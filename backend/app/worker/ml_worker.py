import asyncio
import json
import logging
import signal
import uuid
from datetime import datetime

from redis.asyncio import Redis

from app.core.config import get_settings
from app.db.session import AsyncSessionLocal, close_redis_client, engine, get_redis_client
from app.models.anomaly_alert import Alert, Anomaly, MLModel
from app.services.ml_service import score_server_metric_sample, train_server_isolation_forest

logger = logging.getLogger("app.worker.ml_worker")


def get_train_lock_key(server_id: uuid.UUID) -> str:
    return f"ainguard:lock:ml_train:{server_id}"


async def release_train_lock_if_owner(
    redis: Redis,
    server_id: uuid.UUID,
    job_id: str,
) -> None:
    lock_key = get_train_lock_key(server_id)
    current = await redis.get(lock_key)
    if current == job_id:
        await redis.delete(lock_key)


async def process_training_payload(payload_raw: str, redis: Redis) -> MLModel | None:
    data = json.loads(payload_raw)
    server_id = uuid.UUID(data["server_id"])
    job_id = str(data.get("job_id", ""))
    actor_id_raw = data.get("actor_user_id")
    actor_user_id = uuid.UUID(actor_id_raw) if actor_id_raw else None
    actor_role = data.get("actor_role")

    try:
        async with AsyncSessionLocal() as db:
            model = await train_server_isolation_forest(
                db,
                server_id=server_id,
                actor_user_id=actor_user_id,
                actor_role=actor_role,
            )
            logger.info(
                "Trained Isolation Forest model version=%s for server_id=%s",
                model.version,
                server_id,
            )
            return model
    finally:
        if job_id:
            await release_train_lock_if_owner(redis, server_id, job_id)


async def process_scoring_payload(
    payload_raw: str,
    redis: Redis,
) -> tuple[Anomaly | None, Alert | None]:
    data = json.loads(payload_raw)
    server_id = uuid.UUID(data["server_id"])
    ts = datetime.fromisoformat(data["ts"])
    async with AsyncSessionLocal() as db:
        return await score_server_metric_sample(db, redis, server_id=server_id, ts=ts)


async def drain_next_training_job(redis: Redis) -> MLModel | None:
    settings = get_settings()
    raw = await redis.rpop(settings.REDIS_ML_TRAIN_QUEUE)
    if raw is None:
        return None
    return await process_training_payload(raw, redis)


async def drain_next_scoring_job(redis: Redis) -> tuple[Anomaly | None, Alert | None]:
    settings = get_settings()
    raw = await redis.rpop(settings.REDIS_ML_QUEUE)
    if raw is None:
        return None, None
    return await process_scoring_payload(raw, redis)


async def run_worker_forever() -> None:
    settings = get_settings()
    redis = get_redis_client()
    stop_event = asyncio.Event()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            pass

    logger.info(
        "Async ML Worker started (queues: %s, %s)",
        settings.REDIS_ML_TRAIN_QUEUE,
        settings.REDIS_ML_QUEUE,
    )

    try:
        while not stop_event.is_set():
            item = await redis.brpop(
                [settings.REDIS_ML_TRAIN_QUEUE, settings.REDIS_ML_QUEUE],
                timeout=2,
            )
            if item is None:
                continue
            queue_name, raw_payload = item
            try:
                if queue_name == settings.REDIS_ML_TRAIN_QUEUE:
                    await process_training_payload(raw_payload, redis)
                else:
                    await process_scoring_payload(raw_payload, redis)
            except Exception:
                logger.exception("Error processing job from %s", queue_name)
    finally:
        await close_redis_client()
        await engine.dispose()


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    asyncio.run(run_worker_forever())


if __name__ == "__main__":
    main()
