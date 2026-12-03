"""apps/api/app/session_auth.py — session_jwt и вход в /miniapp/v1 (jwt-api-1, R-2026-11-29).

Токен (6.2): заголовок {alg: HS256, typ: JWT, kid}; claims sub, typ, auth_time, iat, exp.
  - typ=participant:      sub = str(pid);
  - typ=pre_participant:  sub = str(tg_user_id) из проверенной initData (до first-launch);
  - exp = min(iat + SESSION_JWT_TTL_SECONDS, auth_time + SESSION_MAX_AGE_SECONDS) (Ш-16).
Алгоритм жёстко HS256: «alg: none», HS512 и любые другие — 401 AUTH_TOKEN_INVALID.
kid → SESSION_JWT_SECRET; kid_prev → SESSION_JWT_SECRET_PREV (смена ключа, только проверка).
Срок (exp, iat) проверяется по get_clock с допуском SESSION_JWT_LEEWAY_SECONDS.

Вход в маршруты /miniapp/v1 (require_auth, 6.3):
  1. есть Authorization → проверяется только он (Ш-20); typ=participant → pid ищется
     в tg_user_registry (любая строка, в том числе tombstoned: дальше роутер отдаёт 404
     как сейчас, Ш-4); к БД — только в этой ветке;
  2. нет Authorization и INIT_DATA_FALLBACK_ENABLED → initData, как раньше (24 ч, коды прежние);
  3. иначе → 401 AUTH_TOKEN_MISSING.
require_participant: typ=pre_participant → 403 AUTH_PARTICIPANT_REQUIRED (до БД).
JWT не отзывается и новой проверки доступа не вводит (R-2026-11-29 §3 п.3): участник,
доступ и пауза проверяются роутерами в БД на каждом запросе, как раньше.

Логи: токен, заголовок Authorization, initData — никогда; на отказ — только причина.
"""
from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

import jwt
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db.models import TgUserRegistry
from app.db.session import get_db_session
from app.telegram_init_data import INIT_DATA_HEADER, verify_init_data

logger = logging.getLogger(__name__)

ALGORITHM = "HS256"
MIN_SECRET_BYTES = 32
TYP_PARTICIPANT = "participant"
TYP_PRE_PARTICIPANT = "pre_participant"
_TOKEN_TYPES = (TYP_PARTICIPANT, TYP_PRE_PARTICIPANT)
_REQUIRED_CLAIMS = ["sub", "typ", "auth_time", "iat", "exp"]
_BEARER_PREFIX = "bearer "

AuthKind = Literal["participant", "pre_participant", "init_data"]


@dataclass(frozen=True)
class AuthContext:
    """Кто вошёл. Поле tg_user_id — как у InitDataContext: обработчики не меняются."""

    kind: AuthKind
    tg_user_id: int
    pid: uuid.UUID | None
    auth_time: int | None


@dataclass(frozen=True)
class SessionClaims:
    """Проверенные claims session_jwt."""

    typ: str
    sub: str
    auth_time: int
    iat: int
    exp: int
    pid: uuid.UUID | None
    tg_user_id: int | None  # только у pre_participant


class SessionTokenError(Exception):
    """Отказ по токену. reason — только в лог; code — клиенту."""

    def __init__(self, code: str, reason: str) -> None:
        super().__init__(reason)
        self.code = code
        self.reason = reason


def get_clock() -> Callable[[], float]:
    """Зависимость: источник времени (unix-секунды). Тесты подставляют фейк.

    Тот же объект реэкспортирует app.rate_limit (одна подмена в тестах закрывает оба модуля).
    """
    return time.time


def _error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})


_MESSAGES = {
    "AUTH_TOKEN_MISSING": "Нет токена сессии. Переоткройте Mini App.",
    "AUTH_TOKEN_INVALID": "Токен сессии недействителен. Переоткройте Mini App.",
    "AUTH_TOKEN_EXPIRED": "Срок токена сессии истёк.",
    "AUTH_SESSION_EXPIRED": "Сессия закончилась. Переоткройте Mini App.",
    "AUTH_PARTICIPANT_REQUIRED": "Сначала завершите вход участника.",
}


def auth_error(code: str, reason: str) -> HTTPException:
    """401 (или 403 для AUTH_PARTICIPANT_REQUIRED) с логом только причины."""
    logger.info("auth отклонён: reason=%s", reason)
    status_code = (
        status.HTTP_403_FORBIDDEN
        if code == "AUTH_PARTICIPANT_REQUIRED"
        else status.HTTP_401_UNAUTHORIZED
    )
    return _error(status_code, code, _MESSAGES[code])


def service_misconfigured() -> HTTPException:
    return _error(
        status.HTTP_503_SERVICE_UNAVAILABLE, "SERVICE_MISCONFIGURED", "Сервис временно недоступен"
    )


def service_unavailable() -> HTTPException:
    return _error(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "SERVICE_UNAVAILABLE",
        "Сервис временно недоступен. Попробуйте позже.",
    )


def _usable_secret(secret: str) -> bool:
    return len(secret.encode("utf-8")) >= MIN_SECRET_BYTES


def signing_secret_or_503(settings: Settings) -> str:
    """Текущий секрет подписи; пустой или короче 32 байт → 503 SERVICE_MISCONFIGURED."""
    secret = settings.session_jwt_secret.get_secret_value()
    if not _usable_secret(secret):
        logger.error("session_jwt: SESSION_JWT_SECRET не задан или короче 32 байт — 503")
        raise service_misconfigured()
    return secret


def _verification_secret(kid: Any, settings: Settings) -> str | None:
    if not isinstance(kid, str) or not kid:
        return None
    if kid == settings.session_jwt_kid:
        return settings.session_jwt_secret.get_secret_value()
    prev = settings.session_jwt_secret_prev.get_secret_value()
    if settings.session_jwt_kid_prev and kid == settings.session_jwt_kid_prev and _usable_secret(prev):
        return prev
    return None


def compute_exp(*, now: int, auth_time: int, settings: Settings) -> int:
    """exp = min(now + ttl, auth_time + max_age) (Ш-16)."""
    return min(now + settings.session_jwt_ttl_seconds, auth_time + settings.session_max_age_seconds)


def issue_session_jwt(
    settings: Settings, *, typ: str, sub: str, auth_time: int, now: int
) -> tuple[str, int]:
    """Подписать новый session_jwt. Возвращает (токен, exp). Секрет проверяет вызывающий."""
    if typ not in _TOKEN_TYPES:
        raise ValueError("unknown token typ")
    secret = signing_secret_or_503(settings)
    exp = compute_exp(now=now, auth_time=auth_time, settings=settings)
    payload = {"sub": sub, "typ": typ, "auth_time": auth_time, "iat": now, "exp": exp}
    token = jwt.encode(
        payload, secret, algorithm=ALGORITHM, headers={"kid": settings.session_jwt_kid}
    )
    return token, exp


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def decode_session_jwt(token: str, settings: Settings, now: float) -> SessionClaims:
    """Проверка 6.2. Ошибка → SessionTokenError (AUTH_TOKEN_INVALID / AUTH_TOKEN_EXPIRED)."""
    invalid = "AUTH_TOKEN_INVALID"
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError:
        raise SessionTokenError(invalid, "malformed") from None
    if header.get("alg") != ALGORITHM:
        raise SessionTokenError(invalid, "alg")
    secret = _verification_secret(header.get("kid"), settings)
    if secret is None:
        raise SessionTokenError(invalid, "kid")
    try:
        # Срок проверяем ниже по get_clock (тестируемые часы); подпись, alg и
        # обязательные claims — здесь.
        claims = jwt.decode(
            token,
            secret,
            algorithms=[ALGORITHM],
            options={
                "require": _REQUIRED_CLAIMS,
                "verify_exp": False,
                "verify_iat": False,
                "verify_nbf": False,
            },
        )
    except jwt.PyJWTError:
        raise SessionTokenError(invalid, "invalid") from None

    sub, typ = claims.get("sub"), claims.get("typ")
    auth_time, iat, exp = claims.get("auth_time"), claims.get("iat"), claims.get("exp")
    if not (_is_int(auth_time) and _is_int(iat) and _is_int(exp)):
        raise SessionTokenError(invalid, "claims")
    if typ not in _TOKEN_TYPES:
        raise SessionTokenError(invalid, "typ")
    if not isinstance(sub, str):
        raise SessionTokenError(invalid, "sub")

    leeway = settings.session_jwt_leeway_seconds
    if exp > auth_time + settings.session_max_age_seconds + leeway:
        raise SessionTokenError(invalid, "max_age")
    if iat > now + leeway:
        raise SessionTokenError(invalid, "iat")
    if now > exp + leeway:
        raise SessionTokenError("AUTH_TOKEN_EXPIRED", "expired")

    pid: uuid.UUID | None = None
    tg_user_id: int | None = None
    if typ == TYP_PARTICIPANT:
        try:
            pid = uuid.UUID(sub)
        except ValueError:
            raise SessionTokenError(invalid, "sub") from None
        if str(pid) != sub:
            raise SessionTokenError(invalid, "sub")
    else:
        if not (sub.isascii() and sub.isdigit()) or str(int(sub)) != sub or int(sub) <= 0:
            raise SessionTokenError(invalid, "sub")
        tg_user_id = int(sub)
    return SessionClaims(
        typ=typ, sub=sub, auth_time=auth_time, iat=iat, exp=exp, pid=pid, tg_user_id=tg_user_id
    )


def parse_bearer(authorization: str) -> str | None:
    """«Bearer <token>» → token; иначе None."""
    if len(authorization) <= len(_BEARER_PREFIX):
        return None
    if authorization[: len(_BEARER_PREFIX)].lower() != _BEARER_PREFIX:
        return None
    token = authorization[len(_BEARER_PREFIX):].strip()
    if not token or " " in token:
        return None
    return token


def tg_user_id_for_pid(session: Session, pid: uuid.UUID) -> int | None:
    """tg_user_id по pid (любая строка, в том числе tombstoned). Только чтение."""
    table = TgUserRegistry.__table__
    row = session.execute(select(table.c.tg_user_id).where(table.c.pid == pid)).first()
    return None if row is None else int(row.tg_user_id)


def lookup_tg_user_id_or_error(session: Session, pid: uuid.UUID) -> int:
    """pid → tg_user_id; нет строки → 401 AUTH_TOKEN_INVALID; БД → 503 SERVICE_UNAVAILABLE."""
    try:
        tg_user_id = tg_user_id_for_pid(session, pid)
    except SQLAlchemyError as exc:
        logger.error("auth: ошибка БД (%s) — 503", type(exc).__name__)
        raise service_unavailable() from None
    finally:
        try:
            session.rollback()  # только чтение: транзакцию закрываем
        except SQLAlchemyError as rb_exc:
            logger.error("auth: rollback failed (%s)", type(rb_exc).__name__)
    if tg_user_id is None:
        raise auth_error("AUTH_TOKEN_INVALID", "pid_unknown")
    return tg_user_id


def verify_bearer(
    authorization: str, settings: Settings, now: float
) -> SessionClaims:
    """Формат Bearer → секрет (503) → проверка 6.2. Ошибки — HTTPException."""
    token = parse_bearer(authorization)
    if token is None:
        raise auth_error("AUTH_TOKEN_INVALID", "not_bearer")
    signing_secret_or_503(settings)
    try:
        return decode_session_jwt(token, settings, now)
    except SessionTokenError as exc:
        raise auth_error(exc.code, exc.reason) from None


def require_auth(
    authorization: str | None = Header(default=None),
    x_telegram_init_data: str | None = Header(default=None, alias=INIT_DATA_HEADER),
    settings: Settings = Depends(get_settings),
    session: Session = Depends(get_db_session),
    clock: Callable[[], float] = Depends(get_clock),
) -> AuthContext:
    """FastAPI-зависимость для ВСЕХ маршрутов /miniapp/v1/** (main.py), кроме /auth*.

    Синхронная: FastAPI выполняет её в пуле потоков, запрос к БД не блокирует event loop.
    """
    if authorization is not None:
        claims = verify_bearer(authorization, settings, clock())
        if claims.typ == TYP_PRE_PARTICIPANT:
            if claims.tg_user_id is None:
                raise auth_error("AUTH_TOKEN_INVALID", "claims")
            return AuthContext(
                kind="pre_participant",
                tg_user_id=claims.tg_user_id,
                pid=None,
                auth_time=claims.auth_time,
            )
        if claims.pid is None:
            raise auth_error("AUTH_TOKEN_INVALID", "claims")
        tg_user_id = lookup_tg_user_id_or_error(session, claims.pid)
        return AuthContext(
            kind="participant", tg_user_id=tg_user_id, pid=claims.pid, auth_time=claims.auth_time
        )

    if settings.init_data_fallback_enabled:
        ctx = verify_init_data(
            x_telegram_init_data, settings, max_age_seconds=settings.init_data_max_age_seconds
        )
        return AuthContext(kind="init_data", tg_user_id=ctx.tg_user_id, pid=None, auth_time=None)

    raise auth_error("AUTH_TOKEN_MISSING", "missing")


def require_participant(ctx: AuthContext = Depends(require_auth)) -> AuthContext:
    """Маршруты участника: токен pre_participant → 403 AUTH_PARTICIPANT_REQUIRED (до БД)."""
    if ctx.kind == "pre_participant":
        raise auth_error("AUTH_PARTICIPANT_REQUIRED", "typ")
    return ctx
