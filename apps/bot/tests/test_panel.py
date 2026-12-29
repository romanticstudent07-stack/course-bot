"""Ядро Панели (panel-core-bot): ключи, callback_data, мастер, транзакции. Без сети и Postgres.

FakeDb хранит таблицы в памяти и откатывает их при ошибке, как настоящая транзакция: так видно, что
аудит, событие и строка мастера меняются вместе. Операция FakeOp — вымышленная.
"""
import asyncio
import copy
import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from bot import life, panel, panel_db, panel_registry, panel_store, texts

OWNER, STRANGER, HELPER = 555, 4242, 777
GROUP = -1001234
PID = UUID("11111111-1111-1111-1111-111111111111")
SHORT_NO = 42
T0 = datetime(2026, 12, 29, 10, 30, tzinfo=timezone.utc)
DSN = "postgresql://x/y"
EVENT_SQL = "INSERT INTO participant_events (fake)"
EXPECTED_SQL = "SELECT fake_state"


class Cursor:
    def __init__(self, rows=()):
        self.rows, self.rowcount = list(rows), len(rows)

    async def fetchone(self):
        return self.rows[0] if self.rows else None

    async def fetchall(self):
        return self.rows


class FakeDb:
    TABLES = ("whitelist", "dialogs", "audit", "events")

    def __init__(self):
        self.now = T0
        self.whitelist = {OWNER: "owner", HELPER: "moderator"}
        self.dialogs: dict[str, dict] = {}
        self.audit: list[dict] = []
        self.events: list[tuple] = []       # (id, pid, kind)
        self.state = 1
        self.log: list = []
        self.fail_on = None                 # SQL или предикат (sql, params)
        self.down = False
        self.hide_executed = 0              # сколько раз EXECUTED_SEEN «не видит» строку (гонка)
        self.opened = self.closed = 0
        self.close_error = None             # исключение, которое поднимет Conn.close
        self.close_hang = False             # Conn.close зависает

    async def connect(self, _dsn):
        if self.down:
            raise OSError("db down secret-detail")
        self.opened += 1
        return Conn(self)

    def snapshot(self):
        return {t: copy.deepcopy(getattr(self, t)) for t in self.TABLES}

    def restore(self, saved):
        for table, value in saved.items():
            setattr(self, table, value)

    def decisions(self):
        return [a["decision"] for a in self.audit]

    def last_tx(self):
        """SQL последней транзакции без begin/commit и её исход."""
        start = max(i for i, e in enumerate(self.log) if e == "begin")
        return [e[0] for e in self.log[start + 1:-1]], self.log[-1]

    def tx_with(self, sql):
        """Все SQL той транзакции, где есть sql."""
        found, current = [], []
        for entry in self.log:
            if entry == "begin":
                current = []
            elif entry in ("commit", "rollback"):
                if sql in current:
                    found = current
            else:
                current.append(entry[0])
        return found


class _Tx:
    def __init__(self, db):
        self.db = db

    async def __aenter__(self):
        self.saved = self.db.snapshot()
        self.db.log.append("begin")

    async def __aexit__(self, exc_type, exc, tb):
        if exc_type:
            self.db.restore(self.saved)
        self.db.log.append("rollback" if exc_type else "commit")
        return False


class Conn:
    def __init__(self, db):
        self.db = db

    def transaction(self):
        return _Tx(self.db)

    async def close(self):
        self.db.closed += 1
        if self.db.close_hang:
            await asyncio.sleep(5)
        if self.db.close_error is not None:
            raise self.db.close_error

    def _row(self, d):
        return (d["dialog_id"], d["actor_id"], d["cmd"], d["pid"], d["step"], copy.deepcopy(d["params"]),
                d["schema_version"], copy.deepcopy(d["expected_state"]), d["nonce"],
                d["expires_at"] <= self.db.now)

    async def execute(self, sql, params=None):  # noqa: C901 — таблица «SQL → ответ»
        db = self.db
        db.log.append((sql, params))
        if db.fail_on is not None and (db.fail_on(sql, params) if callable(db.fail_on) else sql == db.fail_on):
            raise RuntimeError("boom secret-detail")
        if sql == panel_db.ROLE:
            role = db.whitelist.get(params[0])
            return Cursor([] if role is None else [(role,)])
        if sql == panel_store.ABANDONED:
            return Cursor([self._row(d) for d in db.dialogs.values()
                           if d["expires_at"] < db.now - timedelta(minutes=50)])
        if sql == panel_store.GET_FOR_UPDATE:
            d = db.dialogs.get(params[0])
            return Cursor([] if d is None else [self._row(d)])
        if sql == panel_store.FIND_QUESTION:
            return Cursor([self._row(d) for d in db.dialogs.values()
                           if d["actor_id"] == params[0] and d["step"] == 0
                           and str(d["params"]["chat_id"]) == params[1]
                           and str(d["params"]["message_id"]) == params[2]])
        if sql == panel_store.DELETE_ACTIVE:
            hits = [d for d in db.dialogs.values() if (d["actor_id"], d["cmd"], d["pid"]) == tuple(params)]
            for d in hits:
                del db.dialogs[d["dialog_id"]]
            return Cursor([self._row(d) for d in hits])
        if sql == panel_store.DELETE:
            db.dialogs.pop(params[0], None)
            return Cursor()
        if sql == panel_store.INSERT:
            dialog_id, actor_id, cmd, pid, step, js, version, expected, nonce = params
            assert all((d["actor_id"], d["cmd"], d["pid"]) != (actor_id, cmd, pid) for d in db.dialogs.values())
            db.dialogs[dialog_id] = dict(dialog_id=dialog_id, actor_id=actor_id, cmd=cmd, pid=pid, step=step,
                                         params=js.obj, schema_version=version, expected_state=expected.obj,
                                         nonce=nonce, expires_at=db.now + timedelta(minutes=10))
            return Cursor()
        if sql == panel_store.UPDATE_STEP:
            step, js, expected, nonce, dialog_id = params
            db.dialogs[dialog_id].update(step=step, params=js.obj, expected_state=expected.obj, nonce=nonce)
            return Cursor()
        if sql == panel_store.SET_MESSAGE:
            if params[1] in db.dialogs:
                db.dialogs[params[1]]["params"]["message_id"] = params[0]
            return Cursor()
        if sql in (panel_db.AUDIT, panel_db.AUDIT_EXECUTED):
            names = ("actor_id", "actor_role", "cmd", "pid", "params", "dialog_id", "decision", "reason",
                     "operation_key", "schema_version", "compensates")
            row = dict(zip(names, params, strict=True))
            row["params"] = row["params"].obj
            if sql == panel_db.AUDIT_EXECUTED and self._executed(row["operation_key"]):
                return Cursor()
            db.audit.append(row)
            return Cursor([(len(db.audit),)])
        if sql == panel_db.IGNORED_SEEN:
            seen = any(a["operation_key"] == params[0] and a["decision"] == "ignored" for a in db.audit)
            return Cursor([(1,)] if seen else [])
        if sql == panel_db.EXECUTED_SEEN:
            if db.hide_executed:
                db.hide_executed -= 1
                return Cursor()
            return Cursor([(1, {}, db.now)] if self._executed(params[0]) else [])
        if sql == panel_db.LAST_EVENT:
            ids = [e[0] for e in db.events if e[1] == params[0] and e[2] in params[1]]
            return Cursor([(max(ids) if ids else None,)])
        if sql == life.FIND:
            return Cursor([(PID, STRANGER)] if params[0] == SHORT_NO else [])
        if sql == EVENT_SQL:
            db.events.append((len(db.events) + 1, params[0], params[1]))
            return Cursor()
        if sql == EXPECTED_SQL:
            return Cursor([(db.state,)])
        assert sql in (life.LOCK, panel_db.LOCK_CMD), sql
        return Cursor([(None,)])

    def _executed(self, key):
        return any(a["operation_key"] == key and a["decision"] == "executed" for a in self.db.audit)


class FakeOp:
    """Вымышленная операция: параметр word, событие fake_done."""

    watch_kinds = ("fake_done",)

    def __init__(self, name="unpause_author", participant=True, one_shot=False):
        self.name, self.participant, self.one_shot = name, participant, one_shot

    def parse(self, args):
        if args == "bad":
            return panel.Refusal("bad_args", "Плохие аргументы")
        return {"word": args} if args else {}

    def ask(self, params):
        return None if "word" in params else panel.Ask("word", "Какое слово?")

    async def preview(self, conn, pid, params):
        if params["word"] == "deny":
            return panel.Refusal("denied_word", "Нельзя")
        return panel.Preview("Будет сделано")

    async def expected(self, conn, pid, params):
        cur = await conn.execute(EXPECTED_SQL)
        return {"state": (await cur.fetchone())[0], "pair": (1, 2)}  # кортеж → список в jsonb

    def resource_id(self, pid, params):
        return f"res:{pid}"

    def audit_params(self, params):
        return {"length": len(params["word"])}

    async def write_event(self, conn, pid, params):
        await conn.execute(EVENT_SQL, (pid, "fake_done"))

    def result_text(self, params):
        return "Принято."


def tx(db, fn):
    return asyncio.run(panel_db.run(db.connect, DSN, fn))


def start(db, op, raw="слово", short_no=SHORT_NO, actor=OWNER):
    return tx(db, lambda c: panel_db.start(c, op, actor_id=actor, role="owner", chat_id=GROUP,
                                           short_no=short_no, raw_args=raw))


def press(db, op, screen, action=panel.YES, actor=OWNER, nonce=None):
    pressed = panel.Press(screen.dialog_id, action, nonce or screen.nonce)
    return tx(db, lambda c: panel_db.press(c, {op.name: op}, pressed, actor_id=actor, role="owner"))


# --- 1. Ключи ---

def test_key_regular_depends_on_dialog():
    op = FakeOp()
    key = panel.operation_key(op, OWNER, PID, "A" * 12, {"word": "x"})
    assert key == panel.operation_key(op, OWNER, PID, "A" * 12, {"word": "y"})
    assert key != panel.operation_key(op, OWNER, PID, "B" * 12, {"word": "x"})
    assert key != panel.operation_key(op, OWNER + 1, PID, "A" * 12, {"word": "x"})
    assert key != panel.operation_key(op, OWNER, None, "A" * 12, {"word": "x"})
    assert key.startswith("p1:") and len(key) == 67


def test_key_one_shot_ignores_dialog_and_params():
    op = FakeOp(one_shot=True)
    key = panel.operation_key(op, OWNER, PID, "A" * 12, {"word": "x"})
    assert key == panel.operation_key(op, OWNER, PID, "B" * 12, {"word": "y"})
    assert key != panel.operation_key(op, OWNER, None, "A" * 12, {"word": "x"})
    assert len(key) == 67


def test_ignored_key_per_utc_hour():
    key = panel.ignored_key(STRANGER, "refund", T0)
    assert key.startswith("ign:") and len(key) == 68
    assert key == panel.ignored_key(STRANGER, "refund", T0 + timedelta(minutes=29))
    assert key != panel.ignored_key(STRANGER, "refund", T0 + timedelta(minutes=30))
    assert key == panel.ignored_key(STRANGER, "refund", T0.astimezone(timezone(timedelta(hours=3))))


# --- 2. callback_data и клавиатура ---

def test_callback_round_trip_and_limits():
    dialog_id, nonce = panel.new_dialog_id(), panel.new_nonce()
    assert len(dialog_id) == 12 and len(nonce) == 4 and (dialog_id + nonce).isalnum()
    for action in (panel.YES, panel.NO):
        data = panel.callback_data(dialog_id, action, nonce)
        assert len(data.encode()) == 21
        assert panel.parse_callback(data) == panel.Press(dialog_id, action, nonce)


@pytest.mark.parametrize("bad", [None, "", "pnl:", "pnl:" + "A" * 12 + "z" + "B" * 4, "life:n",
                                 "pnl:" + "A" * 11 + "-" + "y" + "B" * 4, "pnl:" + "A" * 12 + "y" + "B" * 5,
                                 "pnl:" + "A" * 12 + "y" + "B" * 4 + "\n"])
def test_callback_garbage(bad):
    assert panel.parse_callback(bad) is None


def test_yes_is_not_first():
    row = panel.keyboard("A" * 12, "BBBB").inline_keyboard
    assert [[b.text for b in r] for r in row] == [[texts.PANEL_BUTTON_CANCEL, texts.PANEL_BUTTON_YES]]


def test_split_target():
    assert panel.split_target("#000042 слово два") == (True, 42, "слово два")
    assert panel.split_target("#42") == (True, 42, "")
    assert panel.split_target(" слово ") == (False, None, "слово")
    assert panel.split_target(None) == (False, None, "")
    assert panel.split_target("#" + "9" * 19 + " x") == (True, None, "x")
    assert panel.split_target("#٤٢") == (True, None, "#٤٢")
    assert panel.split_target("#42слово") == (True, None, "#42слово")
    assert panel.split_target("#") == (True, None, "#")
    assert panel.split_target("# 42") == (True, None, "# 42")


# --- 4. Мастер: срок, чужие, отмена ---

def test_expired_press_times_out():
    db, op = FakeDb(), FakeOp()
    screen = start(db, op)
    db.now += timedelta(minutes=10)
    assert press(db, op, screen) == panel_db.Outcome("dialog_timeout", texts.PANEL_EXPIRED)
    assert db.dialogs == {} and db.decisions() == ["dialog_timeout"] and db.events == []


def test_missing_row_is_dialog_expired_with_service_cmd():
    db, op = FakeDb(), FakeOp()
    out = press(db, op, panel_db.Screen("", "A" * 12, "BBBB", 1))
    assert out.text == texts.PANEL_EXPIRED
    assert [(a["decision"], a["cmd"], a["dialog_id"]) for a in db.audit] == [
        ("dialog_expired", panel_registry.SERVICE_CMD, "A" * 12)]


@pytest.mark.parametrize("kw", [{"actor": HELPER}, {"nonce": "zzzz"}])
def test_foreign_press_changes_nothing(kw):
    db, op = FakeDb(), FakeOp()
    screen = start(db, op)
    before = db.snapshot()
    assert press(db, op, screen, **kw).code == panel_db.NOOP
    assert db.snapshot() == before


@pytest.mark.parametrize("change", [{"schema_version": 2}, {"step": 0}])
def test_other_version_or_step_changes_nothing(change):
    db, op = FakeDb(), FakeOp()
    screen = start(db, op)
    db.dialogs[screen.dialog_id].update(change)
    before = db.snapshot()
    assert press(db, op, screen).code == panel_db.NOOP
    assert db.snapshot() == before


def test_cancel_row_and_audit_together():
    db, op = FakeDb(), FakeOp()
    screen = start(db, op)
    assert press(db, op, screen, panel.NO).text == texts.PANEL_CANCELLED
    assert db.last_tx() == ([panel_store.GET_FOR_UPDATE, panel_store.DELETE, panel_db.AUDIT], "commit")
    assert (db.audit[0]["decision"], db.audit[0]["reason"]) == ("rejected", "cancelled")
    assert db.dialogs == {}


def test_cancel_audit_failure_keeps_row():
    db, op = FakeDb(), FakeOp()
    screen = start(db, op)
    db.fail_on = panel_db.AUDIT
    with pytest.raises(RuntimeError):
        press(db, op, screen, panel.NO)
    assert list(db.dialogs) == [screen.dialog_id] and db.audit == []


# --- 5. Замена мастера ---

@pytest.mark.parametrize(("minutes", "decision"), [(1, "wizard_preempted_by_owner"), (11, "dialog_timeout")])
def test_replace_previous(minutes, decision):
    db, op = FakeDb(), FakeOp()
    first = start(db, op)
    db.now += timedelta(minutes=minutes)
    second = start(db, op)
    assert list(db.dialogs) == [second.dialog_id]
    assert [(a["decision"], a["dialog_id"]) for a in db.audit] == [(decision, first.dialog_id)]
    sqls, end = db.last_tx()
    assert sqls[-3:] == [panel_store.DELETE_ACTIVE, panel_db.AUDIT, panel_store.INSERT] and end == "commit"
    assert second.previous.dialog_id == first.dialog_id


def test_replace_insert_conflict_rolls_back():
    db, op = FakeDb(), FakeOp()
    first = start(db, op)
    db.fail_on = panel_store.INSERT
    with pytest.raises(RuntimeError):
        start(db, op)
    assert list(db.dialogs) == [first.dialog_id] and db.audit == []


@pytest.mark.parametrize(("minutes", "decision"), [(1, "wizard_preempted_by_owner"), (11, "dialog_timeout")])
def test_refusal_removes_previous(minutes, decision):
    db, op = FakeDb(), FakeOp()
    first = start(db, op)
    db.now += timedelta(minutes=minutes)
    screen = start(db, op, "bad")
    assert db.dialogs == {}
    assert [(a["decision"], a["dialog_id"]) for a in db.audit] == [(decision, first.dialog_id), ("rejected", None)]
    assert db.audit[-1]["reason"] == "bad_args"
    assert screen.dialog_id is None and screen.previous.dialog_id == first.dialog_id
    sqls, end = db.last_tx()
    assert sqls[-3:] == [panel_store.DELETE_ACTIVE, panel_db.AUDIT, panel_db.AUDIT] and end == "commit"


def test_preview_refusal_removes_previous():
    db, op = FakeDb(), FakeOp()
    first = start(db, op)
    screen = start(db, op, "deny")
    assert db.dialogs == {}
    assert db.decisions() == ["wizard_preempted_by_owner", "rejected"]
    assert db.audit[-1]["reason"] == "denied_word"
    assert screen.dialog_id is None and screen.previous.dialog_id == first.dialog_id


def test_refusal_audit_failure_keeps_previous():
    db, op = FakeDb(), FakeOp()
    first = start(db, op)
    db.fail_on = panel_db.AUDIT
    with pytest.raises(RuntimeError):
        start(db, op, "bad")
    assert list(db.dialogs) == [first.dialog_id] and db.audit == []


# --- 6. pid NULL ---

def test_null_pid_wizard():
    assert "pid IS NOT DISTINCT FROM %s" in panel_store.DELETE_ACTIVE
    db = FakeDb()
    with_pid, without = FakeOp(), FakeOp(participant=False)
    kept = start(db, with_pid)
    first = start(db, without, short_no=None)
    second = start(db, without, short_no=None)
    assert set(db.dialogs) == {kept.dialog_id, second.dialog_id}
    assert db.audit[0]["dialog_id"] == first.dialog_id and db.audit[0]["pid"] is None
    assert press(db, without, second).code == "executed"
    assert list(db.dialogs) == [kept.dialog_id]
    assert (panel_db.LOCK_CMD, ("unpause_author",)) in db.log


# --- 7. Уборка ---

def test_sweep_only_older_than_hour():
    db, op = FakeDb(), FakeOp()
    old = start(db, op)
    db.now += timedelta(minutes=30)
    young = start(db, FakeOp(participant=False), short_no=None)
    db.now += timedelta(minutes=30, seconds=1)
    tx(db, panel_db.sweep)
    assert list(db.dialogs) == [young.dialog_id]
    assert [(a["decision"], a["dialog_id"], a["pid"], a["actor_id"]) for a in db.audit] == [
        ("dialog_timeout", old.dialog_id, PID, OWNER)]
    assert "FOR UPDATE SKIP LOCKED" in panel_store.ABANDONED


def test_sweep_audit_failure_rolls_back():
    db, op = FakeDb(), FakeOp()
    screen = start(db, op)
    db.now += timedelta(hours=2)
    db.fail_on = panel_db.AUDIT
    with pytest.raises(RuntimeError):
        tx(db, panel_db.sweep)
    assert list(db.dialogs) == [screen.dialog_id]


# --- 8. Исполнение ---

def test_execute_sql_order_and_audit():
    db, op = FakeDb(), FakeOp()
    screen = start(db, op)
    assert press(db, op, screen) == panel_db.Outcome("executed", "Принято.")
    assert db.last_tx() == ([
        panel_store.GET_FOR_UPDATE, life.LOCK, panel_db.ROLE, panel_db.EXECUTED_SEEN, panel_db.LAST_EVENT,
        EXPECTED_SQL, panel_db.AUDIT_EXECUTED, EVENT_SQL, panel_store.DELETE,
    ], "commit")
    row = db.audit[0]
    assert (row["decision"], row["actor_role"], row["pid"], row["dialog_id"]) == (
        "executed", "owner", PID, screen.dialog_id)
    assert row["params"] == {"length": 5}  # сырого ввода нет
    assert row["operation_key"] == panel.operation_key(op, OWNER, PID, screen.dialog_id, {})
    assert len(db.events) == 1 and db.dialogs == {}
    assert "ON CONFLICT (operation_key) WHERE decision = 'executed' DO NOTHING" in panel_db.AUDIT_EXECUTED


def test_second_yes_is_expired_one_event():
    db, op = FakeDb(), FakeOp()
    screen = start(db, op)
    press(db, op, screen)
    assert press(db, op, screen).text == texts.PANEL_EXPIRED
    assert len(db.events) == 1 and db.decisions() == ["executed", "dialog_expired"]


@pytest.mark.parametrize("hidden", [0, 1])
def test_one_shot_repeat_is_already(hidden):
    """hidden = 1: строку executed видно только после конфликта ключа (гонка)."""
    db, op = FakeDb(), FakeOp(one_shot=True)
    press(db, op, start(db, op))
    again = start(db, op)
    db.hide_executed = hidden
    assert press(db, op, again).text == texts.PANEL_ALREADY
    assert len(db.events) == 1 and db.decisions() == ["executed"] and db.dialogs == {}


def test_stale_state_no_event():
    db, op = FakeDb(), FakeOp()
    screen = start(db, op)
    db.state = 2
    assert press(db, op, screen).text == texts.PANEL_STALE
    assert db.events == [] and db.decisions() == ["stale_state_reject"] and db.dialogs == {}


@pytest.mark.parametrize("sql", [life.LOCK, panel_db.AUDIT_EXECUTED, EVENT_SQL, panel_store.DELETE])
def test_failure_on_yes_rolls_back_everything(sql):
    db, op = FakeDb(), FakeOp()
    screen = start(db, op)
    before = db.snapshot()
    db.fail_on = sql
    with pytest.raises(RuntimeError):
        press(db, op, screen)
    assert db.snapshot() == before and db.log[-1] == "rollback" and db.opened == db.closed


@pytest.mark.parametrize(("role", "audited"), [(None, None), ("moderator", None)])
def test_role_lost_before_yes(role, audited):
    db, op = FakeDb(), FakeOp()
    screen = start(db, op)
    db.whitelist.pop(OWNER)
    if role:
        db.whitelist[OWNER] = role
    assert press(db, op, screen) == panel_db.Outcome("role_denied")
    assert [(a["decision"], a["actor_role"]) for a in db.audit] == [("role_denied", audited)]
    assert db.events == [] and db.dialogs == {}


# --- 9. watch_kinds ---

@pytest.mark.parametrize(("kind", "code"), [("fake_done", "stale_state_reject"), ("other", "executed")])
def test_new_event_between_preview_and_yes(kind, code):
    db, op = FakeDb(), FakeOp()
    screen = start(db, op)
    db.events.append((99, PID, kind))
    assert press(db, op, screen).code == code


# --- Отказы и вопрос ---

@pytest.mark.parametrize(("raw", "code"), [("bad", "bad_args"), ("deny", "denied_word")])
def test_operation_refusal(raw, code):
    db = FakeDb()
    screen = start(db, FakeOp(), raw)
    assert screen.dialog_id is None and db.dialogs == {}
    assert [(a["decision"], a["reason"]) for a in db.audit] == [("rejected", code)]


@pytest.mark.parametrize("short_no", [None, 7])
def test_target_required_no_row(short_no):
    db = FakeDb()
    assert start(db, FakeOp(), short_no=short_no) == panel_db.Screen(texts.PANEL_TARGET_REQUIRED)
    assert db.dialogs == {} and db.audit == []


def _answer(db, op, asked, text):
    return tx(db, lambda c: panel_db.answer(c, {op.name: op}, asked, role="owner", text=text))


def _question(db, op):
    screen = start(db, op, "")
    assert screen.step == panel.STEP_QUESTION and screen.text == "Какое слово?"
    return screen, tx(db, lambda c: panel_store.get_for_update(c, screen.dialog_id))


def test_answer_moves_to_preview_without_extending():
    db, op = FakeDb(), FakeOp()
    screen, asked = _question(db, op)
    expires = db.dialogs[screen.dialog_id]["expires_at"]
    db.now += timedelta(minutes=5)
    shown = _answer(db, op, asked, "слово")
    assert shown.step == panel.STEP_PREVIEW and shown.nonce != screen.nonce
    assert db.dialogs[screen.dialog_id]["expires_at"] == expires
    assert _answer(db, op, asked, "ещё") is None  # второй ответ на тот же вопрос
    assert press(db, op, shown).code == "executed"


def test_answer_expired_and_refused():
    db, op = FakeDb(), FakeOp()
    _, asked = _question(db, op)
    assert _answer(db, op, asked, "deny").text == "Нельзя"
    assert db.dialogs == {} and db.audit[-1]["reason"] == "denied_word"
    _, asked = _question(db, op)
    db.now += timedelta(minutes=10)
    assert _answer(db, op, asked, "слово").text == texts.PANEL_EXPIRED
    assert db.dialogs == {} and db.decisions()[-1] == "dialog_timeout"


# --- 11. Регистрация ---

@pytest.mark.parametrize("name", ["refund", "graph", "card", "no_such", "place"])
def test_register_rejects(name):
    with pytest.raises(ValueError):
        panel.register([FakeOp(name)])


def test_register_ok_and_duplicate():
    assert list(panel.register([FakeOp()])) == ["unpause_author"]
    with pytest.raises(ValueError):
        panel.register([FakeOp(), FakeOp()])


# --- 3. Таймаут транзакции и закрытие соединения ---

def test_timeout_covers_connect(monkeypatch):
    monkeypatch.setattr(panel_db, "DB_TIMEOUT", 0.01)

    async def hang(_dsn):
        await asyncio.sleep(5)

    async def nothing(_conn):
        raise AssertionError("не должно выполниться")

    with pytest.raises(asyncio.TimeoutError):
        asyncio.run(panel_db.run(hang, DSN, nothing))


def test_close_failure_after_commit_keeps_result(caplog):
    db, op = FakeDb(), FakeOp()
    db.close_error = OSError("close secret-detail")
    with caplog.at_level(logging.WARNING, logger=panel_db.logger.name):
        screen = start(db, op)
    assert screen.dialog_id is not None and list(db.dialogs) == [screen.dialog_id]
    assert db.log[-1] == "commit" and db.opened == db.closed == 1
    assert [r.getMessage() for r in caplog.records] == ["panel: соединение не закрыто (OSError)"]


def test_close_hang_keeps_result(monkeypatch):
    monkeypatch.setattr(panel_db, "DB_TIMEOUT", 0.01)
    db, op = FakeDb(), FakeOp()
    db.close_hang = True
    screen = start(db, op)
    assert screen.dialog_id is not None and list(db.dialogs) == [screen.dialog_id]
    assert db.log[-1] == "commit" and db.opened == db.closed == 1


def test_fn_error_wins_over_close_failure():
    db = FakeDb()
    db.close_error = OSError("close secret-detail")

    async def broken(_conn):
        raise RuntimeError("fn failed")

    with pytest.raises(RuntimeError, match="fn failed"):
        tx(db, broken)
    assert db.log[-1] == "rollback" and db.opened == db.closed == 1


def test_timeout_inside_fn_closes_connection(monkeypatch):
    monkeypatch.setattr(panel_db, "DB_TIMEOUT", 0.01)
    db = FakeDb()

    async def slow(_conn):
        await asyncio.sleep(5)

    with pytest.raises(asyncio.TimeoutError):
        tx(db, slow)
    assert db.log[-1] == "rollback" and db.opened == db.closed == 1
