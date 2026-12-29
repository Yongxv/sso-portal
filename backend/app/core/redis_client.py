"""会话存储。

生产环境用 Redis（多实例共享、可踢人下线）；
本地演示可用 SESSION_BACKEND=memory 走进程内内存，免装 Redis。
"""
import logging
import time

import redis

from .config import settings

logger = logging.getLogger("portal.redis")

SESSION_PREFIX = "portal:session:"
_pool: redis.ConnectionPool | None = None
_memory: dict[str, tuple[str, float]] = {}   # jti -> (username, 过期时间戳)


class SessionStoreUnavailable(RuntimeError):
    """会话仓库不可用时抛出，由接口层转成 503，便于运维快速定位。"""


def get_redis() -> redis.Redis:
    global _pool
    if _pool is None:
        _pool = redis.ConnectionPool.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
        )
    return redis.Redis(connection_pool=_pool)


def _use_memory() -> bool:
    return settings.session_backend == "memory"


def save_session(jti: str, username: str, ttl_seconds: int) -> None:
    if _use_memory():
        _memory[jti] = (username, time.time() + ttl_seconds)
        return
    try:
        get_redis().setex(f"{SESSION_PREFIX}{jti}", ttl_seconds, username)
    except redis.RedisError as e:
        logger.error("Redis 不可用，会话写入失败：%s", e)
        raise SessionStoreUnavailable("会话服务(Redis)不可用") from e


def session_exists(jti: str) -> bool:
    """会话是否仍然有效：退出登录或管理员踢人后立即失效。"""
    if _use_memory():
        item = _memory.get(jti)
        if not item:
            return False
        if item[1] < time.time():
            _memory.pop(jti, None)
            return False
        return True
    try:
        return get_redis().exists(f"{SESSION_PREFIX}{jti}") == 1
    except redis.RedisError as e:
        logger.error("Redis 不可用，会话校验失败：%s", e)
        return False


def drop_session(jti: str) -> None:
    if _use_memory():
        _memory.pop(jti, None)
        return
    try:
        get_redis().delete(f"{SESSION_PREFIX}{jti}")
    except redis.RedisError as e:
        logger.warning("Redis 不可用，删除会话失败：%s", e)
