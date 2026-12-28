"""Реестр команд Панели Автора (panel-core-reg).

Единственный источник имён команд Панели в коде бота. Состав и вид подтверждения
сверяет с каноном tests/test_panel_registry.py
(docs/architecture/build/bot-commands-registry.yaml).

Роли канона сюда не переносятся: в Панели работает только owner
(docs/decisions/R-2026-12-27.md, В1).

Модуль использует только стандартную библиотеку и ничего не запускает.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

# Состояние команды: LEGACY — уже работает в боте, STUB — в Панели ещё не сделана.
LEGACY, STUB = "legacy", "stub"

# Подтверждение: нет, двухшаг, двухшаг с вводом фразы.
CONFIRM_NONE, CONFIRM_TWO_STEP, CONFIRM_PHRASE = "none", "two_step", "phrase"


@dataclass(frozen=True)
class PanelCommand:
    """Одна команда Панели."""

    name: str  # без «/», строчными
    confirm: str  # CONFIRM_*
    status: str  # LEGACY | STUB
    roles: tuple[str, ...] = ("owner",)
    privacy_view: bool = False


# Порядок — как в реестре канона, pause_grant последней.
_ALL: tuple[PanelCommand, ...] = (
    # Жизненный цикл
    PanelCommand("start", CONFIRM_NONE, STUB),
    PanelCommand("pause_author", CONFIRM_NONE, STUB),
    PanelCommand("unpause_author", CONFIRM_TWO_STEP, STUB),
    PanelCommand("revive", CONFIRM_TWO_STEP, LEGACY),
    PanelCommand("block", CONFIRM_PHRASE, STUB),
    PanelCommand("unblock", CONFIRM_PHRASE, STUB),
    PanelCommand("life", CONFIRM_TWO_STEP, LEGACY),
    PanelCommand("erasure_initiate", CONFIRM_PHRASE, STUB),
    PanelCommand("erasure_finalize_before_cooling_off", CONFIRM_PHRASE, STUB),
    # Данные
    PanelCommand("card", CONFIRM_NONE, LEGACY, privacy_view=True),
    PanelCommand("export", CONFIRM_TWO_STEP, STUB),
    PanelCommand("override_baseline", CONFIRM_TWO_STEP, STUB),
    PanelCommand("publish_stage", CONFIRM_TWO_STEP, STUB),
    PanelCommand("audit", CONFIRM_NONE, STUB),
    # Финансы
    PanelCommand("refund", CONFIRM_PHRASE, STUB),
    PanelCommand("refund_rollback", CONFIRM_PHRASE, STUB),
    PanelCommand("reconcile_psp", CONFIRM_NONE, STUB),
    # Модерация и группа
    PanelCommand("approve", CONFIRM_NONE, STUB),
    PanelCommand("revert", CONFIRM_TWO_STEP, STUB),
    PanelCommand("panic_maintenance", CONFIRM_PHRASE, STUB),
    PanelCommand("graph", CONFIRM_NONE, STUB),
    PanelCommand("graph_review", CONFIRM_NONE, STUB),
    PanelCommand("announce", CONFIRM_TWO_STEP, STUB),
    # Правовое
    PanelCommand("legal", CONFIRM_NONE, STUB, privacy_view=True),
    PanelCommand("consent_export", CONFIRM_TWO_STEP, STUB),
    PanelCommand("privacy_report", CONFIRM_NONE, STUB),
    # Служебное
    PanelCommand("help", CONFIRM_NONE, STUB),
    PanelCommand("support", CONFIRM_NONE, STUB),
    PanelCommand("whoami", CONFIRM_NONE, STUB),
    PanelCommand("version", CONFIRM_NONE, STUB),
    PanelCommand("features", CONFIRM_NONE, STUB),
    PanelCommand("flags", CONFIRM_NONE, STUB),
    PanelCommand("backfill_check", CONFIRM_NONE, STUB),
    PanelCommand("dlq_replay", CONFIRM_TWO_STEP, STUB),
    PanelCommand("health", CONFIRM_NONE, STUB),
    # Доступ (Р-2)
    PanelCommand("access_grant", CONFIRM_NONE, LEGACY),
    PanelCommand("access_deny", CONFIRM_NONE, LEGACY),
    # Пауза сверх 14 дней (R-2026-12-27, В2); в реестре канона её пока нет
    PanelCommand("pause_grant", CONFIRM_TWO_STEP, STUB),
)

# Только для чтения: присваивание даёт TypeError.
COMMANDS: Mapping[str, PanelCommand] = MappingProxyType(
    {command.name: command for command in _ALL}
)

# Удалены каноном навсегда (17-06 NR-17.5), в COMMANDS не входят.
REMOVED: tuple[str, ...] = ("place",)

# Служебное имя для аудита, когда команда неизвестна. В COMMANDS не входит.
SERVICE_CMD = "panel_dialog"


def get(name: str) -> PanelCommand | None:
    """Команда по точному имени: без «/» и без смены регистра. Нет такой — None."""
    return COMMANDS.get(name)
