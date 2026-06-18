"""Redis 连接管理"""

import redis.asyncio as aioredis
from functools import lru_cache

from app.core.config import get_settings


@lru_cache()
def get_redis_client() -> aioredis.Redis:
    """获取 Redis 客户端 (单例)"""
    settings = get_settings()
    return aioredis.from_url(
        settings.redis_url,
        encoding="utf-8",
        decode_responses=True,
    )


async def check_redis():
    """检查 Redis 连接是否正常"""
    try:
        client = get_redis_client()
        await client.ping()
        return True
    except Exception:
        return False
