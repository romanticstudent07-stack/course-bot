"""Проектор v8–v10 (api-pause-1a раздел 8; api-pause-3b; pause-move-1a2 §9): паузы участника.
С БД — только CI.

Фикстуры — по образцу tests/test_projector_restart.py. Строку participant_pauses и события
пишет тест напрямую владельцем БД (писателей ещё нет: T3, T4, часы T2b); состояние
готовит прямым UPDATE — только в тесте.
"""
import json
import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import day_clock, projector
from app.projector import ProjectorResult, run_once
from app.routers.day import enter_day_by_test_flag
from app.routers.onboarding import register_with_consents

MSK_NAME = "Europe/Moscow"
MSK = ZoneInfo(MSK_NAME)
OLD_STARTED = datetime(2026, 11, 1, 0, 0, tzinfo=MSK)
CYCLE = datetime(2026, 11, 1, 0, 0, tzinfo=MSK)
START = datetime(2026, 11, 21, 0, 0, tzinfo=MSK)
END = datetime(2026, 11, 24, 0, 0, tzinfo=MSK)  # 3 дня
APPROVE_AT = datetime(2026, 11, 20, 10, 0, tzinfo=MSK)
STARTED_AT = datetime(2026, 11, 21, 0, 1, tzinfo=MSK)
POSITION = (2, 3, 5)


def _u(ts: datetime) -> datetime:
    return ts.astimezone(timezone.utc)


def _active(engine, tg_user_id: int, *, flags: str = "{}", phase: str = "active", lives: int = 3):
    """Участник с позицией (2, 3, 5, OLD_STARTED), tz Europe/Moscow, бюджет (14, CYCLE, 0)."""
    with Session(engine) as session:
        pid = register_with_consents(session, tg_user_id, ["C0", "C1"]).participant.pid
    run_once(engine)
    with Session(engine) as session:
        enter_day_by_test_flag(session, tg_user_id, True)
    run_once(engine)
    with engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE participant_state SET stage_no = 2, module_no = 3, day_no = 5, "
                "day_started_at = :s, missed_streak = 1, tz = :tz, lives = :l, "
                "status_flags = CAST(:f AS text[]), lifecycle_phase = :ph WHERE pid = :p"
            ),
            {"p": pid, "s": OLD_STARTED, "tz": MSK_NAME, "l": lives, "f": flags, "ph": phase},
        )
    _set_budget(engine, pid, 14, CYCLE, 0)
    return pid


def _set_budget(engine, pid, d: int, c: datetime, r: int) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO pause_budgets (pid, days_budget_remaining_annual, cycle_start_at, "
                "restart_no) VALUES (:p, :d, :c, :r) ON CONFLICT (pid) DO UPDATE SET "
                "days_budget_remaining_annual = :d, cycle_start_at = :c, restart_no = :r"
            ),
            {"p": pid, "d": d, "c": c, "r": r},
        )


def _pause(
    engine,
    pid,
    *,
    start: datetime = START,
    end: datetime = END,
    status: str = "requested",
    stage_no: int | None = None,
    restart_no: int | None = None,
    ended_at: datetime | None = None,
    op: str = "op-1",
) -> int:
    with engine.begin() as conn:
        return conn.execute(
            text(
                "INSERT INTO participant_pauses (pid, kind, status, start_at, planned_end_at, "
                "ended_at, stage_no, restart_no, client_op_id) "
                "VALUES (:p, 'user', :st, :s, :e, :ea, :sn, :rn, :op) RETURNING id"
            ),
            {
                "p": pid,
                "st": status,
                "s": start,
                "e": end,
                "ea": ended_at,
                "sn": stage_no,
                "rn": restart_no,
                "op": op,
            },
        ).scalar_one()


def _event(engine, pid, kind: str, payload: dict, at: datetime) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO participant_events (pid, kind, payload, actor, actor_role, at) "
                "VALUES (:p, :k, CAST(:pl AS jsonb), 'system', 'system', :at)"
            ),
            {"p": pid, "k": kind, "pl": json.dumps(payload), "at": at},
        )


def _state(engine, pid):
    with engine.connect() as conn:
        return conn.execute(
            text(
                "SELECT stage_no, module_no, day_no, day_started_at, missed_streak, lives, "
                "lifecycle_phase, status_flags, projector_version, tz "
                "FROM participant_state WHERE pid = :p"
            ),
            {"p": pid},
        ).one()


def _budget(engine, pid):
    with engine.connect() as conn:
        return conn.execute(
            text(
                "SELECT days_budget_remaining_annual, cycle_start_at, restart_no "
                "FROM pause_budgets WHERE pid = :p"
            ),
            {"p": pid},
        ).first()


def _pause_row(engine, pause_id: int):
    with engine.connect() as conn:
        return conn.execute(
            text(
                "SELECT status, stage_no, restart_no, ended_at, start_at, planned_end_at "
                "FROM participant_pauses WHERE id = :i"
            ),
            {"i": pause_id},
        ).one()


def _warnings(caplog) -> list[str]:
    return [
        r.getMessage()
        for r in caplog.records
        if r.name == "app.projector" and r.levelno == logging.WARNING
    ]


def _start(engine, pid, pause_id: int) -> None:
    _event(engine, pid, "pause_approved", {"pause_id": pause_id}, APPROVE_AT)
    _event(engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)


def _resched(pause_id: int, shift, start: datetime, end: datetime) -> dict:
    """Payload pause_rescheduled (pause-move-1a1 §7): даты — _u(x).isoformat()."""
    return {
        "pause_id": pause_id,
        "shift_days": shift,
        "start_at": _u(start).isoformat(),
        "planned_end_at": _u(end).isoformat(),
    }


def _infos(caplog) -> list[str]:
    return [
        r.getMessage()
        for r in caplog.records
        if r.name == "app.projector" and r.levelno == logging.INFO
    ]


def _dates(engine, pause_id: int) -> tuple[datetime, datetime]:
    row = _pause_row(engine, pause_id)
    return _u(row.start_at), _u(row.planned_end_at)


DAY = timedelta(days=1)
RESCHED_AT = datetime(2026, 11, 19, 12, 0, tzinfo=MSK)


# P1: requested → approved → active → ended expired.
def test_p1_path_expired(db_engine):
    pid = _active(db_engine, 4801)
    pause_id = _pause(db_engine, pid)
    _event(db_engine, pid, "pause_approved", {"pause_id": pause_id}, APPROVE_AT)
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    assert _pause_row(db_engine, pause_id).status == "approved"

    _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    row = _pause_row(db_engine, pause_id)
    assert (row.status, row.stage_no, row.restart_no) == ("active", 2, 0)
    state = _state(db_engine, pid)
    assert list(state.status_flags) == ["pause_user"]
    assert state.lifecycle_phase == "sleeping"
    assert state.projector_version == 10
    assert _budget(db_engine, pid).days_budget_remaining_annual == 14 - 3

    ended_at = END + timedelta(minutes=5)
    _event(db_engine, pid, "pause_ended", {"pause_id": pause_id, "reason": "expired"}, ended_at)
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    row = _pause_row(db_engine, pause_id)
    assert row.status == "ended"
    assert _u(row.ended_at) == _u(ended_at)
    state = _state(db_engine, pid)
    assert list(state.status_flags) == []
    assert state.lifecycle_phase == "active"
    assert (state.stage_no, state.module_no, state.day_no) == POSITION
    assert _u(state.day_started_at) == _u(END)
    assert state.missed_streak == 0
    assert _budget(db_engine, pid).days_budget_remaining_annual == 11


# P2: by_participant — возврат по Р6, день нажатия не возвращается.
def test_p2_by_participant_refund(db_engine):
    pid = _active(db_engine, 4802)
    pause_id = _pause(db_engine, pid)
    _start(db_engine, pid, pause_id)
    pressed = datetime(2026, 11, 22, 15, 0, tzinfo=MSK)
    _event(
        db_engine, pid, "pause_ended", {"pause_id": pause_id, "reason": "by_participant"}, pressed
    )
    assert run_once(db_engine) == ProjectorResult(processed=3, skipped=0)
    d = day_clock.next_midnight(pressed, MSK_NAME)
    state = _state(db_engine, pid)
    assert _u(state.day_started_at) == _u(d)
    assert (state.stage_no, state.module_no, state.day_no) == POSITION
    assert list(state.status_flags) == []
    # 14 − 3 + (24.11 − 23.11 = 1); 22.11 потрачен.
    assert _budget(db_engine, pid).days_budget_remaining_annual == 12


# P3: pause_approved при at ≥ start_at → approved. Р14 отменён (api-pause-3b Д2).
def test_p3_late_approve_approved(db_engine):
    pid = _active(db_engine, 4803)
    pause_id = _pause(db_engine, pid)
    _event(db_engine, pid, "pause_approved", {"pause_id": pause_id}, START)
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    assert _pause_row(db_engine, pause_id).status == "approved"
    assert list(_state(db_engine, pid).status_flags) == []


# P4: pause_started с нарушенным правилом → cancelled, флага нет, бюджет цел (Р15).
@pytest.mark.parametrize("reason", ["block_lives", "no_budget", "stage_taken", "gap_24h"])
def test_p4_start_refused(db_engine, caplog, reason):
    if reason == "block_lives":
        pid = _active(db_engine, 4804, flags="{block_lives}", phase="sleeping", lives=0)
    else:
        pid = _active(db_engine, 4804)
    if reason == "no_budget":
        _set_budget(db_engine, pid, 2, CYCLE, 0)
    if reason == "stage_taken":
        _pause(
            db_engine, pid, start=datetime(2026, 11, 2, 0, 0, tzinfo=MSK),
            end=datetime(2026, 11, 5, 0, 0, tzinfo=MSK), status="ended", stage_no=2,
            restart_no=0, ended_at=datetime(2026, 11, 5, 0, 0, tzinfo=MSK), op="op-old",
        )
    if reason == "gap_24h":
        _pause(
            db_engine, pid, start=datetime(2026, 11, 18, 0, 0, tzinfo=MSK),
            end=datetime(2026, 11, 20, 0, 0, tzinfo=MSK), status="ended", stage_no=1,
            restart_no=0, ended_at=datetime(2026, 11, 20, 12, 0, tzinfo=MSK), op="op-old",
        )
    budget_before = _budget(db_engine, pid)
    flags_before = list(_state(db_engine, pid).status_flags)
    pause_id = _pause(db_engine, pid)
    caplog.set_level(logging.WARNING, logger="app.projector")
    _start(db_engine, pid, pause_id)
    assert run_once(db_engine) == ProjectorResult(processed=2, skipped=0)
    assert _pause_row(db_engine, pause_id).status == "cancelled"
    state = _state(db_engine, pid)
    assert "pause_user" not in list(state.status_flags)
    assert list(state.status_flags) == flags_before
    assert _budget(db_engine, pid) == budget_before
    assert any(f"pause_started отклонён: {reason}" in m for m in _warnings(caplog))


# P5: повтор pause_started — без двойного списания.
def test_p5_repeat_started_no_double_charge(db_engine):
    pid = _active(db_engine, 4805)
    pause_id = _pause(db_engine, pid)
    _start(db_engine, pid, pause_id)
    _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
    assert run_once(db_engine) == ProjectorResult(processed=2, skipped=1)
    assert _budget(db_engine, pid).days_budget_remaining_annual == 11
    assert list(_state(db_engine, pid).status_flags) == ["pause_user"]


# P6: годовщина во время паузы → новый цикл 14, возврата нет (Р8, Р9).
def test_p6_anniversary_during_pause_no_refund(db_engine):
    pid = _active(db_engine, 4806)
    _set_budget(db_engine, pid, 5, datetime(2025, 11, 22, 0, 0, tzinfo=MSK), 0)
    pause_id = _pause(db_engine, pid)
    _start(db_engine, pid, pause_id)
    assert run_once(db_engine) == ProjectorResult(processed=2, skipped=0)
    assert _budget(db_engine, pid).days_budget_remaining_annual == 2
    pressed = datetime(2026, 11, 22, 10, 0, tzinfo=MSK)
    _event(
        db_engine, pid, "pause_ended", {"pause_id": pause_id, "reason": "by_participant"}, pressed
    )
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    budget = _budget(db_engine, pid)
    assert budget.days_budget_remaining_annual == 14
    assert _u(budget.cycle_start_at) == _u(datetime(2026, 11, 22, 0, 0, tzinfo=MSK))


# P7: day_entered создаёт pause_budgets один раз; второй day_entered строку не меняет.
def test_p7_day_entered_creates_budget_once(db_engine):
    with Session(db_engine) as session:
        pid = register_with_consents(session, 4807, ["C0", "C1"]).participant.pid
    run_once(db_engine)
    assert _budget(db_engine, pid) is None
    with Session(db_engine) as session:
        enter_day_by_test_flag(session, 4807, True)
    run_once(db_engine)
    with db_engine.connect() as conn:
        first_at = conn.execute(
            text(
                "SELECT at FROM participant_events WHERE pid = :p AND kind = 'day_entered' "
                "ORDER BY id LIMIT 1"
            ),
            {"p": pid},
        ).scalar_one()
    tz = _state(db_engine, pid).tz or MSK_NAME
    budget = _budget(db_engine, pid)
    assert budget.days_budget_remaining_annual == 14
    assert budget.restart_no == 0
    assert _u(budget.cycle_start_at) == _u(
        day_clock.last_midnight(day_clock.active_from(first_at, tz), tz)
    )

    _set_budget(db_engine, pid, 3, CYCLE, 0)
    with db_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE participant_state SET stage_no = NULL, module_no = NULL, day_no = NULL, "
                "day_started_at = NULL WHERE pid = :p"
            ),
            {"p": pid},
        )
    _event(
        db_engine, pid, "day_entered", {"stage_no": 1, "module_no": 1, "day_no": 1},
        datetime(2026, 12, 1, 9, 0, tzinfo=MSK),
    )
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    budget = _budget(db_engine, pid)
    assert budget.days_budget_remaining_annual == 3
    assert _u(budget.cycle_start_at) == _u(CYCLE)


# P8: restart_paid → пауза того же Этапа снова разрешена (Р11).
def test_p8_restart_allows_same_stage(db_engine):
    pid = _active(db_engine, 4808, flags="{block_lives}", phase="sleeping", lives=0)
    _pause(
        db_engine, pid, start=datetime(2026, 11, 2, 0, 0, tzinfo=MSK),
        end=datetime(2026, 11, 5, 0, 0, tzinfo=MSK), status="ended", stage_no=2,
        restart_no=0, ended_at=datetime(2026, 11, 5, 0, 0, tzinfo=MSK), op="op-old",
    )
    _event(db_engine, pid, "restart_paid", {}, datetime(2026, 11, 10, 9, 0, tzinfo=MSK))
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    assert _budget(db_engine, pid).restart_no == 1
    pause_id = _pause(db_engine, pid)
    _start(db_engine, pid, pause_id)
    assert run_once(db_engine) == ProjectorResult(processed=2, skipped=0)
    row = _pause_row(db_engine, pause_id)
    assert (row.status, row.stage_no, row.restart_no) == ("active", 2, 1)
    assert _budget(db_engine, pid).days_budget_remaining_annual == 11


# P9: reissue_day без day_start — как в v7 (D = next_midnight(at, tz)).
def test_p9_reissue_day_default(db_engine):
    pid = _active(db_engine, 4809)
    at = datetime(2026, 11, 20, 9, 0, tzinfo=MSK)
    with db_engine.begin() as conn:
        d = projector.reissue_day(conn, pid, (2, 1, 1), at, MSK_NAME)
    expected = day_clock.next_midnight(at, MSK_NAME)
    assert _u(d) == _u(expected)
    state = _state(db_engine, pid)
    assert (state.stage_no, state.module_no, state.day_no) == (2, 1, 1)
    assert _u(state.day_started_at) == _u(expected)
    assert state.missed_streak == 0


# P10: pause_started из requested без pause_approved — авто-старт (канон 02 П.2, api-pause-3b Д1).
def test_p10_started_from_requested(db_engine):
    pid = _active(db_engine, 4810)
    pause_id = _pause(db_engine, pid)
    _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    row = _pause_row(db_engine, pause_id)
    assert (row.status, row.stage_no, row.restart_no) == ("active", 2, 0)
    state = _state(db_engine, pid)
    assert list(state.status_flags) == ["pause_user"]
    assert state.lifecycle_phase == "sleeping"
    assert _budget(db_engine, pid).days_budget_remaining_annual == 11


# P11: отказ Р15 гасит заявку requested (api-pause-3b Д4).
def test_p11_requested_refused_cancelled(db_engine, caplog):
    pid = _active(db_engine, 4811, flags="{block_lives}", phase="sleeping", lives=0)
    budget_before = _budget(db_engine, pid)
    pause_id = _pause(db_engine, pid)
    caplog.set_level(logging.WARNING, logger="app.projector")
    _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    assert _pause_row(db_engine, pause_id).status == "cancelled"
    assert "pause_user" not in list(_state(db_engine, pid).status_flags)
    assert _budget(db_engine, pid) == budget_before
    assert any("pause_started отклонён: block_lives" in m for m in _warnings(caplog))


# P12: кнопки Автора после авто-старта — без смены статуса и без WARNING (api-pause-3b Д5).
def test_p12_late_buttons_after_auto_start(db_engine, caplog):
    pid = _active(db_engine, 4812)
    pause_id = _pause(db_engine, pid)
    _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    assert _pause_row(db_engine, pause_id).status == "active"

    caplog.clear()
    caplog.set_level(logging.INFO, logger="app.projector")
    late = START + timedelta(hours=1)
    _event(db_engine, pid, "pause_approved", {"pause_id": pause_id}, late)
    _event(db_engine, pid, "pause_rejected", {"pause_id": pause_id}, late)
    result = run_once(db_engine)
    assert result.processed + result.skipped == 2
    assert _pause_row(db_engine, pause_id).status == "active"
    assert list(_state(db_engine, pid).status_flags) == ["pause_user"]
    assert _warnings(caplog) == []
    infos = [
        r.getMessage()
        for r in caplog.records
        if r.name == "app.projector" and r.levelno == logging.INFO
    ]
    assert any("пропущен: пауза уже active" in m for m in infos)


# P13: перенос requested на +1 день — даты сдвинуты, статус, состояние и бюджет те же.
def test_p13_reschedule_requested_plus_one(db_engine):
    pid = _active(db_engine, 4813)
    pause_id = _pause(db_engine, pid)
    state_before = _state(db_engine, pid)
    budget_before = _budget(db_engine, pid)
    _event(
        db_engine, pid, "pause_rescheduled",
        _resched(pause_id, 1, START + DAY, END + DAY), RESCHED_AT,
    )
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    row = _pause_row(db_engine, pause_id)
    assert row.status == "requested"
    assert (_u(row.start_at), _u(row.planned_end_at)) == (_u(START + DAY), _u(END + DAY))
    state = _state(db_engine, pid)
    assert list(state.status_flags) == list(state_before.status_flags)
    assert state.lifecycle_phase == state_before.lifecycle_phase
    assert (state.stage_no, state.module_no, state.day_no) == POSITION
    assert _u(state.day_started_at) == _u(state_before.day_started_at)
    assert _budget(db_engine, pid) == budget_before


# P14: перенос approved на +2 дня — даты сдвинуты, статус approved.
def test_p14_reschedule_approved_plus_two(db_engine):
    pid = _active(db_engine, 4814)
    pause_id = _pause(db_engine, pid)
    _event(db_engine, pid, "pause_approved", {"pause_id": pause_id}, APPROVE_AT)
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    _event(
        db_engine, pid, "pause_rescheduled",
        _resched(pause_id, 2, START + 2 * DAY, END + 2 * DAY), RESCHED_AT,
    )
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)
    row = _pause_row(db_engine, pause_id)
    assert row.status == "approved"
    assert (_u(row.start_at), _u(row.planned_end_at)) == (_u(START + 2 * DAY), _u(END + 2 * DAY))


# P15: пауза не requested / approved или чужая — пропуск, даты целы, WARNING.
@pytest.mark.parametrize("case", ["active", "cancelled", "ended", "other_pid"])
def test_p15_reschedule_not_allowed(db_engine, caplog, case):
    pid = _active(db_engine, 4815)
    pause_id = _pause(db_engine, pid)
    event_pid = pid
    if case == "active":
        _start(db_engine, pid, pause_id)
    elif case == "cancelled":
        _event(db_engine, pid, "pause_cancel", {"pause_id": pause_id}, APPROVE_AT)
    elif case == "ended":
        _start(db_engine, pid, pause_id)
        _event(
            db_engine, pid, "pause_ended", {"pause_id": pause_id, "reason": "expired"},
            END + timedelta(minutes=5),
        )
    else:
        event_pid = _active(db_engine, 4816)
    run_once(db_engine)
    before = _dates(db_engine, pause_id)
    caplog.clear()
    caplog.set_level(logging.WARNING, logger="app.projector")
    _event(
        db_engine, event_pid, "pause_rescheduled",
        _resched(pause_id, 1, START + DAY, END + DAY), RESCHED_AT,
    )
    assert run_once(db_engine) == ProjectorResult(processed=0, skipped=1)
    assert _dates(db_engine, pause_id) == before
    expected = "pause: not found" if case == "other_pid" else "pause: status not allowed"
    assert any(expected in m for m in _warnings(caplog))


def _bad_payload(case: str, pause_id: int):
    good = _resched(pause_id, 1, START + DAY, END + DAY)
    if case == "not_dict":
        return [pause_id, 1]
    if case == "no_pause_id":
        return {k: v for k, v in good.items() if k != "pause_id"}
    if case == "pause_id_true":
        return {**good, "pause_id": True}
    if case == "shift_3":
        return {**good, "shift_days": 3}
    if case == "shift_true":
        return {**good, "shift_days": True}
    if case == "shift_str":
        return {**good, "shift_days": "1"}
    if case == "start_x":
        return {**good, "start_at": "x"}
    if case == "start_naive":
        return {**good, "start_at": (START + DAY).replace(tzinfo=None).isoformat()}
    if case == "end_not_after_start":
        return {**good, "planned_end_at": good["start_at"]}
    if case == "shift_mismatch":
        return _resched(pause_id, 1, START + 2 * DAY, END + 2 * DAY)
    if case == "length_changed":
        return _resched(pause_id, 1, START + DAY, END + 2 * DAY)
    raise AssertionError(case)


# P16: битый payload — пропуск, WARNING «bad payload», даты целы.
@pytest.mark.parametrize(
    "case",
    [
        "not_dict",
        "no_pause_id",
        "pause_id_true",
        "shift_3",
        "shift_true",
        "shift_str",
        "start_x",
        "start_naive",
        "end_not_after_start",
        "shift_mismatch",
        "length_changed",
    ],
)
def test_p16_reschedule_bad_payload(db_engine, caplog, case):
    pid = _active(db_engine, 4817)
    pause_id = _pause(db_engine, pid)
    before = _dates(db_engine, pause_id)
    caplog.clear()
    caplog.set_level(logging.WARNING, logger="app.projector")
    _event(db_engine, pid, "pause_rescheduled", _bad_payload(case, pause_id), RESCHED_AT)
    assert run_once(db_engine) == ProjectorResult(processed=0, skipped=1)
    assert _dates(db_engine, pause_id) == before
    assert _pause_row(db_engine, pause_id).status == "requested"
    assert any("bad payload" in m for m in _warnings(caplog))


# P17: перенос +1, затем pause_started — пауза active с новой даты, списано 3 дня.
def test_p17_reschedule_then_started(db_engine):
    pid = _active(db_engine, 4818)
    pause_id = _pause(db_engine, pid)
    _event(
        db_engine, pid, "pause_rescheduled",
        _resched(pause_id, 1, START + DAY, END + DAY), RESCHED_AT,
    )
    _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT + DAY)
    assert run_once(db_engine) == ProjectorResult(processed=2, skipped=0)
    row = _pause_row(db_engine, pause_id)
    assert row.status == "active"
    assert _u(row.start_at) == _u(START + DAY)
    assert _budget(db_engine, pid).days_budget_remaining_annual == 14 - 3


# P18: повтор того же события — пропуск с INFO, без WARNING, сдвиг один раз.
def test_p18_reschedule_repeat_info(db_engine, caplog):
    pid = _active(db_engine, 4819)
    pause_id = _pause(db_engine, pid)
    caplog.clear()
    caplog.set_level(logging.INFO, logger="app.projector")
    payload = _resched(pause_id, 1, START + DAY, END + DAY)
    _event(db_engine, pid, "pause_rescheduled", payload, RESCHED_AT)
    _event(db_engine, pid, "pause_rescheduled", payload, RESCHED_AT)
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=1)
    assert any("already rescheduled" in m for m in _infos(caplog))
    assert _warnings(caplog) == []
    assert _dates(db_engine, pause_id) == (_u(START + DAY), _u(END + DAY))


# P12b: поздние кнопки по заявке ended / cancelled — пропуск, INFO, без WARNING (Д5).
@pytest.mark.parametrize("status", ["ended", "cancelled"])
def test_p12b_late_buttons_ended_cancelled(db_engine, caplog, status):
    pid = _active(db_engine, 4820)
    pause_id = _pause(db_engine, pid)
    if status == "ended":
        _start(db_engine, pid, pause_id)
        _event(
            db_engine, pid, "pause_ended", {"pause_id": pause_id, "reason": "expired"},
            END + timedelta(minutes=5),
        )
    else:
        _event(db_engine, pid, "pause_cancel", {"pause_id": pause_id}, APPROVE_AT)
    run_once(db_engine)
    assert _pause_row(db_engine, pause_id).status == status
    caplog.clear()
    caplog.set_level(logging.INFO, logger="app.projector")
    late = END + timedelta(hours=1)
    _event(db_engine, pid, "pause_approved", {"pause_id": pause_id}, late)
    _event(db_engine, pid, "pause_rejected", {"pause_id": pause_id}, late)
    assert run_once(db_engine) == ProjectorResult(processed=0, skipped=2)
    assert _pause_row(db_engine, pause_id).status == status
    assert _warnings(caplog) == []
    assert sum(f"пропущен: пауза уже {status}" in m for m in _infos(caplog)) == 2


# P19: rejected → started в одном run_once — отказ выигрывает, INFO, без WARNING.
def test_p19_rejected_then_started_quiet(db_engine, caplog):
    pid = _active(db_engine, 4821)
    budget_before = _budget(db_engine, pid)
    pause_id = _pause(db_engine, pid)
    caplog.clear()
    caplog.set_level(logging.INFO, logger="app.projector")
    _event(db_engine, pid, "pause_rejected", {"pause_id": pause_id}, APPROVE_AT)
    _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=1)
    assert _pause_row(db_engine, pause_id).status == "rejected"
    assert list(_state(db_engine, pid).status_flags) == []
    assert _budget(db_engine, pid) == budget_before
    assert _warnings(caplog) == []
    assert any("пропущен: пауза уже rejected" in m for m in _infos(caplog))


# P20: started → approved в одном run_once — active, бюджет 11, без WARNING.
def test_p20_started_then_approved_one_batch(db_engine, caplog):
    pid = _active(db_engine, 4822)
    pause_id = _pause(db_engine, pid)
    caplog.clear()
    caplog.set_level(logging.INFO, logger="app.projector")
    _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
    late = START + timedelta(hours=1)
    _event(db_engine, pid, "pause_approved", {"pause_id": pause_id}, late)
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=1)
    assert _pause_row(db_engine, pause_id).status == "active"
    assert list(_state(db_engine, pid).status_flags) == ["pause_user"]
    assert _budget(db_engine, pid).days_budget_remaining_annual == 11
    assert _warnings(caplog) == []
    assert any("пропущен: пауза уже active" in m for m in _infos(caplog))


# P21: approve с at = START, затем started в одном run_once — active (к P3).
def test_p21_late_approve_then_started(db_engine):
    pid = _active(db_engine, 4823)
    pause_id = _pause(db_engine, pid)
    _event(db_engine, pid, "pause_approved", {"pause_id": pause_id}, START)
    _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
    assert run_once(db_engine) == ProjectorResult(processed=2, skipped=0)
    row = _pause_row(db_engine, pause_id)
    assert (row.status, row.stage_no, row.restart_no) == ("active", 2, 0)
    assert list(_state(db_engine, pid).status_flags) == ["pause_user"]
    assert _budget(db_engine, pid).days_budget_remaining_annual == 11


# P22: cancel → started в одном run_once — отмена выигрывает, INFO, без WARNING.
def test_p22_cancel_then_started_quiet(db_engine, caplog):
    pid = _active(db_engine, 4824)
    budget_before = _budget(db_engine, pid)
    pause_id = _pause(db_engine, pid)
    caplog.clear()
    caplog.set_level(logging.INFO, logger="app.projector")
    _event(db_engine, pid, "pause_cancel", {"pause_id": pause_id}, APPROVE_AT)
    _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=1)
    assert _pause_row(db_engine, pause_id).status == "cancelled"
    assert list(_state(db_engine, pid).status_flags) == []
    assert _budget(db_engine, pid) == budget_before
    assert _warnings(caplog) == []
    assert any("пропущен: пауза уже cancelled" in m for m in _infos(caplog))
