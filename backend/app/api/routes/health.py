from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends
from sqlalchemy import text

from app.api.dependencies.auth import CurrentUser, get_current_user
from app.core.config.settings import settings
from app.db.session import engine
from app.observability.logging import get_logger

router = APIRouter(tags=["Health & Monitoring"])
logger = get_logger(__name__)


async def _check_db() -> str:
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        return "ok"
    except Exception as e:  # noqa: BLE001 - report dependency status, do not fail request
        logger.warning("health_db_unavailable", error=str(e))
        return "unavailable"


async def _check_redis() -> str:
    try:
        import redis.asyncio as redis

        client = redis.from_url(settings.redis_url)
        await client.ping()
        await client.close()
        return "ok"
    except Exception as e:  # noqa: BLE001 - report dependency status
        logger.warning("health_redis_unavailable", error=str(e))
        return "unavailable"


async def _check_qdrant() -> str:
    try:
        from app.rag.vector_store.qdrant_store import QdrantVectorStore

        qdrant = QdrantVectorStore()
        qdrant.client.get_collections()
        return "ok"
    except Exception as e:  # noqa: BLE001 - report dependency status
        logger.warning("health_qdrant_unavailable", error=str(e))
        return "unavailable"


@router.get("/health")
async def health_check() -> dict:
    db, redis_status, qdrant = await asyncio.gather(
        _check_db(), _check_redis(), _check_qdrant()
    )
    status = "healthy" if all(v == "ok" for v in (db, redis_status, qdrant)) else "degraded"
    return {
        "status": status,
        "version": "1.0.0",
        "dependencies": {
            "database": db,
            "redis": redis_status,
            "qdrant": qdrant,
        },
    }


@router.get("/metrics")
async def metrics() -> dict:
    return {"status": "metrics available"}


@router.get("/tools")
async def list_tools(current_user: CurrentUser = Depends(get_current_user)) -> list[dict]:
    from app.tools.base.tool_registry import get_tool_registry

    registry = get_tool_registry()
    return registry.list_tools()


@router.get("/tools/health")
async def tool_health_check(current_user: CurrentUser = Depends(get_current_user)) -> dict:
    from app.tools.base.tool_registry import get_tool_registry

    registry = get_tool_registry()
    return await registry.health_check_all()
