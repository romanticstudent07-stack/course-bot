"""apps/bot/bot/panel.py — ядро Панели Автора: типы, ключи, callback_data, клавиатура (panel-core-bot).

Здесь нет сети и БД. SQL мастера — bot/panel_store.py, SQL аудита и транзакции — bot/panel_db.py,
роутер — bot/panel_handlers.py.

Операция (Operation) — то, что даёт карточка команды. Ядро ведёт её по шагам:
разбор → вопрос (если не хватает параметра) → предпросмотр → «Да» → событие и аудит одной транзакцией.
Предпросмотр проходит каждая операция, какой бы confirm ни стоял в реестре; confirm = phrase
и privacy_view = True ядро не умеет — такая регистрация падает при запуске.

Ключи (17-99 idempotency; В4 — бессрочные):
    обычная:  "p1:" + sha256([actor_id, cmd, pid или "", dialog_id])
    one_shot: "p1:" + sha256([actor_id, cmd, resource_id])
    ignored:  "ign:" + sha256([actor_id, cmd, час UTC])
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import string
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Protocol

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot import panel_registry, texts

CALLBACK_PREFIX = "pnl:"
PLACE_PREFIX = "place_"
YES, NO = "y", "n"
DIALOG_ID_LEN = 12
NONCE_LEN = 4
SCHEMA_VERSION = 1
STEP_QUESTION, STEP_PREVIEW = 0, 1
OWNER = "owner"
BIGINT_MAX = 9223372036854775807

_BASE62 = string.digits + string.ascii_uppercase + string.ascii_lowercase
_CALLBACK_RE = re.compile(
    rf"{CALLBACK_PREFIX}([0-9A-Za-z]{{{DIALOG_ID_LEN}}})([{YES}{NO}])([0-9A-Za-z]{{{NONCE_LEN}}})"
)
_TARGET_RE = re.compile(r"#(\d+)(?:\s+(.*))?", re.ASCII | re.DOTALL)


# --- Типы операции ---

@dataclass(frozen=True)
class Refusal:
    """Отказ операции. code идёт в аудит (reason), text — человеку. Сырой ввод в code не класть."""

    code: str
    text: str


@dataclass(frozen=True)
class Ask:
    """Не хватает параметра: ответ человека станет params[param]."""

    param: str
    text: str


@dataclass(frozen=True)
class Preview:
    text: str


class Operation(Protocol):
    name: str                      # есть в panel_registry.COMMANDS
    participant: bool              # нужна ли цель-участник
    one_shot: bool
    watch_kinds: tuple[str, ...]   # виды событий, меняющих то же состояние

    def parse(self, args: str) -> dict | Refusal: ...
    def ask(self, params: dict) -> Ask | None: ...
    async def preview(self, conn, pid, params: dict) -> Preview | Refusal: ...
    async def expected(self, conn, pid, params: dict) -> dict: ...
    def resource_id(self, pid, params: dict) -> str: ...   # только для one_shot
    def audit_params(self, params: dict) -> dict: ...      # без ПДн и сырого ввода
    async def write_event(self, conn, pid, params: dict) -> None: ...
    def result_text(self, params: dict) -> str: ...


def register(operations: Iterable[Operation]) -> Mapping[str, Operation]:
    """Операции по имени команды. Ошибка состава → ValueError при запуске."""
    result: dict[str, Operation] = {}
    for operation in operations:
        command = panel_registry.get(operation.name)
        if command is None:
            raise ValueError(f"Панель: команды {operation.name} нет в реестре")
        if command.confirm == panel_registry.CONFIRM_PHRASE:
            raise ValueError(f"Панель: {operation.name} — ввод фразы не поддержан")
        if command.privacy_view:
            raise ValueError(f"Панель: {operation.name} — приватный журнал не сделан")
        if operation.name in result:
            raise ValueError(f"Панель: {operation.name} зарегистрирована дважды")
        result[operation.name] = operation
    return result


# --- Ключи ---

def _digest(parts: list) -> str:
    raw = json.dumps(parts, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def operation_key(operation: Operation, actor_id: int, pid, dialog_id: str, params: dict) -> str:
    """Ключ повтора; единственное место, где он считается."""
    if operation.one_shot:
        return "p1:" + _digest([actor_id, operation.name, operation.resource_id(pid, params)])
    return "p1:" + _digest([actor_id, operation.name, "" if pid is None else str(pid), dialog_id])


def ignored_key(actor_id: int, cmd: str, now: datetime) -> str:
    """Ключ «не чаще раза в календарный час UTC»; now — с поясом."""
    return "ign:" + _digest([actor_id, cmd, now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H")])


def normalize(value: Any) -> Any:
    """Как значение вернётся из jsonb: иначе кортеж и список дали бы ложное «данные изменились»."""
    return json.loads(json.dumps(value))


# --- Мастер: идентификаторы, кнопки, цель ---

def _token(length: int) -> str:
    return "".join(secrets.choice(_BASE62) for _ in range(length))


def new_dialog_id() -> str:
    return _token(DIALOG_ID_LEN)


def new_nonce() -> str:
    return _token(NONCE_LEN)


@dataclass(frozen=True)
class Press:
    dialog_id: str
    action: str   # YES | NO
    nonce: str


def callback_data(dialog_id: str, action: str, nonce: str) -> str:
    return f"{CALLBACK_PREFIX}{dialog_id}{action}{nonce}"


def parse_callback(data: str | None) -> Press | None:
    m = _CALLBACK_RE.fullmatch(data or "")
    return None if m is None else Press(*m.groups())


def keyboard(dialog_id: str, nonce: str) -> InlineKeyboardMarkup:
    """[Отмена] [Да]: «Да» не первая (17-99 two_step_confirm)."""
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=texts.PANEL_BUTTON_CANCEL, callback_data=callback_data(dialog_id, NO, nonce)),
        InlineKeyboardButton(text=texts.PANEL_BUTTON_YES, callback_data=callback_data(dialog_id, YES, nonce)),
    ]])


def split_target(args: str | None) -> tuple[bool, int | None, str]:
    """Цель команды: (цель указана, N, прочий текст).

    «#N остальное» → (True, N, остальное); без «#» в начале → (False, None, args).
    N больше bigint → (True, None, остальное). Начинается с «#», но не по форме («#42слово», «#», «# 42»)
    → (True, None, args): цель указана, но не распознана — участника из reply брать нельзя.
    """
    text = (args or "").strip()
    m = _TARGET_RE.fullmatch(text)
    if m is None:
        return text.startswith("#"), None, text
    digits, rest = m.group(1), m.group(2) or ""
    if len(digits) > 19 or int(digits) > BIGINT_MAX:
        return True, None, rest
    return True, int(digits), rest
