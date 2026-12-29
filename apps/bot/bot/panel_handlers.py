"""apps/bot/bot/panel_handlers.py — роутер ядра Панели (panel-core-bot).

Берёт только чат WORK_GROUP_ID (тема любая): команды STUB из panel_registry, зарегистрированные
операции, /place, callback «pnl:…» и «place_…», ответы на вопрос мастера. Команды LEGACY без операции,
/start, /help, /support не трогает. Подключается в bot/app.py последним, только при PANEL_ENABLED=true.

Вход: уборка брошенных мастеров → whitelist из БД → роль → команда. Нет в whitelist или роль не та →
молчание (на кнопку — пустой ответ) и аудит. БД недоступна или дольше 3 с → PANEL_TRY_LATER,
ничего не выполнено. Ответ человека, для которого мастера нет или БД не ответила, ядро не берёт —
сообщение идёт дальше.
Порядок с Telegram: транзакция → отправка → message_id в строку мастера. Ошибка Telegram ни на что
не влияет. Логи: только коды и имена классов, без ID, pid, params и текста причины.
"""
from __future__ import annotations

import logging
from collections.abc import Iterable
from datetime import datetime, timezone

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from bot import access, card, panel, panel_db, panel_registry, panel_store, texts
from bot.config import BotConfig

logger = logging.getLogger(__name__)

PLACE_CMD = "place"
LEGAL_CMD = "legal"  # только кнопкой (17-06 NR-17.10)
SERVICE_ROLES = (panel.OWNER,)

# Рабочие операции; каждую добавляет карточка её команды.
OPERATIONS: tuple[panel.Operation, ...] = ()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def build_panel_router(config: BotConfig, connect=None,
                       operations: Iterable[panel.Operation] = OPERATIONS) -> Router:
    """connect(dsn) → psycopg.AsyncConnection; подменяется в тестах. Неверная операция → ValueError."""
    router = Router(name="panel")
    connect = connect or access.connect
    registered = panel.register(operations)
    names = [name for name, command in panel_registry.COMMANDS.items()
             if command.status == panel_registry.STUB or name in registered]

    async def _tx(fn):
        return await panel_db.run(connect, config.database_url, fn)

    async def _enter(actor_id: int, cmd: str, roles: tuple[str, ...]) -> str | None:
        """Роль или None (отказ уже в аудите)."""
        await _tx(panel_db.sweep)
        role = await _tx(lambda c: panel_db.authorize(c, actor_id, cmd, roles, _utcnow()))
        if role is None:
            logger.info("panel: вход закрыт")
        return role

    # --- Telegram: ошибка — только WARNING ---

    async def _reply(message: Message, text: str, reply_markup=None) -> Message | None:
        try:
            return await message.reply(text, reply_markup=reply_markup)
        except Exception as exc:  # noqa: BLE001
            logger.warning("panel: ответ не отправлен (%s)", type(exc).__name__)
            return None

    async def _answer(callback: CallbackQuery, text: str | None = None) -> None:
        try:
            await callback.answer(text)
        except Exception as exc:  # noqa: BLE001
            logger.warning("panel: answerCallbackQuery (%s)", type(exc).__name__)

    async def _strip(bot, chat_id: int, message_id: int) -> None:
        try:
            await bot.edit_message_reply_markup(chat_id=chat_id, message_id=message_id, reply_markup=None)
        except Exception as exc:  # noqa: BLE001
            logger.warning("panel: кнопки не сняты (%s)", type(exc).__name__)

    async def _finish(callback: CallbackQuery, text: str) -> None:
        msg = callback.message
        try:
            await callback.bot.edit_message_text(chat_id=msg.chat.id, message_id=msg.message_id, text=text,
                                                 reply_markup=None)
        except Exception as exc:  # noqa: BLE001
            logger.warning("panel: итог не показан (%s)", type(exc).__name__)

    async def _show(message: Message, screen: panel_db.Screen) -> None:
        """Отправить экран, привязать его к строке мастера, снять кнопки вытесненного мастера."""
        is_preview = screen.step == panel.STEP_PREVIEW
        sent = await _reply(message, screen.text,
                            panel.keyboard(screen.dialog_id, screen.nonce) if is_preview else None)
        if screen.dialog_id is not None and sent is not None:
            try:
                await _tx(lambda c: panel_store.set_message(c, screen.dialog_id, sent.message_id))
            except Exception as exc:  # noqa: BLE001
                logger.error("panel: сообщение не привязано (%s)", type(exc).__name__)
                if not is_preview:  # без привязки ответ на вопрос не найти
                    await _reply(message, texts.PANEL_TRY_LATER)
        previous = screen.previous
        if previous is not None and previous.step == panel.STEP_PREVIEW and previous.message_id is not None:
            await _strip(message.bot, previous.chat_id, previous.message_id)

    def _target(message: Message, args: str | None) -> tuple[int | None, str]:
        """(short_no или None, остальные аргументы): «#N», иначе reply на пост бота (как у /life)."""
        given, short_no, rest = panel.split_target(args)
        if given:
            return short_no, rest
        reply = message.reply_to_message
        # В теме форума каждое сообщение формально — reply на её первое сообщение (id = thread_id).
        if reply is None or reply.message_id == message.message_thread_id:
            return None, rest
        if reply.from_user is None or reply.from_user.id != message.bot.id:
            return None, rest
        return card.number_from_reply(reply), rest

    # --- Команды ---

    async def _command(message: Message, command: CommandObject) -> None:
        cmd, actor_id = command.command, message.from_user.id
        roles = SERVICE_ROLES if cmd == PLACE_CMD else panel_registry.COMMANDS[cmd].roles
        role = await _enter(actor_id, cmd, roles)
        if role is None:
            return
        operation = registered.get(cmd)
        if operation is not None:
            short_no, raw_args = _target(message, command.args) if operation.participant else (
                None, (command.args or "").strip())
            screen = await _tx(lambda c: panel_db.start(
                c, operation, actor_id=actor_id, role=role, chat_id=message.chat.id, short_no=short_no,
                raw_args=raw_args))
            await _show(message, screen)
            return
        if cmd == PLACE_CMD:
            decision, reason, text = panel_db.PLACE, None, texts.PANEL_PLACE_REMOVED
        elif cmd == LEGAL_CMD:
            decision, reason, text = panel_db.REJECTED, panel_db.REASON_BUTTON_ONLY, None
        else:
            decision, reason, text = panel_db.NOT_READY, None, texts.PANEL_NOT_READY
        await _tx(lambda c: panel_db.audit(c, decision, actor_id=actor_id, role=role, cmd=cmd, reason=reason))
        logger.info("panel: команда (%s)", decision)
        if text is not None:
            await _reply(message, text)

    @router.message(F.chat.id == config.work_group_id, F.from_user, Command(*names, PLACE_CMD))
    async def on_command(message: Message, command: CommandObject) -> None:
        try:
            await _command(message, command)
        except Exception as exc:  # noqa: BLE001
            logger.error("panel: команда не выполнена (%s)", type(exc).__name__)
            await _reply(message, texts.PANEL_TRY_LATER)

    # --- Ответ на вопрос мастера ---

    async def _asked(message: Message) -> dict | bool:
        """Фильтр: это reply на вопрос мастера от того, кому он задан."""
        reply = message.reply_to_message
        if (not registered or reply is None or reply.from_user is None
                or reply.from_user.id != message.bot.id or message.text.startswith("/")):
            return False
        try:
            dialog = await _tx(lambda c: panel_store.find_question(
                c, message.from_user.id, message.chat.id, reply.message_id))
        except Exception as exc:  # noqa: BLE001
            logger.error("panel: мастер не прочитан (%s)", type(exc).__name__)
            return False
        if dialog is None or dialog.cmd not in registered:
            return False
        return {"asked": dialog}

    @router.message(F.chat.id == config.work_group_id, F.from_user, F.text, _asked)
    async def on_answer(message: Message, asked: panel_store.Dialog) -> None:
        try:
            role = await _enter(asked.actor_id, asked.cmd, panel_registry.COMMANDS[asked.cmd].roles)
            if role is None:
                return
            screen = await _tx(lambda c: panel_db.answer(c, registered, asked, role=role, text=message.text))
            if screen is not None:
                await _show(message, screen)
        except Exception as exc:  # noqa: BLE001
            logger.error("panel: ответ не принят (%s)", type(exc).__name__)
            await _reply(message, texts.PANEL_TRY_LATER)

    # --- Кнопки ---

    async def _button(callback: CallbackQuery) -> None:
        actor_id, msg = callback.from_user.id, callback.message
        is_place = callback.data.startswith(panel.PLACE_PREFIX)
        cmd = PLACE_CMD if is_place else panel_registry.SERVICE_CMD
        role = await _enter(actor_id, cmd, SERVICE_ROLES)
        if role is None:
            await _answer(callback)
            return
        if is_place:
            await _tx(lambda c: panel_db.audit(c, panel_db.PLACE, actor_id=actor_id, role=role, cmd=cmd))
            await _answer(callback, texts.PANEL_PLACE_REMOVED)
            return
        pressed = panel.parse_callback(callback.data)
        if pressed is None:
            await _answer(callback)
            return
        outcome = await _tx(lambda c: panel_db.press(c, registered, pressed, actor_id=actor_id, role=role))
        logger.info("panel: кнопка (%s)", outcome.code)
        if outcome.code == panel_db.EXPIRED:
            # Строки уже нет: возможно, это второе нажатие и в сообщении стоит итог — текст не трогаем.
            await _answer(callback, outcome.text)
            await _strip(callback.bot, msg.chat.id, msg.message_id)
            return
        if outcome.text is not None:
            await _finish(callback, outcome.text)
        await _answer(callback)

    @router.callback_query(
        F.message.chat.id == config.work_group_id,
        F.data.startswith(panel.CALLBACK_PREFIX) | F.data.startswith(panel.PLACE_PREFIX),
    )
    async def on_button(callback: CallbackQuery) -> None:
        try:
            await _button(callback)
        except Exception as exc:  # noqa: BLE001
            logger.error("panel: кнопка не выполнена (%s)", type(exc).__name__)
            await _answer(callback, texts.PANEL_TRY_LATER)

    return router
