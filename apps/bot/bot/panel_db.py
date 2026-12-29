"""apps/bot/bot/panel_db.py — whitelist, аудит и транзакции ядра Панели (panel-core-bot).

run() — одна транзакция на своём соединении; транзакция вместе с подключением — не дольше DB_TIMEOUT
секунд (17-99 db_timeout_s); закрытие — отдельно, тоже не дольше DB_TIMEOUT, его сбой итог не меняет.
Остальные функции получают соединение внутри неё. В Telegram отсюда не ходим.

Порядок блокировок всегда один: строка мастера, потом advisory-замок (participant:pid или panel:cmd).
executed значит «событие записано»: состояние позже меняет проектор и может событие пропустить.
Ошибка на любом шаге → исключение → откат всей транзакции, строка мастера остаётся.

Права app_bot (0025, 0020): SELECT panel_whitelist; INSERT 11 колонок panel_audit и
SELECT (id, operation_key, decision, params, created_at); panel_dialogs — всё; participant_events —
SELECT (id, pid, kind). Только параметры %s. В params и reason нет ПДн и сырого ввода.
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from psycopg.types.json import Jsonb

from bot import life, panel, panel_registry, panel_store, texts
from bot.panel_store import Dialog

logger = logging.getLogger(__name__)

DB_TIMEOUT = 3

# --- SQL ---
ROLE = "SELECT role FROM panel_whitelist WHERE tg_user_id = %s"
_INSERT = (
    "INSERT INTO panel_audit (actor_id, actor_role, cmd, pid, params, dialog_id, decision, reason, "
    "operation_key, schema_version, compensates) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
)
AUDIT = _INSERT
AUDIT_EXECUTED = (
    _INSERT + " ON CONFLICT (operation_key) WHERE decision = 'executed' DO NOTHING RETURNING id"
)
IGNORED_SEEN = "SELECT 1 FROM panel_audit WHERE operation_key = %s AND decision = 'ignored'"
EXECUTED_SEEN = (
    "SELECT id, params, created_at FROM panel_audit WHERE operation_key = %s AND decision = 'executed'"
)
LOCK_CMD = "SELECT pg_advisory_xact_lock(hashtext('panel:' || %s))"
LAST_EVENT = "SELECT max(id) FROM participant_events WHERE pid = %s AND kind = ANY(%s)"

# --- decision (CHECK 0025) ---
EXECUTED = "executed"
REJECTED = "rejected"
IGNORED = "ignored"
STALE = "stale_state_reject"
TIMEOUT = "dialog_timeout"
PLACE = "place_attempted"
ROLE_DENIED = "role_denied"
PREEMPTED = "wizard_preempted_by_owner"
EXPIRED = "dialog_expired"
NOT_READY = "stub_not_ready"

# --- исходы нажатия, которых нет среди decision ---
NOOP = "noop"
ALREADY = "already"

REASON_CANCELLED = "cancelled"
REASON_BUTTON_ONLY = "button_only"


@dataclass(frozen=True)
class Outcome:
    """Итог нажатия кнопки."""

    code: str
    text: str | None = None


@dataclass(frozen=True)
class Screen:
    """Что показать. dialog_id пуст — мастера нет, это просто ответ.

    previous может быть заполнен и при пустом dialog_id (отказ операции при живом прежнем мастере):
    обработчик снимет кнопки прежнего сообщения.
    """

    text: str
    dialog_id: str | None = None
    nonce: str | None = None
    step: int | None = None
    previous: Dialog | None = None   # удалённый прежний мастер тройки: снять его кнопки


async def _disconnect(conn) -> None:
    """Закрыть соединение не дольше DB_TIMEOUT. Сбой наружу не выходит; в лог — только имя класса."""
    try:
        await asyncio.wait_for(conn.close(), DB_TIMEOUT)
    except Exception as exc:
        logger.warning("panel: соединение не закрыто (%s)", type(exc).__name__)


async def run(connect, dsn: str, fn):
    """fn(conn) в одной транзакции на новом соединении.

    Транзакция вместе с подключением — не дольше DB_TIMEOUT: таймаут → TimeoutError и откат.
    Закрытие — отдельно, тоже не дольше DB_TIMEOUT, его сбой итог не меняет:
    итог fn или исходное исключение сохраняются.
    """
    conn = None

    async def work():
        nonlocal conn
        conn = await connect(dsn)
        async with conn.transaction():
            return await fn(conn)

    try:
        return await asyncio.wait_for(work(), DB_TIMEOUT)
    finally:
        if conn is not None:  # подключение не состоялось — закрывать нечего
            await _disconnect(conn)


def _values(decision: str, actor_id: int, role: str | None, cmd: str, pid, dialog_id: str | None,
            reason: str | None, key: str | None, params: dict | None) -> tuple:
    # CHECK 0025: actor_role — NULL или 'owner'.
    actor_role = role if role == panel.OWNER else None
    return (actor_id, actor_role, cmd, pid, Jsonb(params or {}), dialog_id, decision, reason, key,
            panel.SCHEMA_VERSION, None)


async def audit(conn, decision: str, *, actor_id: int, role: str | None, cmd: str, pid=None,
                dialog_id: str | None = None, reason: str | None = None, key: str | None = None) -> None:
    await conn.execute(AUDIT, _values(decision, actor_id, role, cmd, pid, dialog_id, reason, key, None))


async def _close(conn, dialog: Dialog, decision: str, role: str | None, reason: str | None = None) -> None:
    """Удалить строку мастера и записать, почему: всегда вместе."""
    await panel_store.delete(conn, dialog.dialog_id)
    await audit(conn, decision, actor_id=dialog.actor_id, role=role, cmd=dialog.cmd, pid=dialog.pid,
                dialog_id=dialog.dialog_id, reason=reason)


async def read_role(conn, actor_id: int) -> str | None:
    cur = await conn.execute(ROLE, (actor_id,))
    row = await cur.fetchone()
    return None if row is None else row[0]


# --- Вход ---

async def sweep(conn) -> None:
    """Уборка брошенных мастеров. Роль их владельца здесь не читаем → actor_role NULL."""
    for dialog in await panel_store.abandoned(conn):
        await _close(conn, dialog, TIMEOUT, None)


async def authorize(conn, actor_id: int, cmd: str, roles: tuple[str, ...], now: datetime) -> str | None:
    """Роль, если человеку можно; иначе None, отказ уже в аудите."""
    role = await read_role(conn, actor_id)
    if role is None:
        key = panel.ignored_key(actor_id, cmd, now)
        cur = await conn.execute(IGNORED_SEEN, (key,))
        if await cur.fetchone() is None:
            await audit(conn, IGNORED, actor_id=actor_id, role=None, cmd=cmd, key=key)
        return None
    if role not in roles:
        await audit(conn, ROLE_DENIED, actor_id=actor_id, role=role, cmd=cmd)
        return None
    return role


# --- Мастер ---

async def _snapshot(conn, operation: panel.Operation, pid, args: dict) -> dict:
    """Состояние для сверки. Номер события читается первым: событие, пришедшее позже, даст stale."""
    last_event_id = None
    if pid is not None and operation.watch_kinds:
        cur = await conn.execute(LAST_EVENT, (pid, list(operation.watch_kinds)))
        row = await cur.fetchone()
        last_event_id = None if row is None else row[0]
    expected = await operation.expected(conn, pid, args)
    return panel.normalize({"expected": expected, "last_event_id": last_event_id})


async def _next(conn, operation: panel.Operation, pid, args: dict) -> tuple[int, str, dict] | panel.Refusal:
    """Следующий экран: (шаг, текст, expected_state) или отказ операции."""
    question = operation.ask(args)
    if question is not None:
        return panel.STEP_QUESTION, question.text, {}
    expected_state = await _snapshot(conn, operation, pid, args)
    preview = await operation.preview(conn, pid, args)
    if isinstance(preview, panel.Refusal):
        return preview
    return panel.STEP_PREVIEW, preview.text, expected_state


async def start(conn, operation: panel.Operation, *, actor_id: int, role: str, chat_id: int,
                short_no: int | None, raw_args: str) -> Screen:
    """Команда → новый мастер или отказ операции.

    Прежний мастер тройки (actor_id, cmd, pid) удаляется в этой же транзакции всегда, и при отказе тоже.
    Участник не найден → PANEL_TARGET_REQUIRED: тройка неизвестна, удалять нечего.
    """
    cmd, pid = operation.name, None
    if operation.participant:
        found = None
        if short_no is not None:
            cur = await conn.execute(life.FIND, (short_no,))
            found = await cur.fetchone()
        if found is None:
            return Screen(texts.PANEL_TARGET_REQUIRED)
        pid = found[0]
    args = operation.parse(raw_args)
    result = args if isinstance(args, panel.Refusal) else await _next(conn, operation, pid, args)
    previous = await panel_store.delete_active(conn, actor_id, cmd, pid)
    if previous is not None:
        await audit(conn, TIMEOUT if previous.expired else PREEMPTED, actor_id=actor_id, role=role, cmd=cmd,
                    pid=pid, dialog_id=previous.dialog_id)
    if isinstance(result, panel.Refusal):
        await audit(conn, REJECTED, actor_id=actor_id, role=role, cmd=cmd, pid=pid, reason=result.code)
        return Screen(result.text, previous=previous)
    step, text, expected_state = result
    dialog_id, nonce = panel.new_dialog_id(), panel.new_nonce()
    await panel_store.insert(conn, dialog_id=dialog_id, actor_id=actor_id, cmd=cmd, pid=pid, step=step,
                             chat_id=chat_id, args=args, expected_state=expected_state, nonce=nonce)
    return Screen(text, dialog_id, nonce, step, previous)


async def answer(conn, operations: Mapping[str, panel.Operation], asked: Dialog, *, role: str,
                 text: str) -> Screen | None:
    """Ответ на вопрос мастера. None — вопрос уже закрыт другим ответом, молчим."""
    dialog = await panel_store.get_for_update(conn, asked.dialog_id)
    if dialog is None:
        await audit(conn, EXPIRED, actor_id=asked.actor_id, role=role, cmd=panel_registry.SERVICE_CMD,
                    dialog_id=asked.dialog_id)
        return Screen(texts.PANEL_EXPIRED)
    if (dialog.step != panel.STEP_QUESTION or dialog.nonce != asked.nonce
            or dialog.schema_version != panel.SCHEMA_VERSION):
        return None
    if dialog.expired:
        await _close(conn, dialog, TIMEOUT, role)
        return Screen(texts.PANEL_EXPIRED)
    operation, args = operations[dialog.cmd], dialog.args
    question = operation.ask(args)
    if question is not None:
        args[question.param] = text
    result = await _next(conn, operation, dialog.pid, args)
    if isinstance(result, panel.Refusal):
        await _close(conn, dialog, REJECTED, role, result.code)
        return Screen(result.text)
    step, screen_text, expected_state = result
    nonce = panel.new_nonce()
    await panel_store.update_step(conn, dialog_id=dialog.dialog_id, step=step, chat_id=dialog.chat_id,
                                  args=args, expected_state=expected_state, nonce=nonce)
    return Screen(screen_text, dialog.dialog_id, nonce, step)


# --- Кнопка ---

async def press(conn, operations: Mapping[str, panel.Operation], pressed: panel.Press, *, actor_id: int,
                role: str) -> Outcome:
    """Нажатие: проверки и исполнение в одной транзакции (карточка §7.4)."""
    dialog = await panel_store.get_for_update(conn, pressed.dialog_id)
    if dialog is None:
        await audit(conn, EXPIRED, actor_id=actor_id, role=role, cmd=panel_registry.SERVICE_CMD,
                    dialog_id=pressed.dialog_id)
        return Outcome(EXPIRED, texts.PANEL_EXPIRED)
    if (dialog.actor_id != actor_id or dialog.nonce != pressed.nonce
            or dialog.schema_version != panel.SCHEMA_VERSION or dialog.step != panel.STEP_PREVIEW):
        return Outcome(NOOP)
    if dialog.expired:
        await _close(conn, dialog, TIMEOUT, role)
        return Outcome(TIMEOUT, texts.PANEL_EXPIRED)
    if pressed.action == panel.NO:
        await _close(conn, dialog, REJECTED, role, REASON_CANCELLED)
        return Outcome(REJECTED, texts.PANEL_CANCELLED)
    operation = operations.get(dialog.cmd)
    if operation is None:  # мастер от прошлой версии бота: исполнять нечем
        return Outcome(NOOP)
    return await _execute(conn, operation, dialog)


async def _execute(conn, operation: panel.Operation, dialog: Dialog) -> Outcome:
    """«Да» (карточка §7.5). Порядок шагов не менять."""
    pid, args = dialog.pid, dialog.args
    if pid is not None:
        await conn.execute(life.LOCK, (str(pid),))
    else:
        await conn.execute(LOCK_CMD, (dialog.cmd,))
    role = await read_role(conn, dialog.actor_id)
    if role not in panel_registry.COMMANDS[dialog.cmd].roles:
        await _close(conn, dialog, ROLE_DENIED, role)
        return Outcome(ROLE_DENIED)
    key = panel.operation_key(operation, dialog.actor_id, pid, dialog.dialog_id, args)
    if await _already(conn, key):
        await panel_store.delete(conn, dialog.dialog_id)
        return Outcome(ALREADY, texts.PANEL_ALREADY)
    if await _snapshot(conn, operation, pid, args) != dialog.expected_state:
        await _close(conn, dialog, STALE, role)
        return Outcome(STALE, texts.PANEL_STALE)
    text = operation.result_text(args)  # до записи: ошибка здесь тоже откатывает всё
    cur = await conn.execute(AUDIT_EXECUTED, _values(EXECUTED, dialog.actor_id, role, dialog.cmd, pid,
                                                     dialog.dialog_id, None, key,
                                                     operation.audit_params(args)))
    if await cur.fetchone() is None:  # ключ занял параллельный «Да»
        if not await _already(conn, key):
            raise RuntimeError("panel: ключ занят, но строки executed нет")
        await panel_store.delete(conn, dialog.dialog_id)
        return Outcome(ALREADY, texts.PANEL_ALREADY)
    await operation.write_event(conn, pid, args)
    await panel_store.delete(conn, dialog.dialog_id)
    return Outcome(EXECUTED, text)


async def _already(conn, key: str) -> bool:
    cur = await conn.execute(EXECUTED_SEEN, (key,))
    return await cur.fetchone() is not None
