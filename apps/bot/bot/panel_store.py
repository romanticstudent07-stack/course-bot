"""apps/bot/bot/panel_store.py — SQL таблицы panel_dialogs (миграция 0025, panel-core-bot).

Функции получают открытое соединение и сами транзакций не открывают и commit не делают:
строка мастера и аудит меняются одной транзакцией вызывающего (bot/panel_db.py).
Время — now() базы. Срок мастера — 10 минут от создания, ответ на вопрос его не продлевает.
params = {chat_id, message_id, args}; args — параметры операции.
Только параметры %s. Права app_bot: SELECT, INSERT, UPDATE, DELETE.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from psycopg.types.json import Jsonb

from bot import panel

_COLUMNS = (
    "dialog_id, actor_id, cmd, pid, step, params, schema_version, expected_state, nonce, "
    "expires_at <= now()"
)
GET_FOR_UPDATE = f"SELECT {_COLUMNS} FROM panel_dialogs WHERE dialog_id = %s FOR UPDATE"
FIND_QUESTION = (
    f"SELECT {_COLUMNS} FROM panel_dialogs WHERE actor_id = %s AND step = 0 "
    "AND params->>'chat_id' = %s AND params->>'message_id' = %s"
)
ABANDONED = (
    f"SELECT {_COLUMNS} FROM panel_dialogs "
    "WHERE expires_at < now() - interval '50 minutes' FOR UPDATE SKIP LOCKED"
)
DELETE_ACTIVE = (
    "DELETE FROM panel_dialogs WHERE actor_id = %s AND cmd = %s "
    f"AND pid IS NOT DISTINCT FROM %s::uuid RETURNING {_COLUMNS}"
)
DELETE = "DELETE FROM panel_dialogs WHERE dialog_id = %s"
INSERT = (
    "INSERT INTO panel_dialogs (dialog_id, actor_id, cmd, pid, step, params, schema_version, "
    "expected_state, nonce, expires_at) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, now() + interval '10 minutes')"
)
UPDATE_STEP = (
    "UPDATE panel_dialogs SET step = %s, params = %s, expected_state = %s, nonce = %s "
    "WHERE dialog_id = %s"
)
SET_MESSAGE = (
    "UPDATE panel_dialogs SET params = jsonb_set(params, '{message_id}', to_jsonb(%s::bigint)) "
    "WHERE dialog_id = %s"
)


@dataclass(frozen=True)
class Dialog:
    dialog_id: str
    actor_id: int
    cmd: str
    pid: Any            # uuid.UUID | None
    step: int
    params: dict
    schema_version: int
    expected_state: dict
    nonce: str
    expired: bool

    @property
    def chat_id(self) -> int | None:
        return self.params.get("chat_id")

    @property
    def message_id(self) -> int | None:
        return self.params.get("message_id")

    @property
    def args(self) -> dict:
        return dict(self.params.get("args") or {})


def _dialog(row) -> Dialog | None:
    return None if row is None else Dialog(*row)


def _params(chat_id: int, args: dict) -> Jsonb:
    # message_id появится после отправки сообщения (set_message).
    return Jsonb({"chat_id": chat_id, "message_id": None, "args": args})


async def get_for_update(conn, dialog_id: str) -> Dialog | None:
    cur = await conn.execute(GET_FOR_UPDATE, (dialog_id,))
    return _dialog(await cur.fetchone())


async def find_question(conn, actor_id: int, chat_id: int, message_id: int) -> Dialog | None:
    """Мастер, который ждёт ответа именно на это сообщение от этого человека."""
    cur = await conn.execute(FIND_QUESTION, (actor_id, str(chat_id), str(message_id)))
    return _dialog(await cur.fetchone())


async def abandoned(conn) -> list[Dialog]:
    """Брошенные мастера: старше 60 минут. Занятые другим входом пропускаются."""
    cur = await conn.execute(ABANDONED)
    return [Dialog(*row) for row in await cur.fetchall()]


async def delete_active(conn, actor_id: int, cmd: str, pid) -> Dialog | None:
    """Удалить прежний мастер тройки (actor_id, cmd, pid) и вернуть его."""
    cur = await conn.execute(DELETE_ACTIVE, (actor_id, cmd, pid))
    return _dialog(await cur.fetchone())


async def delete(conn, dialog_id: str) -> None:
    await conn.execute(DELETE, (dialog_id,))


async def insert(conn, *, dialog_id: str, actor_id: int, cmd: str, pid, step: int, chat_id: int,
                 args: dict, expected_state: dict, nonce: str) -> None:
    await conn.execute(INSERT, (dialog_id, actor_id, cmd, pid, step, _params(chat_id, args),
                                panel.SCHEMA_VERSION, Jsonb(expected_state), nonce))


async def update_step(conn, *, dialog_id: str, step: int, chat_id: int, args: dict,
                      expected_state: dict, nonce: str) -> None:
    await conn.execute(UPDATE_STEP, (step, _params(chat_id, args), Jsonb(expected_state), nonce, dialog_id))


async def set_message(conn, dialog_id: str, message_id: int) -> None:
    await conn.execute(SET_MESSAGE, (message_id, dialog_id))
