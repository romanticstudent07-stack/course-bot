"""Роутер Панели (panel-core-bot): вход, команды, кнопки, флаг. Bot API и БД подделаны."""
import asyncio
import logging
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest
from aiogram import Bot, Dispatcher, Router
from aiogram.methods import (
    AnswerCallbackQuery, EditMessageReplyMarkup, EditMessageText, GetMe, SendMessage,
)
from aiogram.types import CallbackQuery, Chat, Message, Update, User

from bot import panel, panel_db, panel_handlers, panel_registry, texts
from bot.app import build_dispatcher
from bot.config import BotConfig, ConfigError
from tests.test_panel import GROUP, HELPER, OWNER, PID, SHORT_NO, STRANGER, T0, FakeDb, FakeOp

FAKE_TOKEN = "123456:TEST-token-not-real"
BOT_ID = 123456
TOPIC = 77
BOT_USER = User(id=BOT_ID, is_bot=True, first_name="B", username="course_bot")


def cfg(**kw) -> BotConfig:
    base = dict(bot_token=FAKE_TOKEN, webapp_url="", log_level="INFO", database_url="postgresql://x/y",
                work_group_id=GROUP, panel_flag=True)
    base.update(kw)
    return BotConfig(**base)


class Rig:
    """Диспетчер с роутером Панели; после него — ловушка всего, что Панель не взяла."""

    def __init__(self, monkeypatch, *operations, dispatcher=None):
        self.db = FakeDb()
        self.calls, self.passed, self.fail = [], [], ()
        self.next_id = 1000
        monkeypatch.setattr(panel_handlers, "_utcnow", lambda: self.db.now)
        if dispatcher is None:
            self.dp = Dispatcher()
            self.dp.include_router(panel_handlers.build_panel_router(cfg(), self.db.connect, operations))
        else:
            self.dp = dispatcher(self.db.connect)

        rest = Router(name="rest")  # отдельный роутер: свои обработчики Dispatcher вызывает раньше вложенных
        self.dp.include_router(rest)

        @rest.message()
        async def _rest(message: Message):
            self.passed.append(message.text)

    async def _request(self, _bot, method, timeout=None):
        if isinstance(method, GetMe):
            return BOT_USER
        self.calls.append(method)
        if type(method) in self.fail:
            raise RuntimeError("tg fail")
        if isinstance(method, SendMessage):
            self.next_id += 1
            return Message(message_id=self.next_id, date=datetime.now(), text=method.text, from_user=BOT_USER,
                           chat=Chat(id=method.chat_id, type="supergroup"), reply_markup=method.reply_markup)
        return True

    def feed(self, **kw):
        async def run():
            bot = Bot(token=FAKE_TOKEN)
            bot.session.make_request = AsyncMock(side_effect=self._request)
            await self.dp.feed_update(bot, Update(update_id=1, **kw))
            await bot.session.close()

        self.calls = []
        asyncio.run(run())
        return self.calls

    def say(self, text, user=OWNER, chat=GROUP, reply=None):
        kind = "private" if chat > 0 else "supergroup"
        return self.feed(message=Message(
            message_id=500, date=datetime.now(), chat=Chat(id=chat, type=kind), text=text,
            message_thread_id=TOPIC if chat < 0 else None, reply_to_message=reply,
            from_user=User(id=user, is_bot=False, first_name="A")))

    def click(self, data, user=OWNER, chat=GROUP, mid=1001):
        return self.feed(callback_query=CallbackQuery(
            id="cb", chat_instance="ci", data=data, from_user=User(id=user, is_bot=False, first_name="A"),
            message=Message(message_id=mid, date=datetime.now(), text="предпросмотр",
                            chat=Chat(id=chat, type="supergroup"))))

    def buttons(self):
        """(callback «Отмена», callback «Да») последнего отправленного предпросмотра."""
        sent = [c for c in self.calls if isinstance(c, SendMessage) and c.reply_markup][-1]
        return [b.callback_data for b in sent.reply_markup.inline_keyboard[0]]


def sent_texts(calls):
    return [c.text for c in calls if isinstance(c, SendMessage)]


def bot_post(message_id=1001, text="вопрос", from_id=BOT_ID):
    return Message(message_id=message_id, date=datetime.now(), chat=Chat(id=GROUP, type="supergroup"), text=text,
                   from_user=User(id=from_id, is_bot=from_id == BOT_ID, first_name="B"))


# --- 3. Вход ---

@pytest.mark.parametrize("chat", [-100999, OWNER])
def test_other_chat_untouched(monkeypatch, chat):
    rig = Rig(monkeypatch)
    assert rig.say("/refund", chat=chat) == []
    assert rig.db.log == [] and rig.passed == ["/refund"]


def test_other_chat_button_untouched(monkeypatch):
    rig = Rig(monkeypatch)
    assert rig.click("place_1", chat=-100999) == [] and rig.db.log == []


def test_stranger_ignored_once_per_utc_hour(monkeypatch):
    rig = Rig(monkeypatch)
    for _ in range(3):
        assert rig.say("/refund", user=STRANGER) == []
    row, = rig.db.audit
    assert (row["decision"], row["actor_role"], row["cmd"]) == ("ignored", None, "refund")
    assert row["operation_key"] == panel.ignored_key(STRANGER, "refund", T0)
    rig.db.now = T0 + timedelta(minutes=30)  # 11:00 UTC
    rig.say("/refund", user=STRANGER)
    assert rig.db.decisions() == ["ignored", "ignored"]


def test_stranger_button_empty_answer(monkeypatch):
    rig = Rig(monkeypatch)
    calls = rig.click(panel.callback_data("A" * 12, "y", "BBBB"), user=STRANGER)
    assert [type(c) for c in calls] == [AnswerCallbackQuery] and calls[0].text is None
    assert [(a["decision"], a["cmd"]) for a in rig.db.audit] == [("ignored", panel_registry.SERVICE_CMD)]


def test_wrong_role_denied_silently(monkeypatch):
    rig = Rig(monkeypatch)
    assert rig.say("/refund", user=HELPER) == []
    assert [(a["decision"], a["actor_role"]) for a in rig.db.audit] == [("role_denied", None)]


def test_db_down_and_timeout_refuse(monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    rig = Rig(monkeypatch)
    rig.db.down = True
    assert sent_texts(rig.say("/refund")) == [texts.PANEL_TRY_LATER]
    answer, = rig.click(panel.callback_data("A" * 12, "y", "BBBB"))
    assert answer.text == texts.PANEL_TRY_LATER
    rig.db.down = False
    monkeypatch.setattr(panel_db, "DB_TIMEOUT", 0.01)

    async def hang(_conn):
        await asyncio.sleep(5)

    monkeypatch.setattr(panel_db, "sweep", hang)
    assert sent_texts(rig.say("/refund")) == [texts.PANEL_TRY_LATER]
    assert rig.db.audit == [] and "secret-detail" not in caplog.text


def test_entry_sweeps_abandoned(monkeypatch):
    rig = Rig(monkeypatch, FakeOp())
    rig.say(f"/unpause_author #{SHORT_NO} слово")
    rig.db.now += timedelta(hours=2)
    rig.say("/health")
    assert rig.db.dialogs == {} and rig.db.decisions() == ["dialog_timeout", "stub_not_ready"]


# --- 10. Команды без операции ---

def test_stub_legal_place(monkeypatch):
    rig = Rig(monkeypatch)
    assert sent_texts(rig.say("/refund 100")) == [texts.PANEL_NOT_READY]
    assert rig.say("/legal") == []
    assert sent_texts(rig.say("/place")) == [texts.PANEL_PLACE_REMOVED]
    answer, = rig.click("place_1")
    assert answer.text == texts.PANEL_PLACE_REMOVED
    assert [(a["decision"], a["cmd"], a["reason"]) for a in rig.db.audit] == [
        ("stub_not_ready", "refund", None), ("rejected", "legal", "button_only"),
        ("place_attempted", "place", None), ("place_attempted", "place", None)]
    assert all(a["params"] == {} for a in rig.db.audit)


@pytest.mark.parametrize("text", ["/life #42 +1", "/revive", "/card", "/access_grant", "/start", "/help",
                                  "/support", "просто текст"])
def test_legacy_and_common_not_taken(monkeypatch, text):
    rig = Rig(monkeypatch, FakeOp())
    assert rig.say(text) == []
    assert rig.passed == [text] and rig.db.log == []


# --- Мастер целиком ---

def test_wizard_full_path(monkeypatch):
    rig = Rig(monkeypatch, FakeOp())
    assert sent_texts(rig.say(f"/unpause_author #{SHORT_NO} слово")) == ["Будет сделано"]
    _, yes = rig.buttons()
    dialog, = rig.db.dialogs.values()
    assert dialog["params"] == {"chat_id": GROUP, "message_id": 1001, "args": {"word": "слово"}}
    calls = rig.click(yes)
    edit, = [c for c in calls if isinstance(c, EditMessageText)]
    assert edit.text == "Принято." and edit.reply_markup is None
    assert rig.db.events == [(1, PID, "fake_done")] and rig.db.dialogs == {}
    calls = rig.click(yes)  # второе нажатие: итог в сообщении не затирается
    assert [type(c) for c in calls] == [AnswerCallbackQuery, EditMessageReplyMarkup]
    assert calls[0].text == texts.PANEL_EXPIRED and len(rig.db.events) == 1


def test_cancel_button(monkeypatch):
    rig = Rig(monkeypatch, FakeOp())
    rig.say(f"/unpause_author #{SHORT_NO} слово")
    calls = rig.click(rig.buttons()[0])
    assert [c.text for c in calls if isinstance(c, EditMessageText)] == [texts.PANEL_CANCELLED]
    assert rig.db.decisions() == ["rejected"] and rig.db.events == []


def test_replace_strips_old_buttons_even_if_telegram_fails(monkeypatch):
    rig = Rig(monkeypatch, FakeOp())
    rig.say(f"/unpause_author #{SHORT_NO} слово")
    rig.fail = (EditMessageReplyMarkup,)
    calls = rig.say(f"/unpause_author #{SHORT_NO} слово")
    strip, = [c for c in calls if isinstance(c, EditMessageReplyMarkup)]
    assert (strip.chat_id, strip.message_id, strip.reply_markup) == (GROUP, 1001, None)
    assert len(rig.db.dialogs) == 1 and rig.db.decisions() == ["wizard_preempted_by_owner"]


def test_question_answer_preview(monkeypatch):
    rig = Rig(monkeypatch, FakeOp())
    assert sent_texts(rig.say(f"/unpause_author #{SHORT_NO}")) == ["Какое слово?"]
    assert rig.calls[0].reply_markup is None
    rig.say("чужой", user=HELPER, reply=bot_post())   # не тот человек
    rig.say("мимо", reply=bot_post(message_id=999))   # не то сообщение
    rig.say("без reply")
    assert rig.passed == ["чужой", "мимо", "без reply"] and rig.db.audit == []
    assert sent_texts(rig.say("слово", reply=bot_post())) == ["Будет сделано"]
    rig.click(rig.buttons()[1], mid=1002)
    assert rig.db.decisions() == ["executed"]


def test_answer_passed_on_when_db_down(monkeypatch):
    rig = Rig(monkeypatch, FakeOp())
    rig.say(f"/unpause_author #{SHORT_NO}")
    rig.db.down = True
    assert rig.say("слово", reply=bot_post()) == [] and rig.passed == ["слово"]


# --- П2: участник из reply ---

def test_target_from_reply(monkeypatch):
    rig = Rig(monkeypatch, FakeOp())
    who = texts.GROUP_WHO.format(num=f"{SHORT_NO:06d}", tg_id=STRANGER, link=texts.GROUP_WRITE)
    assert sent_texts(rig.say("/unpause_author слово", reply=bot_post(text=who))) == ["Будет сделано"]
    assert [d["pid"] for d in rig.db.dialogs.values()] == [PID]


@pytest.mark.parametrize("reply", [None, bot_post(message_id=TOPIC), bot_post(from_id=STRANGER), bot_post()])
def test_target_required(monkeypatch, reply):
    rig = Rig(monkeypatch, FakeOp())
    assert sent_texts(rig.say("/unpause_author слово", reply=reply)) == [texts.PANEL_TARGET_REQUIRED]
    assert rig.db.dialogs == {}


# --- 13. БД недоступна на «Да»; логи ---

def test_db_failure_on_yes_and_clean_logs(monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    rig = Rig(monkeypatch, FakeOp())
    rig.say(f"/unpause_author #{SHORT_NO} секретноеслово")
    yes = rig.buttons()[1]
    before = rig.db.snapshot()
    rig.db.fail_on = panel_db.AUDIT_EXECUTED
    answer, = rig.click(yes)
    assert answer.text == texts.PANEL_TRY_LATER and rig.db.snapshot() == before
    rig.db.fail_on, rig.db.down = None, True
    answer, = rig.click(yes)
    assert answer.text == texts.PANEL_TRY_LATER and rig.db.snapshot() == before
    rig.db.down = False
    rig.click(yes)
    assert rig.db.decisions() == ["executed"]
    ours = "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("bot"))
    assert "RuntimeError" in ours and "OSError" in ours
    for secret in (str(OWNER), str(GROUP), str(PID), yes[4:16], "секретноеслово", "secret-detail"):
        assert secret not in ours


# --- 12. Флаг и подключение ---

def _panel_routers(config):
    return [r.name for r in build_dispatcher(config).sub_routers].count("panel")


def test_flag_from_env():
    env = {"BOT_TOKEN": FAKE_TOKEN, "BOT_DATABASE_URL": "postgresql://x/y", "WORK_GROUP_ID": str(GROUP)}
    assert not BotConfig.from_env(env).panel_enabled
    assert not BotConfig.from_env({**env, "PANEL_ENABLED": "false"}).panel_enabled
    assert BotConfig.from_env({**env, "PANEL_ENABLED": " True "}).panel_enabled
    with pytest.raises(ConfigError) as err:
        BotConfig.from_env({**env, "PANEL_ENABLED": "zz9"})
    assert "PANEL_ENABLED" in str(err.value) and "zz9" not in str(err.value)


@pytest.mark.parametrize(("kw", "count", "missing"), [
    ({}, 1, None),
    ({"panel_flag": False}, 0, None),
    ({"panel_flag": False, "work_group_id": None}, 0, None),
    ({"work_group_id": None}, 0, "WORK_GROUP_ID"),
    ({"database_url": ""}, 0, "BOT_DATABASE_URL"),
])
def test_router_included_only_when_enabled(caplog, kw, count, missing):
    caplog.set_level(logging.WARNING)
    assert _panel_routers(cfg(**kw)) == count
    warnings = [r.getMessage() for r in caplog.records if r.getMessage().startswith("Панель")]
    assert warnings == ([] if missing is None else [f"Панель выключена: не заданы {missing}"])


def test_real_dispatcher_order_and_legacy(monkeypatch):
    config = cfg(cards_topic_id=5, access_admin_ids=frozenset({OWNER}), access_admin_topic_id=TOPIC)
    names = [r.name for r in build_dispatcher(config).sub_routers]
    assert names[-1] == "panel"
    assert [r.name for r in build_dispatcher(cfg()).sub_routers][-2] == "panel"  # перед fallback
    rig = Rig(monkeypatch, dispatcher=lambda connect: build_dispatcher(config, connect))
    rig.say("/life")
    assert sent_texts(rig.calls) == [texts.LIFE_USAGE] and rig.db.audit == []
    assert sent_texts(rig.say("/refund")) == [texts.PANEL_NOT_READY]


def test_no_working_operations_yet():
    assert panel_handlers.OPERATIONS == ()
    assert panel_handlers._utcnow().tzinfo is timezone.utc
