"""panel-core-db: миграция 0025_panel_core — panel_whitelist, panel_audit, panel_dialogs, права.

Статические тесты (1) идут без БД. Тесты с БД — только в CI (соединение CI — суперпользователь,
оно делает SET LOCAL ROLE). Отказы по правам — SQLSTATE 42501. Изоляция — новый pid uuid4 и свой
operation_key в каждом тесте; строки panel_whitelist и panel_dialogs — только в транзакции
с rollback. ID в тестах вымышленные.
UPDATE и DELETE запрещены всем только на panel_whitelist и panel_audit; panel_dialogs — рабочая
таблица, app_bot её меняет и чистит.
Тест downgrade — последним в файле; в finally схема на head.
"""
import importlib.util
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from tests.conftest import _alembic_config

API_DIR = Path(__file__).resolve().parents[1]
MIGRATION_0025 = next((API_DIR / "migrations" / "versions").glob("*0025_panel_core*.py"))

WL = "panel_whitelist"
AU = "panel_audit"
DL = "panel_dialogs"
SEQ = "panel_audit_id_seq"
FAKE_OWNER_ID = 900000001
JSONB_COLUMNS = ("params", "expected_state")

EXPECTED_PRIVILEGES_0025: tuple[tuple[str, str, str], ...] = (
    ("SELECT", "TABLE panel_whitelist", "app_bot"),
    (
        "INSERT (actor_id, actor_role, cmd, pid, params, dialog_id, decision, reason, "
        "operation_key, schema_version, compensates)",
        "TABLE panel_audit",
        "app_bot",
    ),
    (
        "SELECT (id, operation_key, decision, params, created_at)",
        "TABLE panel_audit",
        "app_bot",
    ),
    ("USAGE", "SEQUENCE panel_audit_id_seq", "app_bot"),
    ("SELECT", "TABLE panel_audit", "audit_reader"),
    ("SELECT", "TABLE panel_dialogs", "app_bot"),
    ("INSERT", "TABLE panel_dialogs", "app_bot"),
    ("UPDATE", "TABLE panel_dialogs", "app_bot"),
    ("DELETE", "TABLE panel_dialogs", "app_bot"),
)

EXPECTED_DECISIONS = (
    "executed",
    "rejected",
    "ignored",
    "stale_state_reject",
    "dialog_timeout",
    "place_attempted",
    "role_denied",
    "auto_ban_blocked",
    "wizard_preempted_by_owner",
    "send_blocked_hard_ban",
    "send_blocked_erased",
    "dialog_expired",
    "stub_not_ready",
)

INSERT_ALLOWED = (
    "actor_id",
    "actor_role",
    "cmd",
    "pid",
    "params",
    "dialog_id",
    "decision",
    "reason",
    "operation_key",
    "schema_version",
    "compensates",
)
INSERT_DENIED = ("id", "created_at")
SELECT_ALLOWED = ("id", "operation_key", "decision", "params", "created_at")
SELECT_DENIED = (
    "actor_id",
    "actor_role",
    "cmd",
    "pid",
    "dialog_id",
    "reason",
    "schema_version",
    "compensates",
)


def _col(role: str, table: str, column: str, verb: str) -> str:
    return f"has_column_privilege('{role}', '{table}', '{column}', '{verb}')"


def _any(role: str, table: str, verb: str) -> str:
    return f"has_any_column_privilege('{role}', '{table}', '{verb}')"


def _table(role: str, table: str, verb: str) -> str:
    return f"has_table_privilege('{role}', '{table}', '{verb}')"


def _seq(role: str, verb: str) -> str:
    return f"has_sequence_privilege('{role}', '{SEQ}', '{verb}')"


# (имя, SQL-функция прав, ожидание).
PRIVILEGE_CHECKS_0025: tuple[tuple[str, str, bool], ...] = (
    ("bot-wl-select", _table("app_bot", WL, "SELECT"), True),
    *((f"bot-wl-{v.lower()}", _any("app_bot", WL, v), False) for v in ("INSERT", "UPDATE")),
    *((f"bot-wl-{v.lower()}", _table("app_bot", WL, v), False) for v in ("DELETE", "TRUNCATE")),
    *((f"bot-insert-{c}", _col("app_bot", AU, c, "INSERT"), True) for c in INSERT_ALLOWED),
    *((f"bot-insert-{c}", _col("app_bot", AU, c, "INSERT"), False) for c in INSERT_DENIED),
    *((f"bot-select-{c}", _col("app_bot", AU, c, "SELECT"), True) for c in SELECT_ALLOWED),
    *((f"bot-select-{c}", _col("app_bot", AU, c, "SELECT"), False) for c in SELECT_DENIED),
    ("bot-au-update", _any("app_bot", AU, "UPDATE"), False),
    ("bot-au-delete", _table("app_bot", AU, "DELETE"), False),
    ("bot-au-truncate", _table("app_bot", AU, "TRUNCATE"), False),
    ("bot-seq-usage", _seq("app_bot", "USAGE"), True),
    ("bot-seq-select", _seq("app_bot", "SELECT"), False),
    ("bot-seq-update", _seq("app_bot", "UPDATE"), False),
    *(
        (f"bot-dl-{v.lower()}", _table("app_bot", DL, v), True)
        for v in ("SELECT", "INSERT", "UPDATE", "DELETE")
    ),
    ("bot-dl-truncate", _table("app_bot", DL, "TRUNCATE"), False),
    ("audit-au-select", _table("audit_reader", AU, "SELECT"), True),
    *((f"audit-au-{v.lower()}", _any("audit_reader", AU, v), False) for v in ("INSERT", "UPDATE")),
    *(
        (f"audit-au-{v.lower()}", _table("audit_reader", AU, v), False)
        for v in ("DELETE", "TRUNCATE")
    ),
    *(
        (f"audit-seq-{v.lower()}", _seq("audit_reader", v), False)
        for v in ("USAGE", "SELECT")
    ),
    *(
        (f"audit-{t}-{v.lower()}", _any("audit_reader", t, v), False)
        for t in (WL, DL)
        for v in ("SELECT", "INSERT", "UPDATE")
    ),
    *(
        (f"audit-{t}-{v.lower()}", _table("audit_reader", t, v), False)
        for t in (WL, DL)
        for v in ("DELETE", "TRUNCATE")
    ),
    *(
        (f"{r}-{t}-{v.lower()}", _any(r, t, v), False)
        for r in ("app_api", "app_projector", "public")
        for t in (WL, AU, DL)
        for v in ("SELECT", "INSERT", "UPDATE")
    ),
    *(
        (f"{r}-{t}-{v.lower()}", _table(r, t, v), False)
        for r in ("app_api", "app_projector", "public")
        for t in (WL, AU, DL)
        for v in ("DELETE", "TRUNCATE")
    ),
    *((f"{r}-seq", _seq(r, "USAGE"), False) for r in ("app_api", "app_projector", "public")),
)

# Контракт panel-core-bot (раздел 7 карточки), шаг 4.
EXECUTED_SQL = text(
    "INSERT INTO panel_audit (actor_id, actor_role, cmd, pid, params, dialog_id, decision, "
    "reason, operation_key, schema_version, compensates) "
    "VALUES (:actor_id, :actor_role, :cmd, :pid, CAST(:params AS jsonb), :dialog_id, 'executed', "
    ":reason, :operation_key, :schema_version, :compensates) "
    "ON CONFLICT (operation_key) WHERE decision = 'executed' DO NOTHING "
    "RETURNING id"
)

# (имя, поле, плохое значение, имя CHECK; None — отклоняет NOT NULL).
BAD_WHITELIST: tuple[tuple[str, str, object, str | None], ...] = (
    ("user-null", "tg_user_id", None, None),
    ("user-0", "tg_user_id", 0, "ck_panel_whitelist_tg_user_id"),
    ("user-neg", "tg_user_id", -1, "ck_panel_whitelist_tg_user_id"),
    ("role-null", "role", None, None),
    ("role-moderator", "role", "moderator", "ck_panel_whitelist_role"),
    ("added-by-null", "added_by", None, None),
    ("added-by-0", "added_by", 0, "ck_panel_whitelist_added_by"),
    ("added-by-neg", "added_by", -1, "ck_panel_whitelist_added_by"),
    ("added-at-null", "added_at", None, None),
)

BAD_AUDIT: tuple[tuple[str, str, object, str | None], ...] = (
    ("id-null", "id", None, None),
    ("created-at-null", "created_at", None, None),
    ("actor-null", "actor_id", None, None),
    ("actor-0", "actor_id", 0, "ck_panel_audit_actor_id"),
    ("actor-neg", "actor_id", -1, "ck_panel_audit_actor_id"),
    ("role-moderator", "actor_role", "moderator", "ck_panel_audit_actor_role"),
    ("cmd-null", "cmd", None, None),
    ("cmd-empty", "cmd", "", "ck_panel_audit_cmd"),
    ("cmd-65", "cmd", "x" * 65, "ck_panel_audit_cmd"),
    ("params-null", "params", None, None),
    ("params-array", "params", "[]", "ck_panel_audit_params"),
    ("dialog-empty", "dialog_id", "", "ck_panel_audit_dialog_id"),
    ("dialog-65", "dialog_id", "x" * 65, "ck_panel_audit_dialog_id"),
    ("decision-null", "decision", None, None),
    ("decision-other", "decision", "other", "ck_panel_audit_decision"),
    ("reason-empty", "reason", "", "ck_panel_audit_reason"),
    ("reason-501", "reason", "x" * 501, "ck_panel_audit_reason"),
    ("key-empty", "operation_key", "", "ck_panel_audit_operation_key"),
    ("key-129", "operation_key", "x" * 129, "ck_panel_audit_operation_key"),
    ("schema-null", "schema_version", None, None),
    ("schema-0", "schema_version", 0, "ck_panel_audit_schema_version"),
    ("compensates-empty", "compensates", "", "ck_panel_audit_compensates"),
    ("compensates-129", "compensates", "x" * 129, "ck_panel_audit_compensates"),
    ("executed-no-role", "actor_role", None, "ck_panel_audit_executed"),
    ("executed-no-key", "operation_key", None, "ck_panel_audit_executed"),
)

LONG_AGO = datetime(2020, 1, 1, tzinfo=timezone.utc)

# (имя, изменения правильной строки, имя CHECK; None — отклоняет NOT NULL).
BAD_DIALOGS: tuple[tuple[str, dict, str | None], ...] = (
    ("dialog-null", {"dialog_id": None}, None),
    ("dialog-11", {"dialog_id": "a" * 11}, "ck_panel_dialogs_dialog_id"),
    ("dialog-17", {"dialog_id": "a" * 17}, "ck_panel_dialogs_dialog_id"),
    ("dialog-dash", {"dialog_id": "abcdef-123456"}, "ck_panel_dialogs_dialog_id"),
    ("actor-null", {"actor_id": None}, None),
    ("actor-0", {"actor_id": 0}, "ck_panel_dialogs_actor_id"),
    ("actor-neg", {"actor_id": -1}, "ck_panel_dialogs_actor_id"),
    ("cmd-null", {"cmd": None}, None),
    ("cmd-empty", {"cmd": ""}, "ck_panel_dialogs_cmd"),
    ("cmd-65", {"cmd": "x" * 65}, "ck_panel_dialogs_cmd"),
    ("step-null", {"step": None}, None),
    ("step-neg", {"step": -1}, "ck_panel_dialogs_step"),
    ("params-null", {"params": None}, None),
    ("params-array", {"params": "[]"}, "ck_panel_dialogs_params"),
    ("schema-null", {"schema_version": None}, None),
    ("schema-0", {"schema_version": 0}, "ck_panel_dialogs_schema_version"),
    ("state-null", {"expected_state": None}, None),
    ("state-array", {"expected_state": "[]"}, "ck_panel_dialogs_expected_state"),
    ("nonce-null", {"nonce": None}, None),
    ("nonce-empty", {"nonce": ""}, "ck_panel_dialogs_nonce"),
    ("nonce-dash", {"nonce": "ab-c"}, "ck_panel_dialogs_nonce"),
    ("nonce-9", {"nonce": "a" * 9}, "ck_panel_dialogs_nonce"),
    ("expires-null", {"expires_at": None}, None),
    ("expires-past", {"expires_at": LONG_AGO}, "ck_panel_dialogs_expires_at"),
    (
        "expires-equal",
        {"created_at": LONG_AGO, "expires_at": LONG_AGO},
        "ck_panel_dialogs_expires_at",
    ),
    ("created-null", {"created_at": None}, None),
)


def _load_migration():
    spec = importlib.util.spec_from_file_location("mig_0025_panel_core", MIGRATION_0025)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _migration_code(module) -> str:
    """Текст миграции без docstring модуля (в нём запреты названы словами)."""
    source = MIGRATION_0025.read_text(encoding="utf-8")
    assert module.__doc__ and module.__doc__ in source
    return source.replace(module.__doc__, "", 1)


def _key() -> str:
    return f"test-{uuid.uuid4().hex}"


def _audit_row(**changes) -> dict:
    """Правильная строка аудита (decision 'executed') со своими pid и ключом."""
    row = {
        "actor_id": FAKE_OWNER_ID,
        "actor_role": "owner",
        "cmd": "test_cmd",
        "pid": uuid.uuid4(),
        "params": '{"n": 1}',
        "dialog_id": "dialog-1",
        "decision": "executed",
        "reason": "test",
        "operation_key": _key(),
        "schema_version": 1,
        "compensates": None,
    }
    row.update(changes)
    return row


def _dialog_row(**changes) -> dict:
    """Правильная строка мастера; step, params, expected_state и created_at — из DEFAULT."""
    row = {
        "dialog_id": uuid.uuid4().hex[:16],
        "actor_id": FAKE_OWNER_ID,
        "cmd": "test_cmd",
        "pid": uuid.uuid4(),
        "schema_version": 1,
        "nonce": "abcd",
        "expires_at": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    row.update(changes)
    return row


def _insert(conn, table: str, row: dict) -> None:
    """INSERT ровно тех колонок, что есть в row."""
    columns = ", ".join(row)
    values = ", ".join(f"CAST(:{c} AS jsonb)" if c in JSONB_COLUMNS else f":{c}" for c in row)
    conn.execute(text(f"INSERT INTO {table} ({columns}) VALUES ({values})"), row)


def _insert_executed(conn, row: dict):
    """INSERT из раздела 7; id или None, если ключ уже выполнен."""
    params = {k: v for k, v in row.items() if k != "decision"}
    return conn.execute(EXECUTED_SQL, params).scalar_one_or_none()


def _count(db_engine, key: str, decision: str) -> int:
    with db_engine.connect() as conn:
        return conn.execute(
            text("SELECT count(*) FROM panel_audit WHERE operation_key = :k AND decision = :d"),
            {"k": key, "d": decision},
        ).scalar_one()


def _assert_rejected(error: IntegrityError, constraint: str | None) -> None:
    if constraint is None:
        assert error.orig.sqlstate == "23502"
    else:
        assert error.orig.sqlstate == "23514"
        assert error.orig.diag.constraint_name == constraint


# 1. Статика.
def test_revision_0025():
    module = _load_migration()
    assert module.revision == "0025_panel_core"
    assert module.down_revision == "0024_tone_dry"


def test_privileges_static_0025():
    module = _load_migration()
    assert module.ROLES == ("app_bot", "audit_reader")
    assert module.PRIVILEGES == EXPECTED_PRIVILEGES_0025
    assert module.DECISIONS == EXPECTED_DECISIONS
    code = _migration_code(module)
    assert "ALTER DEFAULT PRIVILEGES" not in code.upper()
    assert "PUBLIC" not in code
    assert code.count("GRANT ") == 1


# 2. Права: выданное True, лишнее False.
@pytest.mark.parametrize(
    ("name", "sql", "allowed"),
    PRIVILEGE_CHECKS_0025,
    ids=[c[0] for c in PRIVILEGE_CHECKS_0025],
)
def test_privileges_0025(db_engine, name, sql, allowed):
    with db_engine.connect() as conn:
        granted = conn.execute(text(f"SELECT {sql}")).scalar_one()
    assert granted is allowed, name


# 3. Контракт app_bot: первый INSERT возвращает id, повтор — нет; журнал не меняется.
def test_bot_executed_once_0025(db_engine):
    row = _audit_row()
    key = row["operation_key"]
    with db_engine.begin() as conn:
        conn.execute(text("SET LOCAL ROLE app_bot"))
        first_id = _insert_executed(conn, row)
    assert first_id is not None
    with db_engine.begin() as conn:
        conn.execute(text("SET LOCAL ROLE app_bot"))
        assert _insert_executed(conn, row) is None
        previous = conn.execute(
            text(
                "SELECT id, params, created_at FROM panel_audit "
                "WHERE operation_key = :k AND decision = 'executed'"
            ),
            {"k": key},
        ).one()
    assert previous.id == first_id
    assert previous.params == {"n": 1}
    assert previous.created_at is not None
    assert _count(db_engine, key, "executed") == 1


@pytest.mark.parametrize(
    "sql",
    (
        "UPDATE panel_audit SET reason = 'changed' WHERE operation_key = :k",
        "DELETE FROM panel_audit WHERE operation_key = :k",
    ),
    ids=("update", "delete"),
)
def test_bot_cannot_change_audit_0025(db_engine, sql):
    row = _audit_row()
    with db_engine.begin() as conn:
        _insert(conn, AU, row)
    with db_engine.connect() as conn:
        conn.execute(text("SET LOCAL ROLE app_bot"))
        with pytest.raises(DBAPIError) as info:
            conn.execute(text(sql), {"k": row["operation_key"]})
        conn.rollback()
    assert info.value.orig.sqlstate == "42501"
    assert _count(db_engine, row["operation_key"], "executed") == 1


# 4. Частичный UNIQUE: stale_state_reject ключ не занимает, вторая executed — отказ.
def test_stale_does_not_take_key_0025(db_engine):
    row = _audit_row()
    key = row["operation_key"]
    stale = {**row, "decision": "stale_state_reject"}
    for _ in range(2):
        with db_engine.begin() as conn:
            conn.execute(text("SET LOCAL ROLE app_bot"))
            _insert(conn, AU, stale)
    with db_engine.begin() as conn:
        conn.execute(text("SET LOCAL ROLE app_bot"))
        assert _insert_executed(conn, row) is not None
    with pytest.raises(IntegrityError) as info:
        with db_engine.begin() as conn:
            _insert(conn, AU, row)
    assert info.value.orig.sqlstate == "23505"
    assert info.value.orig.diag.constraint_name == "panel_audit_executed_key_uq"
    assert _count(db_engine, key, "stale_state_reject") == 2
    assert _count(db_engine, key, "executed") == 1


# 5. CHECK и NOT NULL (владелец).
@pytest.mark.parametrize(
    ("name", "field", "value", "constraint"), BAD_WHITELIST, ids=[b[0] for b in BAD_WHITELIST]
)
def test_whitelist_checks_0025(db_engine, name, field, value, constraint):
    row = {"tg_user_id": FAKE_OWNER_ID, "role": "owner", "added_by": FAKE_OWNER_ID, field: value}
    with db_engine.connect() as conn:
        with pytest.raises(IntegrityError) as info:
            _insert(conn, WL, row)
        conn.rollback()
    _assert_rejected(info.value, constraint)


@pytest.mark.parametrize(
    ("name", "field", "value", "constraint"), BAD_AUDIT, ids=[b[0] for b in BAD_AUDIT]
)
def test_audit_checks_0025(db_engine, name, field, value, constraint):
    with db_engine.connect() as conn:
        with pytest.raises(IntegrityError) as info:
            _insert(conn, AU, _audit_row(**{field: value}))
        conn.rollback()
    _assert_rejected(info.value, constraint)


@pytest.mark.parametrize(
    ("name", "changes", "constraint"), BAD_DIALOGS, ids=[b[0] for b in BAD_DIALOGS]
)
def test_dialogs_checks_0025(db_engine, name, changes, constraint):
    with db_engine.connect() as conn:
        with pytest.raises(IntegrityError) as info:
            _insert(conn, DL, _dialog_row(**changes))
        conn.rollback()
    _assert_rejected(info.value, constraint)


# 6. Допустимые значения и границы.
def test_whitelist_owner_visible_to_bot_0025(db_engine):
    row = {"tg_user_id": FAKE_OWNER_ID, "role": "owner", "added_by": FAKE_OWNER_ID}
    with db_engine.connect() as conn:
        _insert(conn, WL, row)
        conn.execute(text("SET LOCAL ROLE app_bot"))
        found = conn.execute(
            text("SELECT role, added_at FROM panel_whitelist WHERE tg_user_id = :u"),
            {"u": FAKE_OWNER_ID},
        ).one()
        conn.rollback()
    assert found.role == "owner"
    assert found.added_at is not None


def test_bounds_accepted_0025(db_engine):
    key = uuid.uuid4().hex.ljust(128, "k")
    row = _audit_row(
        operation_key=key,
        reason="r" * 500,
        cmd="c" * 64,
        dialog_id="d" * 64,
        compensates="p" * 128,
    )
    with db_engine.begin() as conn:
        _insert(conn, AU, row)
    assert _count(db_engine, key, "executed") == 1


def test_ignored_without_role_pid_key_0025(db_engine):
    """Человек не из whitelist; params не передан — берётся DEFAULT."""
    cmd = f"t-{uuid.uuid4().hex}"
    row = _audit_row(cmd=cmd, decision="ignored", actor_role=None, pid=None, operation_key=None)
    del row["params"]
    with db_engine.begin() as conn:
        conn.execute(text("SET LOCAL ROLE app_bot"))
        _insert(conn, AU, row)
    with db_engine.connect() as conn:
        saved = conn.execute(
            text(
                "SELECT actor_role, pid, operation_key, params FROM panel_audit WHERE cmd = :c"
            ),
            {"c": cmd},
        ).one()
    assert tuple(saved) == (None, None, None, {})


@pytest.mark.parametrize("decision", EXPECTED_DECISIONS)
def test_each_decision_accepted_0025(db_engine, decision):
    row = _audit_row(decision=decision)
    with db_engine.begin() as conn:
        _insert(conn, AU, row)
    assert _count(db_engine, row["operation_key"], decision) == 1


# 7. panel_dialogs: работа app_bot и один активный мастер.
def test_bot_dialog_lifecycle_0025(db_engine):
    """INSERT → SELECT (DEFAULT) → UPDATE → DELETE под app_bot."""
    row = _dialog_row()
    key = {"d": row["dialog_id"]}
    with db_engine.connect() as conn:
        conn.execute(text("SET LOCAL ROLE app_bot"))
        _insert(conn, DL, row)
        saved = conn.execute(
            text(
                "SELECT pid, step, params, expected_state, created_at "
                "FROM panel_dialogs WHERE dialog_id = :d"
            ),
            key,
        ).one()
        updated = conn.execute(
            text(
                "UPDATE panel_dialogs SET step = 1, params = CAST('{\"n\": 1}' AS jsonb) "
                "WHERE dialog_id = :d"
            ),
            key,
        ).rowcount
        deleted = conn.execute(
            text("DELETE FROM panel_dialogs WHERE dialog_id = :d AND step = 1"), key
        ).rowcount
        conn.rollback()
    assert (saved.pid, saved.step, saved.params) == (row["pid"], 0, {})
    assert saved.expected_state == {}
    assert saved.created_at is not None
    assert (updated, deleted) == (1, 1)


def test_api_cannot_read_dialogs_0025(db_engine):
    with db_engine.connect() as conn:
        conn.execute(text("SET LOCAL ROLE app_api"))
        with pytest.raises(DBAPIError) as info:
            conn.execute(text("SELECT dialog_id FROM panel_dialogs"))
        conn.rollback()
    assert info.value.orig.sqlstate == "42501"


@pytest.mark.parametrize("pid", (uuid.uuid4(), None), ids=("pid", "pid-null"))
def test_second_active_dialog_rejected_0025(db_engine, pid):
    with db_engine.connect() as conn:
        _insert(conn, DL, _dialog_row(pid=pid))
        with pytest.raises(IntegrityError) as info:
            _insert(conn, DL, _dialog_row(pid=pid))
        conn.rollback()
    assert info.value.orig.sqlstate == "23505"
    assert info.value.orig.diag.constraint_name == "panel_dialogs_active_uq"


@pytest.mark.parametrize("pid", (uuid.uuid4(), None), ids=("pid", "pid-null"))
def test_bot_replaces_expired_dialog_0025(db_engine, pid):
    """Просроченный мастер: DELETE и INSERT в одной транзакции под app_bot.

    pid сравнивается через IS NOT DISTINCT FROM: «pid = NULL» строку без участника не найдёт.
    """
    old = _dialog_row(pid=pid, created_at=LONG_AGO, expires_at=LONG_AGO + timedelta(hours=1))
    new = _dialog_row(pid=pid)
    where = "WHERE actor_id = :a AND cmd = :c AND pid IS NOT DISTINCT FROM :p"
    place = {"a": old["actor_id"], "c": old["cmd"], "p": pid}
    with db_engine.connect() as conn:
        conn.execute(text("SET LOCAL ROLE app_bot"))
        _insert(conn, DL, old)
        deleted = conn.execute(text(f"DELETE FROM panel_dialogs {where}"), place).rowcount
        _insert(conn, DL, new)
        left = conn.execute(
            text(f"SELECT dialog_id FROM panel_dialogs {where}"), place
        ).scalars().all()
        conn.rollback()
    assert deleted == 1
    assert left == [new["dialog_id"]]


def test_other_dialogs_accepted_0025(db_engine):
    """Другой участник, команда или actor — отдельный мастер; границы dialog_id и nonce годятся."""
    pid = uuid.uuid4()
    rows = (
        _dialog_row(pid=pid, nonce="a"),
        _dialog_row(pid=None, nonce="aB3dE6g8"),
        _dialog_row(pid=uuid.uuid4(), dialog_id=uuid.uuid4().hex[:12]),
        _dialog_row(pid=pid, cmd="c" * 64),
        _dialog_row(pid=pid, actor_id=FAKE_OWNER_ID + 1),
    )
    with db_engine.connect() as conn:
        for row in rows:
            _insert(conn, DL, row)
        found = conn.execute(
            text("SELECT count(*) FROM panel_dialogs WHERE dialog_id = ANY(:ids)"),
            {"ids": [row["dialog_id"] for row in rows]},
        ).scalar_one()
        conn.rollback()
    assert found == len(rows)


# 8. ПОСЛЕДНИМ: downgrade до 0024 — трёх таблиц нет; в finally head.
def test_downgrade_0025(migrated_db):
    from alembic import command

    cfg = _alembic_config()
    tables = text(
        "SELECT to_regclass('panel_whitelist') IS NOT NULL, "
        "to_regclass('panel_audit') IS NOT NULL, "
        "to_regclass('panel_dialogs') IS NOT NULL"
    )
    engine = create_engine(migrated_db)
    try:
        with engine.connect() as conn:
            assert tuple(conn.execute(tables).one()) == (True, True, True)
        command.downgrade(cfg, "0024_tone_dry")
        with engine.connect() as conn:
            assert tuple(conn.execute(tables).one()) == (False, False, False)
        command.upgrade(cfg, "head")
        with engine.connect() as conn:
            assert tuple(conn.execute(tables).one()) == (True, True, True)
    finally:
        command.upgrade(cfg, "head")
        engine.dispose()
