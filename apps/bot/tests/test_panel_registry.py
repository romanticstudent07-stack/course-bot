"""Реестр команд Панели (bot/panel_registry.py) и его сверка с каноном.

PyYAML в зависимостях бота нет, поэтому реестр канона разбирается построчно
регулярными выражениями. Незнакомый формат строки роняет тест, а не пропускается.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from bot import panel_registry as reg

REPO_ROOT = Path(__file__).resolve().parents[3]
CANON_PATH = REPO_ROOT / "docs/architecture/build/bot-commands-registry.yaml"

ITEM_RE = re.compile(r"^\s*-\s+name:")
NAME_RE = re.compile(r'^\s*-\s+name:\s*"/([a-z0-9_]+)"\s*(?:#.*)?$')
CONFIRM_RE = re.compile(r"^\s+(hard_confirm|hard_confirm_phrase):\s*(\S+)")

# Имена, которых в каноне может не быть (R-2026-12-27, В2).
ALLOWED_EXTRA = {"pause_grant"}

# Всегда двухшаг, что бы ни стояло в каноне (карточка §7).
TWO_STEP_ALWAYS = {"life", "revive", "revert", "pause_grant"}

# Команды из 17-06 NR-17.6, у которых в каноне нет подтверждения.
# На 28.12.2026 таких нет.
NR_17_6_FORCED: set[str] = set()

LEGACY_NAMES = {"access_grant", "access_deny", "life", "revive", "card"}

# view_change_map в реестре канона нет, поэтому её нет и в COMMANDS.
PRIVACY_NAMES = {"card", "legal"}


def _read_canon() -> dict[str, str]:
    """Имя команды канона (без «/») -> ожидаемый вид подтверждения."""
    fields: dict[str, dict[str, bool]] = {}
    current: str | None = None
    for line in CANON_PATH.read_text(encoding="utf-8").splitlines():
        if ITEM_RE.match(line):
            name_match = NAME_RE.match(line)
            assert name_match, f"не разобрано имя команды: {line!r}"
            current = name_match.group(1)
            assert current not in fields, f"имя в каноне повторяется: {current}"
            fields[current] = {}
            continue
        confirm_match = CONFIRM_RE.match(line)
        if confirm_match and current is not None:
            key, value = confirm_match.groups()
            assert value in ("true", "false"), f"{current}: не разобрано {line!r}"
            fields[current][key] = value == "true"

    assert fields, "в реестре канона не найдено ни одной команды"

    result: dict[str, str] = {}
    for name, flags in fields.items():
        assert "hard_confirm" in flags, f"{name}: в каноне нет поля hard_confirm"
        if flags.get("hard_confirm_phrase", False):
            result[name] = reg.CONFIRM_PHRASE
        elif flags["hard_confirm"]:
            result[name] = reg.CONFIRM_TWO_STEP
        else:
            result[name] = reg.CONFIRM_NONE
    return result


def test_canon_file_exists() -> None:
    assert CANON_PATH.is_file(), f"нет реестра канона: {CANON_PATH}"


def test_names_match_canon() -> None:
    canon = set(_read_canon())
    code = set(reg.COMMANDS)
    missing = sorted(canon - code)
    extra = sorted(code - canon - ALLOWED_EXTRA)
    assert not missing and not extra, (
        f"есть в каноне, нет в COMMANDS: {missing}; "
        f"есть в COMMANDS, нет в каноне: {extra}"
    )


def test_confirm_matches_canon() -> None:
    forced = TWO_STEP_ALWAYS | NR_17_6_FORCED
    expected = _read_canon()
    expected.update({name: reg.CONFIRM_TWO_STEP for name in forced})
    actual = {name: command.confirm for name, command in reg.COMMANDS.items()}
    assert actual == expected


def test_only_owner_role() -> None:
    wrong = {
        name: command.roles
        for name, command in reg.COMMANDS.items()
        if command.roles != ("owner",)
    }
    assert wrong == {}


def test_names_format() -> None:
    for key, command in reg.COMMANDS.items():
        assert key == command.name
        assert re.fullmatch(r"[a-z0-9_]{1,64}", key), key


def test_removed_and_service_names_are_not_commands() -> None:
    assert reg.REMOVED == ("place",)
    assert reg.SERVICE_CMD == "panel_dialog"
    assert "place" not in reg.COMMANDS
    assert "panel_dialog" not in reg.COMMANDS


@pytest.mark.parametrize("name", ["place", "/life", "LIFE"])
def test_get_unknown_returns_none(name: str) -> None:
    assert reg.get(name) is None


def test_get_known_returns_command() -> None:
    assert reg.get("life") is reg.COMMANDS["life"]


def test_statuses() -> None:
    statuses = {command.status for command in reg.COMMANDS.values()}
    assert statuses <= {reg.LEGACY, reg.STUB}
    legacy = {
        name
        for name, command in reg.COMMANDS.items()
        if command.status == reg.LEGACY
    }
    assert legacy == LEGACY_NAMES


def test_privacy_views() -> None:
    privacy = {
        name for name, command in reg.COMMANDS.items() if command.privacy_view
    }
    assert privacy == PRIVACY_NAMES


def test_commands_are_read_only() -> None:
    with pytest.raises(TypeError):
        reg.COMMANDS["life"] = reg.COMMANDS["card"]  # type: ignore[index]
