"""Замок participant:pid — бот и api исключают друг друга (lock-1a). С БД — только CI.

Бот не импортируется и его файлы не читаются: BOT_LOCK_SQL — литерал, равный apps/bot/bot/life.py:LOCK
(равенство сторожит apps/bot/tests/test_lock_key.py — менять вместе).
"""
import threading
import uuid

import pytest
from sqlalchemy import exc, text

from app.participant_lock import lock_participant
from tests.conftest import wait_for_lock_waiter

BOT_LOCK_SQL = "SELECT pg_advisory_xact_lock(hashtext('participant:' || %s))"
OLD_BOT_LOCK_SQL = "SELECT pg_advisory_xact_lock(hashtextextended('participant:' || %s, 0))"

# Копия литерала из test_participant_lock.py:10 (ключ api).
TRY_SQL = text("SELECT pg_try_advisory_xact_lock(hashtext('participant:' || CAST(:pid AS text)))")


def _bot_sql(sql: str, try_lock: bool = False):
    """SQL бота (psycopg, %s) → text() с :pid; try_lock — pg_try_advisory_xact_lock."""
    assert sql.count("%s") == 1
    sql = sql.replace("%s", ":pid")
    if try_lock:
        sql = sql.replace("pg_advisory_xact_lock", "pg_try_advisory_xact_lock")
    return text(sql)


def _participant(engine, tg_user_id: int) -> uuid.UUID:
    with engine.begin() as conn:
        return conn.execute(
            text(
                "INSERT INTO tg_user_registry (pid, tg_user_id, created_via, created_at) "
                "VALUES (gen_random_uuid(), :u, 'mini_app_first_launch', now()) RETURNING pid"
            ),
            {"u": tg_user_id},
        ).scalar_one()


def test_key_bits(db_engine):
    pid = _participant(db_engine, 7101)
    with db_engine.connect() as conn:
        row = conn.execute(
            text(
                "SELECT hashtext(k)::int8 = hashtextextended(k, 0), "
                "(hashtext(k)::int8 & 4294967295) = (hashtextextended(k, 0) & 4294967295) "
                "FROM (SELECT 'participant:' || CAST(:pid AS text) AS k) AS t"
            ),
            {"pid": str(pid)},
        ).one()
    assert row[0] is False
    assert row[1] is True


def test_old_bot_key_not_exclusive(db_engine):
    pid = _participant(db_engine, 7102)
    holder = db_engine.connect()
    other = db_engine.connect()
    try:
        holder.execute(_bot_sql(OLD_BOT_LOCK_SQL), {"pid": str(pid)})
        assert other.execute(TRY_SQL, {"pid": str(pid)}).scalar_one() is True
        other.rollback()
        holder.rollback()
    finally:
        holder.close()
        other.close()


def test_bot_lock_blocks_api(db_engine):
    pid = _participant(db_engine, 7103)
    holder = db_engine.connect()
    other = db_engine.connect()
    try:
        holder.execute(_bot_sql(BOT_LOCK_SQL), {"pid": str(pid)})
        assert other.execute(TRY_SQL, {"pid": str(pid)}).scalar_one() is False
        other.rollback()
        holder.rollback()  # конец транзакции — замок снят
        assert other.execute(TRY_SQL, {"pid": str(pid)}).scalar_one() is True
        other.rollback()
    finally:
        holder.close()
        other.close()


def test_api_lock_blocks_bot(db_engine):
    pid = _participant(db_engine, 7104)
    holder = db_engine.connect()
    other = db_engine.connect()
    try:
        lock_participant(holder, pid)
        assert other.execute(_bot_sql(BOT_LOCK_SQL, try_lock=True), {"pid": str(pid)}).scalar_one() is False
        other.rollback()
        holder.rollback()
    finally:
        holder.close()
        other.close()


def test_api_waits_then_fails(db_engine):
    pid = _participant(db_engine, 7105)
    holder = db_engine.connect()
    other = db_engine.connect()
    try:
        holder.execute(_bot_sql(BOT_LOCK_SQL), {"pid": str(pid)})
        other.execute(text("SET LOCAL lock_timeout = '200ms'"))
        with pytest.raises(exc.OperationalError) as caught:
            lock_participant(other, pid)
        orig = caught.value.orig
        assert (getattr(orig, "sqlstate", None) or getattr(orig, "pgcode", None)) == "55P03"
        other.rollback()
        holder.rollback()
    finally:
        holder.close()
        other.close()


def test_bot_waits_for_api(db_engine):
    pid = _participant(db_engine, 7106)
    holder = db_engine.connect()
    other = db_engine.connect()
    errors: list[BaseException] = []

    def bot_side():
        try:
            other.execute(_bot_sql(BOT_LOCK_SQL), {"pid": str(pid)})
            other.rollback()
        except BaseException as e:  # noqa: BLE001 — передать в основной поток
            errors.append(e)

    worker = threading.Thread(target=bot_side, daemon=True)
    try:
        lock_participant(holder, pid)
        backend_pid = holder.execute(text("SELECT pg_backend_pid()")).scalar_one()
        worker.start()
        assert wait_for_lock_waiter(db_engine, backend_pid) is True
        holder.rollback()
        worker.join(timeout=5)
        assert not worker.is_alive()
        assert errors == []
    finally:
        if worker.is_alive():
            holder.rollback()
            worker.join(timeout=5)
        holder.close()
        other.close()
