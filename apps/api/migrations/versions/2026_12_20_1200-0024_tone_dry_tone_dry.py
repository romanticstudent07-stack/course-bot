"""0024_tone_dry: CHECK tone в text_registry с тоном dry (tone-dry-0024, Р-8).

Revision ID: 0024_tone_dry
Revises: 0023_pause_reschedule_grant
Create Date: 2026-12-20 12:00:00

Р-8: тоны text_registry — soft/neutral/dry/strict (4). Схема
apps/api/config/text_registry.schema.json уже содержит dry (#426), а CHECK из 0003 —
только soft/neutral/strict: строку с tone 'dry' база не примет.
Миграция пересоздаёт CHECK text_registry_tone_check (имя то же) со списком TONES
одной командой ALTER TABLE. Таблиц, колонок, индексов и прав нет;
таблиц после миграции — 24.

TONES — тоны после миграции; тест сверяет их с enum tone в схеме.
downgrade: возвращает CHECK из 0003 (TONES_0003, без dry). Если в text_registry есть
строки с tone 'dry', downgrade упадёт на ADD CONSTRAINT — так и задумано:
данные не удаляем и не меняем.
"""
from collections.abc import Sequence

from alembic import op

revision: str = "0024_tone_dry"
down_revision: str | None = "0023_pause_reschedule_grant"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE = "text_registry"
CONSTRAINT = "text_registry_tone_check"

# Р-8: порядок как в enum tone схемы.
TONES: tuple[str, ...] = ("soft", "neutral", "dry", "strict")
# CHECK из 0003 (строки 43–45) — для downgrade.
TONES_0003: tuple[str, ...] = ("soft", "neutral", "strict")


def _replace_check(tones: tuple[str, ...]) -> None:
    values = ", ".join(f"'{tone}'" for tone in tones)
    op.execute(
        f"ALTER TABLE {TABLE} "
        f"DROP CONSTRAINT {CONSTRAINT}, "
        f"ADD CONSTRAINT {CONSTRAINT} CHECK (tone IN ({values}))"
    )


def upgrade() -> None:
    _replace_check(TONES)


def downgrade() -> None:
    _replace_check(TONES_0003)
