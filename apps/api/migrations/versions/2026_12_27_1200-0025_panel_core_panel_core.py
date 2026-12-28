"""0025_panel_core: panel_whitelist, panel_audit, panel_dialogs и права ролей (panel-core-db).

Revision ID: 0025_panel_core
Revises: 0024_tone_dry
Create Date: 2026-12-27 12:00:00

Три таблицы. R-2026-12-27: в Панели Автора работает только owner (В1), ключ повтора команд
бессрочный (В4).
- panel_whitelist: кто может работать в Панели. Первых owner вносит владелец БД вручную
  на сервере; ID в репо не кладём.
- panel_audit: журнал команд Панели, хранится бессрочно. pid без FK. Человек не из whitelist —
  decision 'ignored', actor_role NULL. В params и reason нет ПДн и текстов сообщений.
- panel_audit_executed_key_uq: одна строка 'executed' на operation_key; строки с другими
  decision тот же ключ не занимают.
- panel_dialogs: состояние мастера Панели (17-99 NR_17_19, выбран PG). Рабочая таблица: строка
  удаляется после «Да», «Отмена» или истечения срока. pid uuid без FK, как в panel_audit.
  nonce — текущий nonce шага: старая кнопка с ним не совпадёт (NR-17.9).
- panel_dialogs_active_uq: один активный мастер на (actor_id, cmd, pid); pid NULL считается
  одним значением (нулевой uuid).
- Просроченная строка держит место в panel_dialogs_active_uq: бот в одной транзакции удаляет её
  (аудит dialog_timeout) и вставляет новую; брошенные строки бот удаляет после expires_at
  (panel-core-bot).
- В params мастера могут быть данные шага, в том числе текст message_via_bot: строка живёт
  до «Да», «Отмена» или очистки, в panel_audit такие данные не переносятся.

Права (одна строка — одно право, выдаются одним циклом):
- app_bot: SELECT panel_whitelist; INSERT 11 колонок panel_audit (без id и created_at);
  SELECT (id, operation_key, decision, params, created_at) — для ON CONFLICT, RETURNING
  и прошлого результата; USAGE panel_audit_id_seq.
- app_bot: SELECT, INSERT, UPDATE, DELETE panel_dialogs; остальным ролям на неё — ничего.
- audit_reader: SELECT panel_audit.
UPDATE, DELETE и TRUNCATE на panel_whitelist и panel_audit не выданы никому; у app_api
и app_projector прав на три таблицы нет.
Права по умолчанию и общая роль не используются. Роли создаются, если их нет (как в 0022).
downgrade: DROP индексов и трёх таблиц (права уходят с таблицами, журнал удаляется);
роли не удаляются.
Таблиц после миграции — 27.
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0025_panel_core"
down_revision: str | None = "0024_tone_dry"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

WHITELIST = "panel_whitelist"
AUDIT = "panel_audit"
DIALOGS = "panel_dialogs"
INDEX = "panel_audit_executed_key_uq"
DIALOGS_INDEX = "panel_dialogs_active_uq"
# Замена NULL в уникальном индексе panel_dialogs: мастер без участника.
NO_PID = "00000000-0000-0000-0000-000000000000"
ROLES: tuple[str, ...] = ("app_bot", "audit_reader")

# 11 значений канона (17-99 audit, block_17_patch) + dialog_expired и stub_not_ready.
DECISIONS: tuple[str, ...] = (
    "executed",
    "rejected",
    "ignored",
    "stale_state_reject",
    "dialog_timeout",
    "place_attempted",
    "role_denied",
    "auto_ban_blocked",
    "wizard_preempted_by_owner",
    "send_blocked_hard_ban",
    "send_blocked_erased",
    "dialog_expired",
    "stub_not_ready",
)
_DECISIONS_SQL = ", ".join(f"'{decision}'" for decision in DECISIONS)

# (имя, условие); раздел 8 карточки panel-core-db; NULL обработан явно.
WHITELIST_CHECKS: tuple[tuple[str, str], ...] = (
    ("ck_panel_whitelist_tg_user_id", "tg_user_id IS NOT NULL AND tg_user_id > 0"),
    ("ck_panel_whitelist_role", "role IS NOT NULL AND role IN ('owner')"),
    ("ck_panel_whitelist_added_by", "added_by IS NOT NULL AND added_by > 0"),
)

AUDIT_CHECKS: tuple[tuple[str, str], ...] = (
    ("ck_panel_audit_actor_id", "actor_id IS NOT NULL AND actor_id > 0"),
    ("ck_panel_audit_actor_role", "actor_role IS NULL OR actor_role IN ('owner')"),
    ("ck_panel_audit_cmd", "cmd IS NOT NULL AND char_length(cmd) BETWEEN 1 AND 64"),
    ("ck_panel_audit_params", "params IS NOT NULL AND jsonb_typeof(params) = 'object'"),
    (
        "ck_panel_audit_dialog_id",
        "dialog_id IS NULL OR char_length(dialog_id) BETWEEN 1 AND 64",
    ),
    (
        "ck_panel_audit_decision",
        f"decision IS NOT NULL AND decision IN ({_DECISIONS_SQL})",
    ),
    ("ck_panel_audit_reason", "reason IS NULL OR char_length(reason) BETWEEN 1 AND 500"),
    (
        "ck_panel_audit_operation_key",
        "operation_key IS NULL OR char_length(operation_key) BETWEEN 1 AND 128",
    ),
    ("ck_panel_audit_schema_version", "schema_version IS NOT NULL AND schema_version >= 1"),
    (
        "ck_panel_audit_compensates",
        "compensates IS NULL OR char_length(compensates) BETWEEN 1 AND 128",
    ),
    (
        "ck_panel_audit_executed",
        "decision IS NOT NULL AND (decision <> 'executed' "
        "OR (actor_role IS NOT NULL AND operation_key IS NOT NULL))",
    ),
)

# З2 и З3 ШТАБа 28.12; dialog_id — 17-99 dialog_id_short (12–16 знаков base62);
# schema_version, expected_state — 17-99 callback_payload_redesign.
DIALOGS_CHECKS: tuple[tuple[str, str], ...] = (
    (
        "ck_panel_dialogs_dialog_id",
        "dialog_id IS NOT NULL AND char_length(dialog_id) BETWEEN 12 AND 16 "
        "AND dialog_id ~ '^[0-9A-Za-z]+$'",
    ),
    ("ck_panel_dialogs_actor_id", "actor_id IS NOT NULL AND actor_id > 0"),
    ("ck_panel_dialogs_cmd", "cmd IS NOT NULL AND char_length(cmd) BETWEEN 1 AND 64"),
    ("ck_panel_dialogs_step", "step IS NOT NULL AND step >= 0"),
    ("ck_panel_dialogs_params", "params IS NOT NULL AND jsonb_typeof(params) = 'object'"),
    ("ck_panel_dialogs_schema_version", "schema_version IS NOT NULL AND schema_version >= 1"),
    (
        "ck_panel_dialogs_expected_state",
        "expected_state IS NOT NULL AND jsonb_typeof(expected_state) = 'object'",
    ),
    (
        "ck_panel_dialogs_nonce",
        "nonce IS NOT NULL AND char_length(nonce) BETWEEN 1 AND 8 "
        "AND nonce ~ '^[0-9A-Za-z]+$'",
    ),
    (
        "ck_panel_dialogs_expires_at",
        "expires_at IS NOT NULL AND created_at IS NOT NULL AND expires_at > created_at",
    ),
)

# (право, объект, роль); одна строка — одно (колоночное) право.
PRIVILEGES: tuple[tuple[str, str, str], ...] = (
    ("SELECT", "TABLE panel_whitelist", "app_bot"),
    (
        "INSERT (actor_id, actor_role, cmd, pid, params, dialog_id, decision, reason, "
        "operation_key, schema_version, compensates)",
        "TABLE panel_audit",
        "app_bot",
    ),
    (
        "SELECT (id, operation_key, decision, params, created_at)",
        "TABLE panel_audit",
        "app_bot",
    ),
    ("USAGE", "SEQUENCE panel_audit_id_seq", "app_bot"),
    ("SELECT", "TABLE panel_audit", "audit_reader"),
    ("SELECT", "TABLE panel_dialogs", "app_bot"),
    ("INSERT", "TABLE panel_dialogs", "app_bot"),
    ("UPDATE", "TABLE panel_dialogs", "app_bot"),
    ("DELETE", "TABLE panel_dialogs", "app_bot"),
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
    op.create_table(
        WHITELIST,
        # autoincrement=False: иначе SQLAlchemy создаст последовательность.
        sa.Column("tg_user_id", sa.BigInteger(), primary_key=True, autoincrement=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("added_by", sa.BigInteger(), nullable=False),
        sa.Column(
            "added_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("tg_user_id", name="panel_whitelist_pkey"),
        *(sa.CheckConstraint(condition, name=name) for name, condition in WHITELIST_CHECKS),
    )
    op.create_table(
        AUDIT,
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("actor_id", sa.BigInteger(), nullable=False),
        sa.Column("actor_role", sa.Text(), nullable=True),
        sa.Column("cmd", sa.Text(), nullable=False),
        sa.Column("pid", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "params",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("dialog_id", sa.Text(), nullable=True),
        sa.Column("decision", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("operation_key", sa.Text(), nullable=True),
        sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column("compensates", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="panel_audit_pkey"),
        *(sa.CheckConstraint(condition, name=name) for name, condition in AUDIT_CHECKS),
    )
    op.create_index(
        INDEX,
        AUDIT,
        ["operation_key"],
        unique=True,
        postgresql_where=sa.text("decision = 'executed'"),
    )
    op.create_table(
        DIALOGS,
        sa.Column("dialog_id", sa.Text(), primary_key=True),
        sa.Column("actor_id", sa.BigInteger(), nullable=False),
        sa.Column("cmd", sa.Text(), nullable=False),
        sa.Column("pid", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("step", sa.SmallInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "params",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column(
            "expected_state",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("nonce", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("dialog_id", name="panel_dialogs_pkey"),
        *(sa.CheckConstraint(condition, name=name) for name, condition in DIALOGS_CHECKS),
    )
    op.create_index(
        DIALOGS_INDEX,
        DIALOGS,
        ["actor_id", "cmd", sa.text(f"COALESCE(pid, '{NO_PID}'::uuid)")],
        unique=True,
    )
    for role in ROLES:
        _create_role_if_missing(role)
    for privilege, target, role in PRIVILEGES:
        op.execute(f"GRANT {privilege} ON {target} TO {role}")


def downgrade() -> None:
    op.drop_index(DIALOGS_INDEX, table_name=DIALOGS)
    op.drop_table(DIALOGS)
    op.drop_index(INDEX, table_name=AUDIT)
    op.drop_table(AUDIT)
    op.drop_table(WHITELIST)
