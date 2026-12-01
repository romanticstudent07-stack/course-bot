"""jwt-api-1: POST /miniapp/v1/auth и /auth/refresh (docs/tasks/jwt-api-1.md, раздел 8, T11–T15).

T11 — без БД (api_client, БД недоступна). T12–T15 — с БД (db_api_client), только CI.
"""
from __future__ import annotations

import time
import uuid

import jwt
import pytest
from sqlalchemy import text

from app.rate_limit import get_counter
from app.session_auth import get_clock
from app.telegram_init_data import INIT_DATA_HEADER
from tests.conftest import (
    FAKE_BOT_TOKEN,
    TEST_JWT_KID,
    TEST_JWT_SECRET,
    TEST_USER_ID,
    UNREACHABLE_DSN,
    bearer,
    count_registry_rows,
    make_session_jwt,
    valid_init_data,
)

AUTH = "/miniapp/v1/auth"
REFRESH = "/miniapp/v1/auth/refresh"
FIRST_LAUNCH = "/miniapp/v1/onboarding/first-launch"
DAY_CURRENT = "/miniapp/v1/day/current"
ADULT = {"birth_date": "1990-01-01", "consents": ["C0", "C1"]}


class FakeCounter:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.values: dict[str, int] = {}

    def incr(self, key: str, ttl_seconds: int) -> int:
        self.calls.append(key)
        self.values[key] = self.values.get(key, 0) + 1
        return self.values[key]


def _claims(token: str) -> dict:
    return jwt.decode(token, TEST_JWT_SECRET, algorithms=["HS256"], options={"verify_exp": False})


def _init(**kw) -> dict[str, str]:
    return {INIT_DATA_HEADER: valid_init_data(**kw)}


# ---------------------------- T11: /auth без БД ----------------------------


def test_t11_stale_init_data_401(api_client):
    r = api_client.post(AUTH, headers=_init(auth_date=int(time.time()) - 61 * 60))
    assert r.status_code == 401
    assert r.json()["code"] == "TG_INIT_INVALID"


def test_t11_missing_header_401_even_with_empty_secret(api_client):
    from app.config import Settings, get_settings

    r = api_client.post(AUTH)
    assert r.status_code == 401
    assert r.json()["code"] == "TG_INIT_MISSING"
    api_client.app.dependency_overrides[get_settings] = lambda: Settings(
        bot_token=FAKE_BOT_TOKEN, database_url=UNREACHABLE_DSN, session_jwt_secret=""
    )
    r = api_client.post(AUTH)
    assert r.status_code == 401
    assert r.json()["code"] == "TG_INIT_MISSING"


def test_t11_eleventh_call_429_and_bad_init_data_not_counted(api_client):
    counter = FakeCounter()
    api_client.app.dependency_overrides[get_counter] = lambda: counter
    codes = [api_client.post(AUTH, headers=_init()).status_code for _ in range(11)]
    # БД недоступна → 503 после окна, но не 429; 11-й — 429.
    assert 429 not in codes[:10]
    assert codes[10] == 429
    assert len(counter.calls) == 11
    assert all(k.startswith(f"rl:auth:{TEST_USER_ID}:") for k in counter.calls)
    r = api_client.post(AUTH, headers={INIT_DATA_HEADER: "user=%7B%7D&hash=bad"})
    assert r.status_code == 401
    assert r.json()["code"] == "TG_INIT_INVALID"
    assert len(counter.calls) == 11  # Ш-9: 401 раньше 429, счётчик не растёт
    r = api_client.post(AUTH, headers=_init(auth_date=int(time.time()) - 61 * 60))
    assert r.status_code == 401
    assert len(counter.calls) == 11


def test_t11_refresh_codes_without_db(api_client):
    r = api_client.post(REFRESH, headers=_init())  # initData на refresh не читается
    assert r.status_code == 401
    assert r.json()["code"] == "AUTH_TOKEN_MISSING"
    r = api_client.post(REFRESH, headers={"Authorization": "Token abc"})
    assert r.status_code == 401
    assert r.json()["code"] == "AUTH_TOKEN_INVALID"
    expired = make_session_jwt(str(TEST_USER_ID), "pre_participant", iat=int(time.time()) - 7200)
    r = api_client.post(REFRESH, headers=bearer(expired))
    assert r.status_code == 401
    assert r.json()["code"] == "AUTH_TOKEN_EXPIRED"


# ---------------------------- T12–T15: с БД (только CI) ----------------------------


def _first_launch(client) -> str:
    r = client.post(FIRST_LAUNCH, json=ADULT, headers=_init())
    assert r.status_code == 201, r.text
    return r.json()["pid"]


def test_t12_auth_pre_participant_then_participant(db_api_client):
    r = db_api_client.post(AUTH, headers=_init())
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) == {"session_jwt", "expires_in", "api_version"}
    assert body["expires_in"] == 3600
    assert body["api_version"] == "v1"
    assert r.headers["Cache-Control"] == "no-store"
    header = jwt.get_unverified_header(body["session_jwt"])
    assert header["alg"] == "HS256"
    assert header["kid"] == TEST_JWT_KID
    claims = _claims(body["session_jwt"])
    assert claims["typ"] == "pre_participant"
    assert claims["sub"] == str(TEST_USER_ID)
    assert claims["auth_time"] == claims["iat"]
    assert claims["exp"] == claims["iat"] + 3600

    pid = _first_launch(db_api_client)
    r = db_api_client.post(AUTH, headers=_init())
    assert r.status_code == 200
    claims = _claims(r.json()["session_jwt"])
    assert claims["typ"] == "participant"
    assert claims["sub"] == pid


def test_t13_refresh_pre_to_participant_keeps_auth_time(db_api_client):
    pre = db_api_client.post(AUTH, headers=_init()).json()["session_jwt"]
    pre_claims = _claims(pre)
    pid = _first_launch(db_api_client)
    r = db_api_client.post(REFRESH, headers=bearer(pre))
    assert r.status_code == 200, r.text
    assert r.headers["Cache-Control"] == "no-store"
    claims = _claims(r.json()["session_jwt"])
    assert claims["typ"] == "participant"
    assert claims["sub"] == pid
    assert claims["auth_time"] == pre_claims["auth_time"]  # Ш-1
    # токен с pid открывает маршрут участника
    r2 = db_api_client.get(DAY_CURRENT, headers=bearer(r.json()["session_jwt"]))
    assert r2.status_code != 403


def test_t13_refresh_near_ceiling_and_session_expired(db_api_client):
    now = int(time.time())
    db_api_client.app.dependency_overrides[get_clock] = lambda: (lambda: float(now))
    sub = str(TEST_USER_ID)
    auth_time = now - 85_000  # потолок = now + 1400
    old = make_session_jwt(sub, "pre_participant", auth_time=auth_time, iat=now - 3000)
    assert _claims(old)["exp"] == now + 600
    r = db_api_client.post(REFRESH, headers=bearer(old))
    assert r.status_code == 200, r.text
    claims = _claims(r.json()["session_jwt"])
    assert claims["exp"] == auth_time + 86400  # Ш-16
    assert claims["auth_time"] == auth_time
    assert r.json()["expires_in"] == 1400
    # новый exp == потолок и не позже exp старого → AUTH_SESSION_EXPIRED (Ш-37)
    r = db_api_client.post(REFRESH, headers=bearer(r.json()["session_jwt"]))
    assert r.status_code == 401
    assert r.json()["code"] == "AUTH_SESSION_EXPIRED"


def test_t13_participant_token_on_first_launch_same_pid(db_api_client, db_engine):
    pid = _first_launch(db_api_client)
    token = db_api_client.post(AUTH, headers=_init()).json()["session_jwt"]
    assert _claims(token)["typ"] == "participant"
    r = db_api_client.post(FIRST_LAUNCH, json=ADULT, headers=bearer(token))
    assert r.status_code == 201, r.text
    assert r.json()["pid"] == pid
    assert count_registry_rows(db_engine, TEST_USER_ID) == 1


def test_t14_tombstoned_pid(db_api_client, db_engine):
    pid = _first_launch(db_api_client)
    token = make_session_jwt(pid, "participant")
    with db_engine.begin() as conn:
        conn.execute(
            text("UPDATE tg_user_registry SET tombstoned_at = now() WHERE pid = :p"),
            {"p": uuid.UUID(pid)},
        )
    r = db_api_client.get(DAY_CURRENT, headers=bearer(token))
    assert r.status_code == 404
    assert r.json()["code"] == "PARTICIPANT_NOT_FOUND"
    r = db_api_client.post(REFRESH, headers=bearer(token))
    assert r.status_code == 200, r.text
    claims = _claims(r.json()["session_jwt"])
    assert claims["typ"] == "pre_participant"
    assert claims["sub"] == str(TEST_USER_ID)
    # pid, которого нет в tg_user_registry → AUTH_TOKEN_INVALID
    r = db_api_client.get(DAY_CURRENT, headers=bearer(make_session_jwt(str(uuid.uuid4()))))
    assert r.status_code == 401
    assert r.json()["code"] == "AUTH_TOKEN_INVALID"


@pytest.mark.parametrize("with_participant", [False, True])
def test_t15_auth_and_refresh_do_not_write_registry(db_api_client, db_engine, with_participant):
    if with_participant:
        _first_launch(db_api_client)
    before = count_registry_rows(db_engine)
    r = db_api_client.post(AUTH, headers=_init())
    assert r.status_code == 200
    r = db_api_client.post(REFRESH, headers=bearer(r.json()["session_jwt"]))
    assert r.status_code == 200
    assert count_registry_rows(db_engine) == before
