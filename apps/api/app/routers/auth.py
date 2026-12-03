"""apps/api/app/routers/auth.py — вход и продление session_jwt (jwt-api-1, R-2026-11-29).

Подключается в main.py ОТДЕЛЬНО от общего роутера /miniapp/v1 (без require_auth и
rate_limit, Ш-18): у каждого маршрута свой порядок проверок и своё окно rate-limit.

POST /miniapp/v1/auth — тела нет; initData — заголовок X-Telegram-Init-Data (Ш-5):
  initData (TTL AUTH_INIT_DATA_MAX_AGE_SECONDS = 60 мин; 503 BOT_TOKEN, 401 TG_INIT_*) →
  секрет (503 SERVICE_MISCONFIGURED) → rate-limit rl:auth (429) → активный участник
  (find_active_participant) → typ=participant (sub = pid) или pre_participant
  (sub = tg_user_id); БД → 503 SERVICE_UNAVAILABLE. auth_time = iat = now.
POST /miniapp/v1/auth/refresh — тела нет; X-Telegram-Init-Data не читается:
  нет Authorization → 401 AUTH_TOKEN_MISSING; не «Bearer <token>» → 401 AUTH_TOKEN_INVALID;
  секрет → 503; проверка токена (истёк → AUTH_TOKEN_EXPIRED; истёкший не продлевается);
  tg_user_id (pre — из sub, participant — по pid); rate-limit rl:refresh (429);
  активный участник заново (Ш-1, Ш-4); auth_time — из старого; потолок → AUTH_SESSION_EXPIRED.
Ответ 200 {session_jwt, expires_in, api_version: "v1"}, Cache-Control: no-store.
Только чтение: строк в tg_user_registry не создаёт (Ш-26), commit нет. Доступ (Р-2) здесь
не проверяется — его проверяют маршруты, как раньше. Старый токен не отзывается.

Логи: токен, Authorization, initData — никогда; успех — «auth: typ=<typ>» без pid и sub.
"""
from __future__ import annotations

import logging
from collections.abc import Callable

from fastapi import APIRouter, Depends, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db.session import get_db_session
from app.participants import find_active_participant
from app.rate_limit import (
    Counter,
    auth_window_key,
    enforce_window,
    get_counter,
    refresh_window_key,
)
from app.session_auth import (
    TYP_PARTICIPANT,
    TYP_PRE_PARTICIPANT,
    auth_error,
    get_clock,
    issue_session_jwt,
    lookup_tg_user_id_or_error,
    service_unavailable,
    signing_secret_or_503,
    verify_bearer,
)
from app.telegram_init_data import INIT_DATA_HEADER, verify_init_data

logger = logging.getLogger(__name__)

API_VERSION = "v1"

router = APIRouter(prefix="/miniapp/v1/auth", tags=["auth"])


class SessionOut(BaseModel):
    session_jwt: str
    expires_in: int
    api_version: str


_RESPONSES = {
    401: {"description": "TG_INIT_MISSING / TG_INIT_INVALID / AUTH_TOKEN_* / AUTH_SESSION_EXPIRED"},
    429: {"description": "RATE_LIMITED, заголовок Retry-After"},
    503: {"description": "SERVICE_MISCONFIGURED / SERVICE_UNAVAILABLE"},
}


def _active_subject(session: Session, tg_user_id: int) -> tuple[str, str]:
    """(typ, sub) по активному участнику; БД → 503. Только чтение, без commit."""
    try:
        found = find_active_participant(session, tg_user_id)
    except SQLAlchemyError as exc:
        logger.error("auth: ошибка БД (%s) — 503", type(exc).__name__)
        raise service_unavailable() from None
    finally:
        try:
            session.rollback()
        except SQLAlchemyError as rb_exc:
            logger.error("auth: rollback failed (%s)", type(rb_exc).__name__)
    if found is None:
        return TYP_PRE_PARTICIPANT, str(tg_user_id)
    return TYP_PARTICIPANT, str(found[0])


def _session_response(settings: Settings, *, typ: str, sub: str, auth_time: int, now: int):
    token, exp = issue_session_jwt(settings, typ=typ, sub=sub, auth_time=auth_time, now=now)
    logger.info("auth: typ=%s", typ)
    body = SessionOut(session_jwt=token, expires_in=exp - now, api_version=API_VERSION)
    return JSONResponse(content=body.model_dump(), headers={"Cache-Control": "no-store"})


@router.post("", response_model=SessionOut, responses=_RESPONSES)
def post_auth(
    x_telegram_init_data: str | None = Header(default=None, alias=INIT_DATA_HEADER),
    settings: Settings = Depends(get_settings),
    session: Session = Depends(get_db_session),
    counter: Counter | None = Depends(get_counter),
    clock: Callable[[], float] = Depends(get_clock),
) -> JSONResponse:
    """Вход: initData (не старше 60 мин) → session_jwt. 401 раньше 503 по секрету и раньше 429."""
    ctx = verify_init_data(
        x_telegram_init_data, settings, max_age_seconds=settings.auth_init_data_max_age_seconds
    )
    signing_secret_or_503(settings)
    now_f = clock()
    enforce_window(
        counter, auth_window_key(ctx.tg_user_id, now_f), settings.auth_rate_limit_per_minute, now_f
    )
    typ, sub = _active_subject(session, ctx.tg_user_id)
    now = int(now_f)
    return _session_response(settings, typ=typ, sub=sub, auth_time=now, now=now)


@router.post("/refresh", response_model=SessionOut, responses=_RESPONSES)
def post_auth_refresh(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    session: Session = Depends(get_db_session),
    counter: Counter | None = Depends(get_counter),
    clock: Callable[[], float] = Depends(get_clock),
) -> JSONResponse:
    """Продление: живой session_jwt → новый; auth_time переносится; потолок 24 ч."""
    if authorization is None:
        raise auth_error("AUTH_TOKEN_MISSING", "missing")
    now_f = clock()
    claims = verify_bearer(authorization, settings, now_f)

    if claims.typ == TYP_PRE_PARTICIPANT:
        if claims.tg_user_id is None:
            raise auth_error("AUTH_TOKEN_INVALID", "claims")
        tg_user_id = claims.tg_user_id
        rl_key = refresh_window_key(pid=None, tg_user_id=tg_user_id, now=now_f)
    else:
        if claims.pid is None:
            raise auth_error("AUTH_TOKEN_INVALID", "claims")
        tg_user_id = lookup_tg_user_id_or_error(session, claims.pid)
        rl_key = refresh_window_key(pid=claims.pid, tg_user_id=tg_user_id, now=now_f)
    enforce_window(counter, rl_key, settings.auth_refresh_rate_limit_per_minute, now_f)

    typ, sub = _active_subject(session, tg_user_id)
    now = int(now_f)
    ceiling = claims.auth_time + settings.session_max_age_seconds
    new_exp = min(now + settings.session_jwt_ttl_seconds, ceiling)
    if new_exp == ceiling and new_exp <= claims.exp:
        raise auth_error("AUTH_SESSION_EXPIRED", "ceiling")
    return _session_response(settings, typ=typ, sub=sub, auth_time=claims.auth_time, now=now)
