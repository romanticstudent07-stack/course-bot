"""apps/bot/bot/app.py — сборка Dispatcher и запуск (long polling).

Итерация 0-А: только long polling. Плюсы: не нужен входящий порт (правило IRONCLAD —
наружу ничего, кроме туннеля) и не нужен туннель, чтобы бот ответил на /start.

Webhook-режим НЕ реализован намеренно: по DIVISION.md приём Telegram Webhook — зона
backend (apps/api), а контракт передачи апдейтов api → bot в архитектуре не описан
(вопрос Автору в PR). Если в Telegram уже зарегистрирован webhook (infra/README.md,
шаг 8), getUpdates не работает — бот НЕ удаляет webhook сам, а пишет ошибку в лог
и периодически перепроверяет, пока webhook не снимут (deleteWebhook).

Воркер outbox (send-1b, bot/outbox.py): фоновая задача asyncio в том же процессе, тот же Bot
(своей сессии и прокси нет, Р-11). Стартует до wait_until_no_webhook — доставке webhook не мешает.
BOT_DATABASE_URL пуст → воркер не запускается (WARNING), бот работает как раньше.
Темы Рабочей группы (bot-group-1): воркер получает config; не заданы REFLECTIONS_TOPIC_ID
или REPORTS_TOPIC_ID → отдельный WARNING с именами тем (без значений), воркер стартует.
Остановка (SIGTERM → start_polling завершается → finally): stop.set(), ждём воркер до 25 с
(текущая строка дописывается), затем cancel (возможный дубль — docstring bot/outbox.py);
потом закрываем сессию бота (start_polling вызывается с close_bot_session=False).

Доступ по промокоду (bot-access-1, bot/access_handlers.py): роутер подключается после /start,
только если config.access_enabled; иначе один WARNING с именами переменных (без значений).
При включённом доступе дефолтная Menu Button — стандартная: Mini App ставится персонально
только при granted (bot/handlers.py, bot/access_handlers.py).
Личный роутер доступа ловит ВСЕ личные сообщения — новые обработчики лички подключать ДО него.
Рестарт по промокоду (bot-restart-1, bot/restart_handlers.py): роутер кнопок «rst:…» подключается в той же
ветке config.access_enabled перед роутером доступа, своего WARNING не пишет, личку не ловит
(заявка — on_private в bot/access_handlers.py).
При выключенном доступе последним подключается fallback-роутер (bot/handlers.py): непонятный ввод в личке.
Паузы (bot-pause-1, Р-6а): роутер кнопок «pse:…» (bot/pause_handlers.py) подключается в той же ветке
config.access_enabled сразу перед роутером доступа (после рестарта), своего WARNING не пишет, личку не ловит.
Наблюдатель пауз (bot/pause_watch.py) — фоновая задача раз в 60 с, только при config.access_enabled,
стартует после воркера outbox, тот же stop; остановка в finally (ожидание, затем cancel). Карточка заявки
и алерт «пауза началась без решения Автора» — в админ-тему, уведомления участнику — в личку.

Карточка участника (bot-i3-1, bot/card_handlers.py): роутер подключается после /start и ДО роутера
доступа, только если config.card_enabled; иначе один WARNING с именами переменных (без значений).
Ловит только Command("card") и callback «card:…».
/life (bot-life-1, bot/life_handlers.py) подключается сразу после карточки в той же ветке
config.card_enabled, своего WARNING не пишет. Ловит только Command("life") в группе и callback «life:…».
/revive (bot-revive-1, bot/revive_handlers.py) — сразу после /life в той же ветке, без WARNING; Command("revive") в группе и «rvb:…».

Поддержка (bot-sup-1, Р-19, bot/support_handlers.py): роутер ответов ✉️ подключается после карточки
и ДО роутера доступа, только если config.support_enabled. Не заданы переменные поддержки → один
WARNING отдельной записью, начинается с «Поддержка выключена» (только имена переменных):
«…: не заданы …» (выключена) или «… для тем: …» (включена, часть из 8 тем пуста).

Панель Автора (panel-core-bot, bot/panel_handlers.py): роутер подключается последним (перед fallback),
только если config.panel_enabled. PANEL_ENABLED=true, а другой переменной нет → один WARNING с именами
переменных; флаг false или пуст → без WARNING. Ловит только WORK_GROUP_ID.
"""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import MenuButtonDefault

from bot.config import BotConfig
from bot.handlers import build_fallback_router, build_router, menu_button

logger = logging.getLogger(__name__)

OUTBOX_STOP_TIMEOUT = 25


def _include_panel(dp: Dispatcher, config: BotConfig, connect) -> None:
    if config.panel_enabled:
        from bot.panel_handlers import build_panel_router

        dp.include_router(build_panel_router(config, connect))
    elif config.panel_flag:
        logger.warning("Панель выключена: не заданы %s", ", ".join(config.panel_missing_vars()))


def build_dispatcher(config: BotConfig, connect=None) -> Dispatcher:
    dp = Dispatcher()
    dp.include_router(build_router(config, connect))
    if config.card_enabled:
        from bot.card_handlers import build_card_router

        dp.include_router(build_card_router(config, connect))
        from bot.life_handlers import build_life_router

        dp.include_router(build_life_router(config, connect))
        from bot.revive_handlers import build_revive_router

        dp.include_router(build_revive_router(config, connect))
    else:
        logger.warning("Карточка выключена: не заданы %s", ", ".join(config.card_missing_vars()))
    if config.support_enabled:
        from bot.support_handlers import build_support_router

        dp.include_router(build_support_router(config, connect))
        missing_support = config.support_missing_vars()
        if missing_support:
            logger.warning("Поддержка выключена для тем: %s", ", ".join(missing_support))
    else:
        logger.warning("Поддержка выключена: не заданы %s", ", ".join(config.support_missing_vars()))
    if config.access_enabled:
        from bot.restart_handlers import build_restart_router

        dp.include_router(build_restart_router(config, connect))
        from bot.pause_handlers import build_pause_router

        dp.include_router(build_pause_router(config, connect))
        from bot.access_handlers import build_access_router

        dp.include_router(build_access_router(config, connect))
        _include_panel(dp, config, connect)
    else:
        logger.warning(
            "Доступ по промокоду выключен: не заданы %s", ", ".join(config.access_missing_vars())
        )
        _include_panel(dp, config, connect)
        dp.include_router(build_fallback_router(config))

    @dp.startup()
    async def _on_startup(bot: Bot) -> None:
        # Дефолтная Menu Button для всех приватных чатов бота.
        if config.access_enabled:
            await bot.set_chat_menu_button(menu_button=MenuButtonDefault())
            logger.info("Доступ по промокоду включён — Menu Button Mini App только после «Выдать»")
        elif config.webapp_enabled:
            await bot.set_chat_menu_button(menu_button=menu_button(config.webapp_url))
            logger.info("Menu Button → WEBAPP_URL установлена")
        else:
            await bot.set_chat_menu_button(menu_button=MenuButtonDefault())
            logger.warning("WEBAPP_URL пуст или не HTTPS — Menu Button сброшена на стандартную")

    return dp


async def wait_until_no_webhook(bot: Bot, recheck_seconds: int) -> None:
    """Ждёт, пока у бота не останется зарегистрированного webhook."""
    while True:
        info = await bot.get_webhook_info()
        if not info.url:
            return
        logger.error(
            "В Telegram зарегистрирован webhook — long polling невозможен. "
            "Бот его НЕ удаляет автоматически. Снимите webhook (deleteWebhook) "
            "или дождитесь решения по webhook-режиму. Перепроверка через %s с.",
            recheck_seconds,
        )
        await asyncio.sleep(recheck_seconds)


def start_outbox_worker(bot, config: BotConfig, stop: asyncio.Event) -> "asyncio.Task | None":
    """Запустить воркер outbox фоновой задачей; BOT_DATABASE_URL пуст → None."""
    if not config.database_url:
        logger.warning("BOT_DATABASE_URL пуст — доставка outbox выключена")
        return None
    missing_topics = config.group_missing_vars()
    if missing_topics:
        logger.warning("Темы группы не заданы: %s", ", ".join(missing_topics))
    from bot.outbox import run_worker

    return asyncio.create_task(
        run_worker(bot, config.database_url, stop, config=config), name="outbox"
    )


async def stop_outbox_worker(task: "asyncio.Task | None", stop: asyncio.Event) -> None:
    stop.set()
    if task is None:
        return
    try:
        await asyncio.wait_for(asyncio.shield(task), timeout=OUTBOX_STOP_TIMEOUT)
    except asyncio.TimeoutError:
        logger.warning("outbox: воркер не остановился за %s с — cancel", OUTBOX_STOP_TIMEOUT)
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, Exception):  # noqa: BLE001
            pass
    except Exception as exc:  # noqa: BLE001
        logger.error("outbox: воркер завершился с ошибкой %s", type(exc).__name__)


async def run(config: BotConfig) -> None:
    bot = Bot(token=config.bot_token)
    stop = asyncio.Event()
    task = None
    pause_task = None
    try:
        task = start_outbox_worker(bot, config, stop)
        if config.access_enabled:
            from bot.pause_watch import start_pause_watcher

            pause_task = start_pause_watcher(bot, config, stop)
        await wait_until_no_webhook(bot, config.webhook_recheck_seconds)
        dp = build_dispatcher(config)
        logger.info("Старт бота: long polling")
        # Сессию закрывает finally ниже — после остановки воркера outbox (он шлёт через неё же).
        await dp.start_polling(
            bot, allowed_updates=dp.resolve_used_update_types(), close_bot_session=False
        )
    finally:
        await stop_outbox_worker(task, stop)
        if pause_task is not None:
            from bot.pause_watch import stop_pause_watcher

            await stop_pause_watcher(pause_task, stop)
        await bot.session.close()
