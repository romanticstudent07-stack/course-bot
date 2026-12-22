"""pause-move-1a2: миграция 0023_pause_reschedule_grant — UPDATE дат паузы для app_projector.

S1 идёт без БД. R1–R4 — только в CI (соединение CI — суперпользователь,
оно делает SET LOCAL ROLE). Отказ — SQLSTATE 42501. UPDATE идёт по id = -1,
строки не меняются. R4 (downgrade) — последним в файле; в finally схема возвращается на head.
tests-0023-1: R1 — все колонки, R4 — права 0018 после downgrade, S1 — ROLES.
"""
import importlib.util
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

from tests.conftest import _alembic_config

API_DIR = Path(__file__).resolve().parents[1]
MIGRATION_0023 = next(
    (API_DIR / "migrations" / "versions").glob("*0023_pause_reschedule_grant*.py")
)

EXPECTED_PRIVILEGES_0023: tuple[tuple[str, str, str], ...] = (
    ("UPDATE (start_at, planned_end_at)", "TABLE participant_pauses", "app_projector"),
)

T = "participant_pauses"
NEW_COLUMNS = ("start_at", "planned_end_at")
OLD_COLUMNS = ("status", "stage_no", "restart_no", "ended_at")
DENIED_COLUMNS = ("id", "pid", "kind", "client_op_id", "created_at")


def _col(role: str, column: str, verb: str = "UPDATE") -> str:
    return f"has_column_privilege('{role}', '{T}', '{column}', '{verb}')"


# R1: (имя, SQL-функция прав, ожидание) для app_projector; все 11 колонок participant_pauses.
PROJECTOR_CHECKS_0023: tuple[tuple[str, str, bool], ...] = (
    *(
        (f"projector-update-{c}", _col("app_projector", c), True)
        for c in NEW_COLUMNS + OLD_COLUMNS
    ),
    *(
        (f"projector-update-{c}", _col("app_projector", c), False)
        for c in DENIED_COLUMNS
    ),
)

# R2: новые колонки не выданы app_api и app_bot.
OTHER_ROLES_CHECKS_0023: tuple[tuple[str, str, bool], ...] = tuple(
    (f"{r}-update-{c}", _col(r, c), False)
    for r in ("app_api", "app_bot")
    for c in NEW_COLUMNS
)

ALLOWED_UPDATE = text(
    "UPDATE participant_pauses SET start_at = start_at, "
    "planned_end_at = planned_end_at WHERE id = -1"
)
DENIED_UPDATE = text("UPDATE participant_pauses SET kind = kind WHERE id = -1")


def _load_migration():
    spec = importlib.util.spec_from_file_location(
        "mig_0023_pause_reschedule_grant", MIGRATION_0023
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _migration_code(module) -> str:
    """Текст миграции без docstring модуля."""
    source = MIGRATION_0023.read_text(encoding="utf-8")
    assert module.__doc__ and module.__doc__ in source
    return source.replace(module.__doc__, "", 1)


def _scalar(engine, sql: str) -> bool:
    with engine.connect() as conn:
        return conn.execute(text(f"SELECT {sql}")).scalar_one()


# S1. Статика, без БД.
def test_static_0023():
    module = _load_migration()
    assert module.revision == "0023_pause_reschedule_grant"
    assert module.down_revision == "0022_security_events"
    assert module.ROLES == ("app_projector",)
    assert module.PRIVILEGES == EXPECTED_PRIVILEGES_0023
    source = MIGRATION_0023.read_text(encoding="utf-8")
    assert "DEFAULT PRIVILEGES" not in source.upper()
    assert "PUBLIC" not in source
    code = _migration_code(module)
    assert code.count("GRANT ") == 1
    assert code.count("REVOKE ") == 1


# R1. app_projector: новые и прежние колонки True; id, pid, kind, client_op_id, created_at False.
@pytest.mark.parametrize(
    ("name", "sql", "allowed"),
    PROJECTOR_CHECKS_0023,
    ids=[c[0] for c in PROJECTOR_CHECKS_0023],
)
def test_projector_privileges_0023(db_engine, name, sql, allowed):
    with db_engine.connect() as conn:
        granted = conn.execute(text(f"SELECT {sql}")).scalar_one()
    assert granted is allowed, name


# R2. app_api и app_bot: UPDATE start_at и planned_end_at не выдан.
@pytest.mark.parametrize(
    ("name", "sql", "allowed"),
    OTHER_ROLES_CHECKS_0023,
    ids=[c[0] for c in OTHER_ROLES_CHECKS_0023],
)
def test_other_roles_privileges_0023(db_engine, name, sql, allowed):
    with db_engine.connect() as conn:
        granted = conn.execute(text(f"SELECT {sql}")).scalar_one()
    assert granted is allowed, name


# R3. Контракт app_projector: даты обновляются, kind — 42501.
def test_projector_update_contract_0023(db_engine):
    with db_engine.connect() as conn:
        conn.execute(text("SET LOCAL ROLE app_projector"))
        conn.execute(ALLOWED_UPDATE)
        conn.rollback()
    with db_engine.connect() as conn:
        conn.execute(text("SET LOCAL ROLE app_projector"))
        with pytest.raises(DBAPIError) as info:
            conn.execute(DENIED_UPDATE)
        conn.rollback()
    assert info.value.orig.sqlstate == "42501"


# R4. ПОСЛЕДНИМ: downgrade до 0022 — UPDATE start_at и planned_end_at сняты;
# права 0018 (UPDATE status, stage_no, restart_no, ended_at; SELECT start_at) остались; в finally head.
def test_downgrade_0023(migrated_db):
    from alembic import command

    cfg = _alembic_config()
    start_sql = _col("app_projector", "start_at")
    planned_sql = _col("app_projector", "planned_end_at")
    kept_update_sqls = tuple(_col("app_projector", c) for c in OLD_COLUMNS)
    select_start_sql = _col("app_projector", "start_at", "SELECT")
    engine = create_engine(migrated_db)
    try:
        assert _scalar(engine, start_sql) is True
        command.downgrade(cfg, "0022_security_events")
        assert _scalar(engine, start_sql) is False
        assert _scalar(engine, planned_sql) is False
        for sql in kept_update_sqls:
            assert _scalar(engine, sql) is True, sql
        assert _scalar(engine, select_start_sql) is True
        command.upgrade(cfg, "head")
        assert _scalar(engine, start_sql) is True
        assert _scalar(engine, planned_sql) is True
    finally:
        command.upgrade(cfg, "head")
        engine.dispose()
