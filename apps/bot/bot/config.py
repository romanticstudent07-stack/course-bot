"""apps/bot/bot/config.py — настройки бота из переменных окружения (.env).

Секреты и адреса — только из окружения: compose передаёт боту переменные явно
(environment в infra/docker-compose.dev.yml; env_file у бота нет с #71). Хардкодов нет.

Переменные: BOT_TOKEN (обязателен), WEBAPP_URL, LOG_LEVEL,
BOT_DATABASE_URL — DSN бота (coursebot_bot, роль app_bot; send-1b), формат
postgresql://… без +psycopg. Пусто → доставка outbox и доступ по промокоду выключены, остальное как раньше.

Доступ по промокоду (bot-access-1, Р-2): WORK_GROUP_ID (id Рабочей группы),
ACCESS_ADMIN_TOPIC_ID (message_thread_id админ-темы), ACCESS_ADMIN_IDS (whitelist tg id
через запятую, временно до Б17), ACCESS_MAX_DENIES (по умолчанию 5, ≥ 1),
ACCESS_LOCK_HOURS (по умолчанию 24, ≥ 1). access_enabled = BOT_DATABASE_URL и три первые
заданы; иначе функция выключена (WARNING при старте — только имена переменных).
Неверный формат числа → ConfigError без значения.

Темы Рабочей группы (bot-group-1): REFLECTIONS_TOPIC_ID (тема «Рефлексии»),
REPORTS_TOPIC_ID (тема «Отчёты и активность») — message_thread_id; чат — WORK_GROUP_ID.
Пусто → None: строки outbox для этой темы уходят в DLQ group_not_configured
(WARNING при старте воркера — только имена переменных).

Карточка участника (bot-i3-1): CARDS_TOPIC_ID — message_thread_id темы «Карточки» в WORK_GROUP_ID.
card_enabled = BOT_DATABASE_URL, WORK_GROUP_ID, CARDS_TOPIC_ID и ACCESS_ADMIN_IDS заданы;
иначе /card выключена (WARNING при старте — только имена переменных).

Поддержка (bot-sup-1, Р-19): SUPPORT_S1_TOPIC_ID … SUPPORT_S7_TOPIC_ID, SUPPORT_OTHER_TOPIC_ID —
message_thread_id 8 тем поддержки в WORK_GROUP_ID (topic_code s1…s7, other). Пусто → None:
вопрос этой темы уходит в DLQ group_not_configured. support_enabled = BOT_DATABASE_URL,
WORK_GROUP_ID, ACCESS_ADMIN_IDS заданы и задана хотя бы одна тема; иначе роутер ответов ✉️
не подключается (WARNING «Поддержка выключена…» при старте — только имена переменных).

Панель Автора (panel-core-bot): PANEL_ENABLED — true | false, по умолчанию false; другое → ConfigError.
panel_enabled = флаг true и заданы BOT_DATABASE_URL, WORK_GROUP_ID. Флаг true, а переменной нет →
Панель выключена, один WARNING при старте; флаг false → без WARNING.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from urllib.parse import urlparse


class ConfigError(RuntimeError):
    """Неверная или неполная конфигурация — бот не стартует."""


def is_valid_webapp_url(url: str) -> bool:
    """Telegram принимает для WebApp только HTTPS-ссылки."""
    parsed = urlparse(url)
    return parsed.scheme == "https" and bool(parsed.netloc)


DSN_PREFIXES = ("postgresql://", "postgres://")


def parse_database_url(env) -> str:
    """BOT_DATABASE_URL (strip). Пусто → "". Чужой формат → ConfigError без значения."""
    dsn = env.get("BOT_DATABASE_URL", "").strip()
    if dsn and not dsn.startswith(DSN_PREFIXES):
        raise ConfigError("BOT_DATABASE_URL: нужен формат postgresql://… без +psycopg")
    return dsn


ACCESS_REQUIRED_VARS = ("BOT_DATABASE_URL", "WORK_GROUP_ID", "ACCESS_ADMIN_TOPIC_ID", "ACCESS_ADMIN_IDS")
GROUP_TOPIC_VARS = ("REFLECTIONS_TOPIC_ID", "REPORTS_TOPIC_ID")
CARD_REQUIRED_VARS = ("BOT_DATABASE_URL", "WORK_GROUP_ID", "CARDS_TOPIC_ID", "ACCESS_ADMIN_IDS")
SUPPORT_REQUIRED_VARS = ("BOT_DATABASE_URL", "WORK_GROUP_ID", "ACCESS_ADMIN_IDS")
PANEL_REQUIRED_VARS = ("BOT_DATABASE_URL", "WORK_GROUP_ID")
# topic_code -> поле BotConfig с темой поддержки (bot-sup-1)
SUPPORT_TOPIC_FIELDS = {
    "s1": "support_s1_topic_id",
    "s2": "support_s2_topic_id",
    "s3": "support_s3_topic_id",
    "s4": "support_s4_topic_id",
    "s5": "support_s5_topic_id",
    "s6": "support_s6_topic_id",
    "s7": "support_s7_topic_id",
    "other": "support_other_topic_id",
}
SUPPORT_TOPIC_VARS = tuple(f"SUPPORT_{code.upper()}_TOPIC_ID" for code in SUPPORT_TOPIC_FIELDS)


def _parse_int(env, name: str) -> int | None:
    """Целое из env (strip). Пусто → None. Не целое → ConfigError без значения."""
    raw = env.get(name, "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        raise ConfigError(f"{name}: нужно целое число") from None


def _parse_positive(env, name: str, default: int) -> int:
    value = _parse_int(env, name)
    if value is None:
        return default
    if value < 1:
        raise ConfigError(f"{name}: нужно целое число ≥ 1")
    return value


def _parse_flag(env, name: str) -> bool:
    """true | false без учёта регистра. Пусто → False. Другое → ConfigError без значения."""
    raw = env.get(name, "").strip().lower()
    if raw not in ("", "true", "false"):
        raise ConfigError(f"{name}: нужно true или false")
    return raw == "true"


def _parse_ids(env, name: str) -> frozenset[int]:
    """Список tg id через запятую. Пусто → пустое множество. Кривой элемент → ConfigError."""
    raw = env.get(name, "").strip()
    if not raw:
        return frozenset()
    ids = set()
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            value = int(part)
        except ValueError:
            raise ConfigError(f"{name}: нужны целые числа через запятую") from None
        if value <= 0:
            raise ConfigError(f"{name}: id должны быть > 0")
        ids.add(value)
    return frozenset(ids)


@dataclass(frozen=True)
class BotConfig:
    bot_token: str = field(repr=False)
    webapp_url: str  # пусто или не-HTTPS → Menu Button не ставится, бот отвечает фолбэком
    log_level: str
    webhook_recheck_seconds: int = 60
    database_url: str = field(default="", repr=False)  # пусто → доставка outbox выключена
    work_group_id: int | None = None
    access_admin_topic_id: int | None = None
    access_admin_ids: frozenset[int] = frozenset()
    access_max_denies: int = 5
    access_lock_hours: int = 24
    reflections_topic_id: int | None = None  # тема «Рефлексии» (bot-group-1)
    reports_topic_id: int | None = None  # тема «Отчёты и активность» (bot-group-1)
    cards_topic_id: int | None = None  # тема «Карточки» (bot-i3-1)
    support_s1_topic_id: int | None = None  # темы поддержки s1…s7, other (bot-sup-1)
    support_s2_topic_id: int | None = None
    support_s3_topic_id: int | None = None
    support_s4_topic_id: int | None = None
    support_s5_topic_id: int | None = None
    support_s6_topic_id: int | None = None
    support_s7_topic_id: int | None = None
    support_other_topic_id: int | None = None
    panel_flag: bool = False  # PANEL_ENABLED (panel-core-bot)

    @property
    def webapp_enabled(self) -> bool:
        return is_valid_webapp_url(self.webapp_url)

    def access_missing_vars(self) -> list[str]:
        """Имена незаданных переменных доступа (без значений)."""
        present = {
            "BOT_DATABASE_URL": bool(self.database_url),
            "WORK_GROUP_ID": self.work_group_id is not None,
            "ACCESS_ADMIN_TOPIC_ID": self.access_admin_topic_id is not None,
            "ACCESS_ADMIN_IDS": bool(self.access_admin_ids),
        }
        return [name for name in ACCESS_REQUIRED_VARS if not present[name]]

    @property
    def access_enabled(self) -> bool:
        return not self.access_missing_vars()

    def group_missing_vars(self) -> list[str]:
        """Имена незаданных тем Рабочей группы (без значений)."""
        present = {
            "REFLECTIONS_TOPIC_ID": self.reflections_topic_id is not None,
            "REPORTS_TOPIC_ID": self.reports_topic_id is not None,
        }
        return [name for name in GROUP_TOPIC_VARS if not present[name]]

    def card_missing_vars(self) -> list[str]:
        """Имена незаданных переменных карточки (без значений)."""
        present = {
            "BOT_DATABASE_URL": bool(self.database_url),
            "WORK_GROUP_ID": self.work_group_id is not None,
            "CARDS_TOPIC_ID": self.cards_topic_id is not None,
            "ACCESS_ADMIN_IDS": bool(self.access_admin_ids),
        }
        return [name for name in CARD_REQUIRED_VARS if not present[name]]

    @property
    def card_enabled(self) -> bool:
        return not self.card_missing_vars()

    def support_topic_id(self, code) -> int | None:
        """Тема поддержки по topic_code; неизвестный код или тема не задана → None."""
        name = SUPPORT_TOPIC_FIELDS.get(code) if isinstance(code, str) else None
        return None if name is None else getattr(self, name)

    def support_thread_ids(self) -> frozenset[int]:
        """Заданные темы поддержки (message_thread_id)."""
        values = (getattr(self, name) for name in SUPPORT_TOPIC_FIELDS.values())
        return frozenset(v for v in values if v is not None)

    def support_missing_vars(self) -> list[str]:
        """Имена незаданных переменных поддержки: сначала обязательные, затем 8 тем (без значений)."""
        present = {
            "BOT_DATABASE_URL": bool(self.database_url),
            "WORK_GROUP_ID": self.work_group_id is not None,
            "ACCESS_ADMIN_IDS": bool(self.access_admin_ids),
        }
        missing = [name for name in SUPPORT_REQUIRED_VARS if not present[name]]
        for var, field_name in zip(SUPPORT_TOPIC_VARS, SUPPORT_TOPIC_FIELDS.values()):
            if getattr(self, field_name) is None:
                missing.append(var)
        return missing

    @property
    def support_enabled(self) -> bool:
        missing = set(self.support_missing_vars())
        return not missing.intersection(SUPPORT_REQUIRED_VARS) and bool(self.support_thread_ids())

    def panel_missing_vars(self) -> list[str]:
        """Имена незаданных переменных Панели (без значений)."""
        present = {
            "BOT_DATABASE_URL": bool(self.database_url),
            "WORK_GROUP_ID": self.work_group_id is not None,
        }
        return [name for name in PANEL_REQUIRED_VARS if not present[name]]

    @property
    def panel_enabled(self) -> bool:
        return self.panel_flag and not self.panel_missing_vars()

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "BotConfig":
        env = dict(os.environ if env is None else env)

        token = env.get("BOT_TOKEN", "").strip()
        if not token:
            raise ConfigError("BOT_TOKEN не задан (см. .env.example)")

        return cls(
            bot_token=token,
            webapp_url=env.get("WEBAPP_URL", "").strip(),
            log_level=env.get("LOG_LEVEL", "INFO").strip().upper() or "INFO",
            database_url=parse_database_url(env),
            work_group_id=_parse_int(env, "WORK_GROUP_ID"),
            access_admin_topic_id=_parse_int(env, "ACCESS_ADMIN_TOPIC_ID"),
            access_admin_ids=_parse_ids(env, "ACCESS_ADMIN_IDS"),
            access_max_denies=_parse_positive(env, "ACCESS_MAX_DENIES", 5),
            access_lock_hours=_parse_positive(env, "ACCESS_LOCK_HOURS", 24),
            reflections_topic_id=_parse_int(env, "REFLECTIONS_TOPIC_ID"),
            reports_topic_id=_parse_int(env, "REPORTS_TOPIC_ID"),
            cards_topic_id=_parse_int(env, "CARDS_TOPIC_ID"),
            panel_flag=_parse_flag(env, "PANEL_ENABLED"),
            **{
                field_name: _parse_int(env, var)
                for var, field_name in zip(SUPPORT_TOPIC_VARS, SUPPORT_TOPIC_FIELDS.values())
            },
        )
