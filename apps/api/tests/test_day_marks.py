"""PUT /day/marks (iter2-api-2a): отметки блоков в day_marks. С БД — только CI."""
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import day_clock
from app.day_content import get_day_content
from app.day_keys import KIND_DAY_DONE, dsa, key_day_done
from app.projector import run_once
from app.routers.day import (
    CODE_DAY_BLOCKED_NO_LIVES,
    MSG_DAY_BLOCKED_NO_LIVES,
    DayMarkIn,
    enter_day_by_test_flag,
    insert_idempotency_key,
    put_day_mark,
)
from app.routers.onboarding import register_with_consents


# life-ops-b: «сейчас» — от фактического day_started_at после открытия дня (ревью #112, Н1):
# active_from(started, tz) + 1 ч. До открытия дня — фиксированный момент (результат проверок
# до окна от него не зависит). Реальное время запуска на тесты не влияет.
_FIXED_NOW = datetime(2026, 10, 20, 9, 0, tzinfo=timezone.utc)
_CLOCK: dict[str, datetime] = {}


@pytest.fixture(autouse=True)
def _inside_day_window(monkeypatch):
    _CLOCK["now"] = _FIXED_NOW
    monkeypatch.setattr(day_clock, "utcnow", lambda: _CLOCK["now"])
    return _CLOCK


def _u(ts: datetime) -> datetime:
    return ts.astimezone(timezone.utc)


def _block_ids() -> list[str]:
    return [block.block_id for block in get_day_content().get(1, 1, 1).blocks]


def _registered(engine, tg_user_id: int):
    with Session(engine) as session:
        pid = register_with_consents(session, tg_user_id, ["C0", "C1"]).participant.pid
    run_once(engine)
    return pid


def _open_day(engine, tg_user_id: int):
    pid = _registered(engine, tg_user_id)
    with Session(engine) as session:
        enter_day_by_test_flag(session, tg_user_id, True)
    run_once(engine)
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT day_started_at, tz FROM participant_state WHERE pid = :p"), {"p": pid}
        ).one()
    _CLOCK["now"] = _u(day_clock.active_from(row.day_started_at, row.tz)) + timedelta(hours=1)
    return pid, row.day_started_at


def _put(engine, tg_user_id: int, payload: dict):
    with Session(engine) as session:
        return put_day_mark(session, tg_user_id, DayMarkIn.model_validate(payload), get_day_content())


def _rows(engine, pid):
    with engine.connect() as conn:
        return conn.execute(
            text("SELECT pid, day_started_at, block_id, value, at FROM day_marks WHERE pid = :p"),
            {"p": pid},
        ).all()


def _http_error(engine, tg_user_id: int, payload: dict) -> HTTPException:
    with pytest.raises(HTTPException) as exc:
        _put(engine, tg_user_id, payload)
    return exc.value


def test_body_validation():
    with pytest.raises(ValidationError):
        DayMarkIn.model_validate({"block_id": "a" * 33, "value": "done"})
    with pytest.raises(ValidationError):
        DayMarkIn.model_validate({"block_id": "Bad-Id", "value": "done"})
    with pytest.raises(ValidationError):
        DayMarkIn.model_validate({"block_id": "ok", "value": "maybe"})
    body = DayMarkIn.model_validate({"block_id": "a" * 32, "value": "done", "pid": "x"})
    assert not hasattr(body, "pid")


def test_mark_and_toggle_keeps_at(db_engine):
    pid, _ = _open_day(db_engine, 9001)
    block = _block_ids()[0]
    assert _put(db_engine, 9001, {"block_id": block, "value": "done"}).value == "done"
    first = _rows(db_engine, pid)
    assert len(first) == 1 and first[0].value is True
    assert _put(db_engine, 9001, {"block_id": block, "value": "not_done"}).value == "not_done"
    second = _rows(db_engine, pid)
    assert len(second) == 1 and second[0].value is False
    assert _u(second[0].at) == _u(first[0].at)  # at — время первой отметки (В19)


def test_block_not_in_day_422(db_engine):
    pid, _ = _open_day(db_engine, 9002)
    assert "zz_not_in_day" not in _block_ids()
    err = _http_error(db_engine, 9002, {"block_id": "zz_not_in_day", "value": "done"})
    assert (err.status_code, err.detail["code"]) == (422, "BLOCK_NOT_IN_DAY")
    assert _rows(db_engine, pid) == []


def test_day_already_submitted_409(db_engine):
    pid, started = _open_day(db_engine, 9003)
    with Session(db_engine) as session:
        insert_idempotency_key(session, key_day_done(pid, started), KIND_DAY_DONE)
        session.commit()
    err = _http_error(db_engine, 9003, {"block_id": _block_ids()[0], "value": "done"})
    assert (err.status_code, err.detail["code"]) == (409, "DAY_ALREADY_SUBMITTED")
    assert _rows(db_engine, pid) == []


def test_day_not_started_409(db_engine):
    pid = _registered(db_engine, 9004)
    err = _http_error(db_engine, 9004, {"block_id": _block_ids()[0], "value": "done"})
    assert (err.status_code, err.detail["code"]) == (409, "DAY_NOT_STARTED")
    assert _rows(db_engine, pid) == []


def test_tombstoned_404_without_write(db_engine):
    pid, _ = _open_day(db_engine, 9005)
    with db_engine.begin() as conn:
        conn.execute(
            text("UPDATE tg_user_registry SET tombstoned_at = now() WHERE pid = :p"), {"p": pid}
        )
    err = _http_error(db_engine, 9005, {"block_id": _block_ids()[0], "value": "done"})
    assert (err.status_code, err.detail["code"]) == (404, "PARTICIPANT_NOT_FOUND")
    assert _rows(db_engine, pid) == []


def test_pid_and_day_started_at_from_body_ignored(db_engine):
    pid, started = _open_day(db_engine, 9006)
    stranger = uuid.uuid4()
    payload = {
        "block_id": _block_ids()[0],
        "value": "done",
        "pid": str(stranger),
        "day_started_at": "2001-01-01T00:00:00+00:00",
    }
    _put(db_engine, 9006, payload)
    rows = _rows(db_engine, pid)
    assert len(rows) == 1
    assert rows[0].pid == pid
    assert dsa(rows[0].day_started_at) == dsa(started)
    assert _rows(db_engine, stranger) == []


def _set_lives(engine, pid, lives: int) -> None:
    # Только в тесте, через db_engine (владелец БД); run_once после UPDATE не вызывать.
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE participant_state SET lives = :l WHERE pid = :p"), {"l": lives, "p": pid}
        )


def test_zero_lives_409_nothing_written(db_engine):
    pid, _ = _open_day(db_engine, 9007)
    _set_lives(db_engine, pid, 0)
    err = _http_error(db_engine, 9007, {"block_id": _block_ids()[0], "value": "done"})
    assert err.status_code == 409
    assert err.detail == {"code": CODE_DAY_BLOCKED_NO_LIVES, "message": MSG_DAY_BLOCKED_NO_LIVES}
    assert _rows(db_engine, pid) == []


def test_one_life_mark_accepted(db_engine):
    pid, _ = _open_day(db_engine, 9008)
    _set_lives(db_engine, pid, 1)
    block = _block_ids()[0]
    assert _put(db_engine, 9008, {"block_id": block, "value": "done"}).value == "done"
    rows = _rows(db_engine, pid)
    assert [(r.block_id, r.value) for r in rows] == [(block, True)]
