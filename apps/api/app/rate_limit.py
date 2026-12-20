"""apps/api/app/rate_limit.py — rate-limit /miniapp/v1/** (B-1, Б14 R328).

Контракт (docs/tasks/B-1.md, раздел 7; jwt-api-1, 6.7):
  - фиксированное окно 1 минута; INCR и EXPIRE 120 NX — одной командой (pipeline
    MULTI/EXEC); результат > лимита → 429;
  - 429: Error {code: RATE_LIMITED}, заголовок Retry-After = секунд до конца минуты (1..60);
  - ключи (jwt-api-1, 6.7):
      /miniapp/v1/**: typ=participant → rl:miniapp:p:{pid}:{min};
                      pre_participant и initData → rl:miniapp:t:{tg_user_id}:{min};
                      лимит RATE_LIMIT_PER_MINUTE;
      POST /miniapp/v1/auth → rl:auth:{tg_user_id}:{min}, AUTH_RATE_LIMIT_PER_MINUTE;
      POST /miniapp/v1/auth/refresh → rl:refresh:p:{pid}:{min} / rl:refresh:t:{tg_user_id}:{min},
                      AUTH_REFRESH_RATE_LIMIT_PER_MINUTE;
  - порядок: require_auth → rate_limit. Без валидного входа — 401, счётчик не
    трогается. FastAPI кэширует require_auth в запросе;
  - fail-open: пустой REDIS_URL или ошибка Redis → запрос проходит, WARNING с ИМЕНЕМ
    исключения. Текста исключения, initData, токена, tg_user_id, pid, REDIS_URL в логе нет.
    Ошибки входа сюда не доходят: они возникают раньше, в require_auth.

Предохранитель Redis (redis-breaker-1, D-7): после ошибки Redis процесс
REDIS_COOLDOWN_SECONDS секунд не обращается к Redis — RedisCounter сразу бросает
RedisCircuitOpen, а enforce_window отвечает тем же fail-open (WARNING «RedisCircuitOpen»).
Без предохранителя при недоступном Redis каждый запрос ждал бы connect + read в пуле
потоков. После паузы следующий запрос снова идёт в Redis: успех сбрасывает предохранитель,
ошибка включает его заново. Один предохранитель на процесс и REDIS_URL (_breaker_for).
selftest идёт без предохранителя.

EXPIRE NX требует Redis ≥ 7 (compose: redis:7-alpine). Самопроверка ниже идёт тем же путём.

Самопроверка на сервере (настоящий Redis):
    python -m app.rate_limit selftest
"""
from __future__ import annotations

import logging
import sys
import time
from collections.abc import Callable
from functools import lru_cache
from typing import Protocol

import redis
from fastapi import Depends, HTTPException, status

from app.config import Settings, get_settings
from app.session_auth import AuthContext, get_clock, require_auth

logger = logging.getLogger(__name__)

WINDOW_SECONDS = 60
KEY_TTL_SECONDS = 120
KEY_PREFIX = "rl:miniapp"
AUTH_KEY_PREFIX = "rl:auth"
REFRESH_KEY_PREFIX = "rl:refresh"
SELFTEST_KEY = "rl:selftest"
RATE_LIMITED_CODE = "RATE_LIMITED"
RATE_LIMITED_MESSAGE = "Слишком много запросов. Подождите минуту."
REDIS_COOLDOWN_SECONDS = 30  # redis-breaker-1: решение ШТАБа (К-5), в config не выносится
_FAIL_OPEN_LOG = "rate-limit: redis unavailable (%s), fail-open"


class Counter(Protocol):
    """Счётчик окна: увеличить ключ и вернуть новое значение."""

    def incr(self, key: str, ttl_seconds: int) -> int:
        """Первый INCR (результат 1) ставит ключу срок жизни ttl_seconds."""


class RedisCircuitOpen(Exception):
    """Предохранитель открыт: Redis недавно ошибся, обращения к нему нет."""


class RedisBreaker:
    """Предохранитель: после ошибки REDIS_COOLDOWN_SECONDS секунд к Redis не обращаться."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._tripped_at: float | None = None

    def is_open(self) -> bool:
        """True, пока с последней ошибки не прошло REDIS_COOLDOWN_SECONDS."""
        tripped_at = self._tripped_at
        if tripped_at is None:
            return False
        return self._clock() - tripped_at < REDIS_COOLDOWN_SECONDS

    def trip(self) -> None:
        """Запомнить момент ошибки Redis."""
        self._tripped_at = self._clock()

    def reset(self) -> None:
        """Сбросить предохранитель (Redis ответил)."""
        self._tripped_at = None


class RedisCounter:
    """Counter поверх redis-py: INCR и EXPIRE NX одной командой (MULTI/EXEC).

    Ключ без срока жизни не остаётся даже при обрыве между командами (6.7).
    С предохранителем: открыт → RedisCircuitOpen без обращения к Redis;
    ошибка Redis → trip() и то же исключение дальше; успех → reset().
    """

    def __init__(self, client: redis.Redis, breaker: RedisBreaker | None = None) -> None:
        self._client = client
        self._breaker = breaker

    def _incr(self, key: str, ttl_seconds: int) -> int:
        pipe = self._client.pipeline(transaction=True)
        pipe.incr(key)
        pipe.expire(key, ttl_seconds, nx=True)
        value, _ = pipe.execute()
        return int(value)

    def incr(self, key: str, ttl_seconds: int) -> int:
        breaker = self._breaker
        if breaker is None:
            return self._incr(key, ttl_seconds)
        if breaker.is_open():
            raise RedisCircuitOpen()
        try:
            value = self._incr(key, ttl_seconds)
        except Exception:
            breaker.trip()
            raise
        breaker.reset()
        return value


@lru_cache(maxsize=4)
def _redis_client(url: str, timeout_seconds: float) -> redis.Redis:
    """Один клиент (с пулом соединений) на процесс. Соединение — при первом запросе."""
    return redis.Redis.from_url(
        url,
        socket_timeout=timeout_seconds,
        socket_connect_timeout=timeout_seconds,
    )


@lru_cache(maxsize=4)
def _breaker_for(url: str) -> RedisBreaker:
    """Один предохранитель на процесс и URL Redis (как _redis_client)."""
    return RedisBreaker()


def _warn_fail_open(reason: str) -> None:
    # Только имя причины/исключения: без текста исключения (там бывает адрес Redis).
    logger.warning(_FAIL_OPEN_LOG, reason)


def get_counter(settings: Settings = Depends(get_settings)) -> Counter | None:
    """Зависимость: счётчик или None (fail-open). Тесты подставляют фейк."""
    if not settings.redis_url:
        _warn_fail_open("RedisUrlEmpty")
        return None
    try:
        client = _redis_client(settings.redis_url, settings.rate_limit_redis_timeout_seconds)
    except Exception as exc:  # noqa: BLE001 — любая ошибка клиента → fail-open
        _warn_fail_open(type(exc).__name__)
        return None
    return RedisCounter(client, breaker=_breaker_for(settings.redis_url))


def seconds_to_next_minute(now: float) -> int:
    """Секунд до конца текущей минуты: 1..60."""
    return WINDOW_SECONDS - int(now) % WINDOW_SECONDS


def _minute(now: float) -> int:
    return int(now) // WINDOW_SECONDS


def subject_key(prefix: str, *, pid: object | None, tg_user_id: int, now: float) -> str:
    """{prefix}:p:{pid}:{min} при pid, иначе {prefix}:t:{tg_user_id}:{min}."""
    if pid is not None:
        return f"{prefix}:p:{pid}:{_minute(now)}"
    return f"{prefix}:t:{tg_user_id}:{_minute(now)}"


def window_key(ctx: AuthContext, now: float) -> str:
    """Ключ окна /miniapp/v1/**: participant → p:{pid}; pre_participant и initData → t:{tg_user_id}."""
    pid = ctx.pid if ctx.kind == "participant" else None
    return subject_key(KEY_PREFIX, pid=pid, tg_user_id=ctx.tg_user_id, now=now)


def auth_window_key(tg_user_id: int, now: float) -> str:
    """POST /miniapp/v1/auth: rl:auth:{tg_user_id}:{min}."""
    return f"{AUTH_KEY_PREFIX}:{tg_user_id}:{_minute(now)}"


def refresh_window_key(*, pid: object | None, tg_user_id: int, now: float) -> str:
    """POST /miniapp/v1/auth/refresh: rl:refresh:p:{pid}:{min} / rl:refresh:t:{tg_user_id}:{min}."""
    return subject_key(REFRESH_KEY_PREFIX, pid=pid, tg_user_id=tg_user_id, now=now)


def enforce_window(counter: Counter | None, key: str, limit: int, now: float) -> None:
    """Общее окно: INCR ключа; больше limit → 429 RATE_LIMITED + Retry-After; ошибка → fail-open."""
    if counter is None:
        return
    try:
        count = counter.incr(key, KEY_TTL_SECONDS)
    except Exception as exc:  # noqa: BLE001 — fail-open на любую ошибку счётчика
        _warn_fail_open(type(exc).__name__)
        return
    if count > limit:
        logger.info("rate-limit: 429 (limit=%s/min)", limit)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"code": RATE_LIMITED_CODE, "message": RATE_LIMITED_MESSAGE},
            headers={"Retry-After": str(seconds_to_next_minute(now))},
        )


def rate_limit(
    ctx: AuthContext = Depends(require_auth),
    settings: Settings = Depends(get_settings),
    counter: Counter | None = Depends(get_counter),
    clock: Callable[[], float] = Depends(get_clock),
) -> None:
    """FastAPI-зависимость для ВСЕХ /miniapp/v1/** (подключена в main.py после require_auth).

    Синхронная: FastAPI выполняет её в пуле потоков, вызов Redis не блокирует event loop.
    """
    now = clock()
    enforce_window(counter, window_key(ctx, now), settings.rate_limit_per_minute, now)


def selftest(settings: Settings | None = None) -> int:
    """INCR + EXPIRE NX ключа rl:selftest в настоящем Redis (тот же RedisCounter). 0 — OK, 1 — FAIL."""
    settings = settings if settings is not None else get_settings()
    if not settings.redis_url:
        print("rate-limit selftest: FAIL RedisUrlEmpty")
        return 1
    try:
        client = _redis_client(settings.redis_url, settings.rate_limit_redis_timeout_seconds)
        RedisCounter(client).incr(SELFTEST_KEY, KEY_TTL_SECONDS)
    except Exception as exc:  # noqa: BLE001 — печатаем только имя исключения
        print(f"rate-limit selftest: FAIL {type(exc).__name__}")
        return 1
    print("rate-limit selftest: OK")
    return 0


def main(argv: list[str]) -> int:
    if argv[1:] == ["selftest"]:
        return selftest()
    print("usage: python -m app.rate_limit selftest", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
