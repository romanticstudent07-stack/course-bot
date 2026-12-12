"""0023_pause_reschedule_grant: право app_projector на сдвиг дат паузы (pause-move-1a2).

Revision ID: 0023_pause_reschedule_grant
Revises: 0022_security_events
Create Date: 2026-12-12 12:00:00

Проектор применяет событие pause_rescheduled: сдвигает start_at и planned_end_at у заявки
на паузу со статусом requested или approved. Для этого роли app_projector нужно право
UPDATE на эти две колонки participant_pauses. Таблиц, колонок, CHECK и индексов нет;
таблиц после миграции — 24.

Права (одна строка — одно право, выдаются одним циклом):
- app_projector: UPDATE (start_at, planned_end_at) на participant_pauses.
Права 0018 у app_projector не меняются: SELECT (id, pid, kind, status, start_at,
planned_end_at, ended_at, stage_no, restart_no, client_op_id, created_at)
и UPDATE (status, stage_no, restart_no, ended_at).
Права по умолчанию и общая роль не используются.
Роль создаётся, если её нет (как в 0018 и 0022).
downgrade: снимает только UPDATE (start_at, planned_end_at); права 0018 остаются;
роль не удаляется.
"""
from collections.abc import Sequence

from alembic import op

revision: str = "0023_pause_reschedule_grant"
down_revision: str | None = "0022_security_events"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ROLES: tuple[str, ...] = ("app_projector",)

# (право, объект, роль); раздел 8 карточки pause-move-1a2.
PRIVILEGES: tuple[tuple[str, str, str], ...] = (
    ("UPDATE (start_at, planned_end_at)", "TABLE participant_pauses", "app_projector"),
)


def _create_role_if_missing(role: str) -> None:
    op.execute(
        "DO $$ BEGIN "
        "IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles "
        f"WHERE rolname = '{role}') "
        f"THEN CREATE ROLE {role}; "
        "END IF; END $$"
    )


def upgrade() -> None:
    for role in ROLES:
        _create_role_if_missing(role)
    for privilege, target, role in PRIVILEGES:
        op.execute(f"GRANT {privilege} ON {target} TO {role}")


def downgrade() -> None:
    for privilege, target, role in PRIVILEGES:
        op.execute(f"REVOKE {privilege} ON {target} FROM {role}")
