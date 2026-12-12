"""jwt-api-1: session_jwt и вход в /miniapp/v1 (docs/tasks/jwt-api-1.md, раздел 8, T1–T10).

Без БД: api_client (БД недоступна), фейковые часы и счётчик. В БД ходит только ветка
typ=participant в require_auth — здесь она подменяется (monkeypatch tg_user_id_for_pid).
"""
from __future__ import annotations

import logging
import time
import uuid

import jwt
import pytest
from fastapi import HTTPException

import app.session_auth as sa
from app.config import Settings, get_settings
from app.rate_limit import (
    RedisCounter,
    auth_window_key,
    get_counter,
    refresh_window_key,
    window_key,
)
from app.session_auth import (
    AuthContext,
    SessionTokenError,
    decode_session_jwt,
    get_clock,
    issue_session_jwt,
    require_auth,
    require_participant,
)
from app.telegram_init_data import INIT_DATA_HEADER
from tests.conftest import (
    FAKE_BOT_TOKEN,
    TEST_JWT_KID,
    TEST_JWT_SECRET,
    TEST_USER_ID,
    UNREACHABLE_DSN,
    bearer,
    make_session_jwt,
    valid_init_data,
)

PID = uuid.UUID("3f1c2d4e-5a6b-4c7d-8e9f-0a1b2c3d4e5f")
PRE_SUB = str(TEST_USER_ID)
OTHER_SECRET = "another-test-secret-for-pytest-only-0123456789"
PREV_SECRET = "previous-test-secret-for-pytest-only-987654321"
NOW = 1_800_000_000
FORM_CONFIG = "/miniapp/v1/onboarding/form/config"  # require_auth, без БД
ME_CARD = "/miniapp/v1/me/card"  # require_participant

# 17 маршрутов участника (6.4) — require_participant.
PARTICIPANT_ROUTES = {
    ("GET", "/miniapp/v1/onboarding/form"),
    ("POST", "/miniapp/v1/onboarding/form"),
    ("GET", "/miniapp/v1/day/current"),
    ("POST", "/miniapp/v1/day/test-enter"),
    ("PUT", "/miniapp/v1/day/marks"),
    ("POST", "/miniapp/v1/day/report/submit"),
    ("GET", "/miniapp/v1/pause"),
    ("POST", "/miniapp/v1/pause/request"),
    ("POST", "/miniapp/v1/pause/cancel"),
    ("POST", "/miniapp/v1/pause/resume"),
    ("POST", "/miniapp/v1/pause/reschedule"),
    ("GET", "/miniapp/v1/checkup/config"),
    ("GET", "/miniapp/v1/checkup/status"),
    ("POST", "/miniapp/v1/checkup/submit"),
    ("GET", "/miniapp/v1/me/card"),
    ("GET", "/miniapp/v1/me/change-map"),
    ("POST", "/miniapp/v1/support/question"),
}


def settings(**kw) -> Settings:
    base = dict(
        bot_token=FAKE_BOT_TOKEN,
        database_url=UNREACHABLE_DSN,
        session_jwt_secret=TEST_JWT_SECRET,
        session_jwt_kid=TEST_JWT_KID,
    )
    base.update(kw)
    return Settings(**base)


def code_of(token: str, s: Settings | None = None, now: float = NOW) -> str:
    with pytest.raises(SessionTokenError) as ei:
        decode_session_jwt(token, s or settings(), now)
    return ei.value.code


def tok(sub: str = str(PID), typ: str = "participant", **kw) -> str:
    kw.setdefault("iat", NOW)
    return make_session_jwt(sub, typ, **kw)


class FakeClock:
    def __init__(self, now: float) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


class FakeCounter:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.values: dict[str, int] = {}

    def incr(self, key: str, ttl_seconds: int) -> int:
        self.calls.append(key)
        self.values[key] = self.values.get(key, 0) + 1
        return self.values[key]


@pytest.fixture
def client(api_client):
    """api_client + подмена настроек, часов и счётчика; set_settings(**kw) меняет настройки."""
    app = api_client.app
    state = {"settings": settings(), "clock": FakeClock(time.time()), "counter": FakeCounter()}
    app.dependency_overrides[get_settings] = lambda: state["settings"]
    app.dependency_overrides[get_clock] = lambda: state["clock"]
    app.dependency_overrides[get_counter] = lambda: state["counter"]

    def set_settings(**kw) -> None:
        state["settings"] = settings(**kw)

    api_client.state = state
    api_client.set_settings = set_settings
    return api_client


@pytest.fixture
def known_pid(monkeypatch):
    """Ветка participant без БД: pid → TEST_USER_ID (любой pid известен)."""
    monkeypatch.setattr(sa, "tg_user_id_for_pid", lambda session, pid: TEST_USER_ID)


# ---------------------------- T1: подпись, alg, kid ----------------------------


def test_t1_alg_none_rejected():
    token = jwt.encode(
        {"sub": str(PID), "typ": "participant", "auth_time": NOW, "iat": NOW, "exp": NOW + 3600},
        None,
        algorithm="none",
        headers={"kid": TEST_JWT_KID},
    )
    assert code_of(token) == "AUTH_TOKEN_INVALID"


def test_t1_hs512_rejected():
    assert code_of(tok(alg="HS512")) == "AUTH_TOKEN_INVALID"


def test_t1_foreign_key_rejected():
    assert code_of(tok(secret=OTHER_SECRET)) == "AUTH_TOKEN_INVALID"


def test_t1_unknown_or_missing_kid_rejected():
    assert code_of(tok(kid="nope")) == "AUTH_TOKEN_INVALID"
    assert code_of(tok(kid=None)) == "AUTH_TOKEN_INVALID"


def test_t1_tampered_signature_rejected():
    token = tok()
    head, payload, sig = token.split(".")
    bad_sig = ("A" if sig[0] != "A" else "B") + sig[1:]
    assert code_of(f"{head}.{payload}.{bad_sig}") == "AUTH_TOKEN_INVALID"
    assert code_of("not-a-jwt") == "AUTH_TOKEN_INVALID"


def test_t1_bad_claims_rejected():
    assert code_of(tok(typ="admin")) == "AUTH_TOKEN_INVALID"
    assert code_of(tok(sub="not-a-uuid")) == "AUTH_TOKEN_INVALID"
    assert code_of(tok(sub="-5", typ="pre_participant")) == "AUTH_TOKEN_INVALID"
    # exp дальше потолка сессии (auth_time + 24 ч + leeway)
    assert code_of(tok(auth_time=NOW - 86400, exp=NOW + 3600)) == "AUTH_TOKEN_INVALID"
    missing_typ = jwt.encode(
        {"sub": str(PID), "auth_time": NOW, "iat": NOW, "exp": NOW + 3600},
        TEST_JWT_SECRET,
        algorithm="HS256",
        headers={"kid": TEST_JWT_KID},
    )
    assert code_of(missing_typ) == "AUTH_TOKEN_INVALID"


def test_t1_http_bad_tokens_401(client):
    for token in (tok(alg="HS512", iat=None), tok(secret=OTHER_SECRET, iat=None), tok(kid="x", iat=None)):
        r = client.get(FORM_CONFIG, headers=bearer(token))
        assert r.status_code == 401
        assert r.json()["code"] == "AUTH_TOKEN_INVALID"
    r = client.get(FORM_CONFIG, headers={"Authorization": "Basic abc"})
    assert r.status_code == 401
    assert r.json()["code"] == "AUTH_TOKEN_INVALID"


# ---------------------------- T2: kid_prev ----------------------------


def test_t2_prev_key_accepted():
    s = settings(session_jwt_secret_prev=PREV_SECRET, session_jwt_kid_prev="old-k0")
    claims = decode_session_jwt(tok(kid="old-k0", secret=PREV_SECRET), s, NOW)
    assert claims.pid == PID
    # без настроенного kid_prev — неизвестный kid
    assert code_of(tok(kid="old-k0", secret=PREV_SECRET)) == "AUTH_TOKEN_INVALID"
    # kid_prev с подписью текущим секретом — подпись не сходится
    assert code_of(tok(kid="old-k0"), s) == "AUTH_TOKEN_INVALID"


# ---------------------------- T3: истечение ----------------------------


def test_t3_expired_beyond_leeway():
    token = tok()  # exp = NOW + 3600, leeway 30
    assert decode_session_jwt(token, settings(), NOW + 3600 + 30).pid == PID
    assert code_of(token, now=NOW + 3600 + 31) == "AUTH_TOKEN_EXPIRED"


def test_t3_http_expired_with_fake_clock(client):
    t0 = 1_900_000_000
    client.state["clock"].now = t0 + 3600 + 31
    r = client.get(FORM_CONFIG, headers=bearer(tok(sub=PRE_SUB, typ="pre_participant", iat=t0)))
    assert r.status_code == 401
    assert r.json()["code"] == "AUTH_TOKEN_EXPIRED"
    client.state["clock"].now = t0 + 10
    r = client.get(FORM_CONFIG, headers=bearer(tok(sub=PRE_SUB, typ="pre_participant", iat=t0)))
    assert r.status_code == 200


# ---------------------------- T4: Bearer vs initData ----------------------------


def test_t4_bearer_checked_alone(client):
    pre = make_session_jwt(PRE_SUB, "pre_participant")
    r = client.get(FORM_CONFIG, headers={**bearer(pre), INIT_DATA_HEADER: "user=%7B%7D&hash=bad"})
    assert r.status_code == 200
    # битый Bearer + валидная initData → только Bearer, 401
    r = client.get(
        FORM_CONFIG, headers={**bearer("garbage"), INIT_DATA_HEADER: valid_init_data()}
    )
    assert r.status_code == 401
    assert r.json()["code"] == "AUTH_TOKEN_INVALID"


def test_t4_nothing_flag_on_tg_init_missing(client):
    r = client.get(FORM_CONFIG)
    assert r.status_code == 401
    assert r.json()["code"] == "TG_INIT_MISSING"
    assert client.get(FORM_CONFIG, headers={INIT_DATA_HEADER: valid_init_data()}).status_code == 200


def test_t4_flag_off(client):
    client.set_settings(init_data_fallback_enabled=False)
    r = client.get(FORM_CONFIG)
    assert r.status_code == 401
    assert r.json()["code"] == "AUTH_TOKEN_MISSING"
    r = client.get(FORM_CONFIG, headers={INIT_DATA_HEADER: valid_init_data()})
    assert r.status_code == 401
    assert r.json()["code"] == "AUTH_TOKEN_MISSING"
    pre = make_session_jwt(PRE_SUB, "pre_participant")
    assert client.get(FORM_CONFIG, headers=bearer(pre)).status_code == 200


# ---------------------------- T5: pre_participant на маршруте участника ----------------------------


def test_t5_pre_participant_on_me_card_403(client):
    pre = make_session_jwt(PRE_SUB, "pre_participant")
    r = client.get(ME_CARD, headers=bearer(pre))
    assert r.status_code == 403
    assert r.json()["code"] == "AUTH_PARTICIPANT_REQUIRED"


def test_t5_require_participant_unit():
    pre = AuthContext(kind="pre_participant", tg_user_id=1, pid=None, auth_time=NOW)
    with pytest.raises(HTTPException) as ei:
        require_participant(pre)
    assert ei.value.status_code == 403
    for kind, pid in (("participant", PID), ("init_data", None)):
        ctx = AuthContext(kind=kind, tg_user_id=1, pid=pid, auth_time=None)
        assert require_participant(ctx) is ctx


# ---------------------------- T6: ключи rate-limit ----------------------------


def test_t6_window_keys():
    minute = NOW // 60
    p = AuthContext(kind="participant", tg_user_id=7, pid=PID, auth_time=NOW)
    pre = AuthContext(kind="pre_participant", tg_user_id=7, pid=None, auth_time=NOW)
    ini = AuthContext(kind="init_data", tg_user_id=7, pid=None, auth_time=None)
    assert window_key(p, NOW) == f"rl:miniapp:p:{PID}:{minute}"
    assert window_key(pre, NOW) == f"rl:miniapp:t:7:{minute}"
    assert window_key(ini, NOW) == f"rl:miniapp:t:7:{minute}"
    assert auth_window_key(7, NOW) == f"rl:auth:7:{minute}"
    assert refresh_window_key(pid=PID, tg_user_id=7, now=NOW) == f"rl:refresh:p:{PID}:{minute}"
    assert refresh_window_key(pid=None, tg_user_id=7, now=NOW) == f"rl:refresh:t:7:{minute}"


def test_t6_http_keys_p_and_t(client, known_pid):
    clock, counter = client.state["clock"], client.state["counter"]
    clock.now = NOW + 5
    minute = int(clock.now) // 60
    assert client.get(FORM_CONFIG, headers=bearer(tok(iat=NOW))).status_code == 200
    pre = tok(sub=PRE_SUB, typ="pre_participant", iat=NOW)
    assert client.get(FORM_CONFIG, headers=bearer(pre)).status_code == 200
    assert client.get(FORM_CONFIG, headers={INIT_DATA_HEADER: valid_init_data()}).status_code == 200
    assert counter.calls == [
        f"rl:miniapp:p:{PID}:{minute}",
        f"rl:miniapp:t:{TEST_USER_ID}:{minute}",
        f"rl:miniapp:t:{TEST_USER_ID}:{minute}",
    ]


def test_t6_participant_limit_429(client, known_pid):
    client.set_settings(rate_limit_per_minute=2)
    h = bearer(make_session_jwt(str(PID)))
    assert [client.get(FORM_CONFIG, headers=h).status_code for _ in range(3)] == [200, 200, 429]


# ---------------------------- T7: RedisCounter ----------------------------


class _Pipe:
    def __init__(self, log: list, transaction: bool) -> None:
        self.log = log
        self.transaction = transaction
        self.ops: list = []

    def incr(self, key):
        self.ops.append(("incr", key))
        return self

    def expire(self, key, seconds, nx=False):
        self.ops.append(("expire", key, seconds, nx))
        return self

    def execute(self):
        self.log.append((self.transaction, list(self.ops)))
        return [1, True]


class _Redis:
    def __init__(self) -> None:
        self.executed: list = []

    def pipeline(self, transaction=True):
        return _Pipe(self.executed, transaction)

    def incr(self, *a, **kw):
        raise AssertionError("INCR вне pipeline")

    def expire(self, *a, **kw):
        raise AssertionError("EXPIRE вне pipeline")


def test_t7_redis_counter_single_pipeline_with_expire_nx():
    fake = _Redis()
    assert RedisCounter(fake).incr("rl:auth:1:1", 120) == 1
    assert fake.executed == [(True, [("incr", "rl:auth:1:1"), ("expire", "rl:auth:1:1", 120, True)])]


# ---------------------------- T8: токена нет в логах ----------------------------


def test_t8_token_and_authorization_not_logged(client, caplog, known_pid):
    caplog.set_level(logging.DEBUG)
    good = make_session_jwt(str(PID))
    expired = make_session_jwt(PRE_SUB, "pre_participant", iat=NOW)
    foreign = make_session_jwt(str(PID), secret=OTHER_SECRET)
    pre = make_session_jwt(PRE_SUB, "pre_participant")
    raw = valid_init_data()
    client.get(FORM_CONFIG, headers=bearer(good))
    client.get(FORM_CONFIG, headers=bearer(expired))
    client.get(FORM_CONFIG, headers=bearer(foreign))
    client.get(ME_CARD, headers=bearer(pre))
    client.post("/miniapp/v1/auth/refresh", headers=bearer(pre))
    client.post("/miniapp/v1/auth", headers={INIT_DATA_HEADER: raw})
    text = caplog.text
    for secret_value in (good, expired, foreign, pre, raw, TEST_JWT_SECRET, FAKE_BOT_TOKEN):
        assert secret_value not in text
    assert "Bearer" not in text
    assert "eyJ" not in text
    assert str(PID) not in text
    assert "reason=" in text


# ---------------------------- T9: таблица маршрутов ----------------------------


def test_t9_route_table(client):
    """Каждый /miniapp/v1 (кроме /auth*) — под require_auth; 17 маршрутов 6.4 — require_participant.

    Поведенчески: без заголовков → 401; токен pre_participant → 403 AUTH_PARTICIPANT_REQUIRED
    ровно на 17 маршрутах участника (зависимость срабатывает раньше разбора тела).
    """
    pre = make_session_jwt(PRE_SUB, "pre_participant")
    forbidden: set[tuple[str, str]] = set()
    checked = 0
    for path, methods in client.app.openapi()["paths"].items():
        if not path.startswith("/miniapp/v1/") or path.startswith("/miniapp/v1/auth"):
            continue
        url = path.replace("{", "").replace("}", "")
        for method in methods:
            m = method.upper()
            r = client.request(m, url)
            assert r.status_code == 401, (m, path)
            r = client.request(m, url, headers=bearer(pre))
            if r.status_code == 403 and r.json().get("code") == "AUTH_PARTICIPANT_REQUIRED":
                forbidden.add((m, path))
            checked += 1
    assert checked == 23  # 21 маршрут 6.4 + texts (2); pause-move-1a1
    assert forbidden == PARTICIPANT_ROUTES


def test_t9_require_participant_wraps_require_auth():
    import inspect

    dep = inspect.signature(require_participant).parameters["ctx"].default
    assert dep.dependency is require_auth


# ---------------------------- T10: секрет не годится ----------------------------


@pytest.mark.parametrize("secret", ["", "short-secret"])
def test_t10_bad_secret(client, caplog, secret):
    caplog.set_level(logging.ERROR)
    client.set_settings(session_jwt_secret=secret)
    r = client.get(FORM_CONFIG, headers=bearer(make_session_jwt(PRE_SUB, "pre_participant")))
    assert r.status_code == 503
    assert r.json()["code"] == "SERVICE_MISCONFIGURED"
    r = client.post("/miniapp/v1/auth", headers={INIT_DATA_HEADER: valid_init_data()})
    assert r.status_code == 503
    assert r.json()["code"] == "SERVICE_MISCONFIGURED"
    assert any(rec.levelno == logging.ERROR for rec in caplog.records)
    # путь initData работает
    assert client.get(FORM_CONFIG, headers={INIT_DATA_HEADER: valid_init_data()}).status_code == 200


def test_issue_session_jwt_shape():
    s = settings()
    token, exp = issue_session_jwt(s, typ="participant", sub=str(PID), auth_time=NOW - 86000, now=NOW)
    assert exp == NOW - 86000 + 86400  # Ш-16: потолок раньше iat + ttl
    header = jwt.get_unverified_header(token)
    assert header["alg"] == "HS256" and header["kid"] == TEST_JWT_KID
    claims = decode_session_jwt(token, s, NOW)
    assert (claims.typ, claims.auth_time, claims.iat, claims.exp) == ("participant", NOW - 86000, NOW, exp)
