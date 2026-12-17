"""Общий SQL записи в outbox (вынесен из notify_ops, outbox-sql-1, долг #217).

Импортируют notify_ops и routers/support как _INSERT_OUTBOX: имя сохранено для
notify_ladder и тестов (monkeypatch support._INSERT_OUTBOX).
"""
from __future__ import annotations

from sqlalchemy import text

# Без возврата строк: у app_projector нет SELECT на outbox (миграция 0009).
# tx_id — xid8 NOT NULL без DEFAULT; pg_current_xact_id() — номер транзакции, не время.
INSERT_OUTBOX = text(
    """
    INSERT INTO outbox (aggregate_id, event_type, payload, tx_id)
    VALUES (:aggregate_id, :event_type, CAST(:payload AS jsonb), pg_current_xact_id())
    """
)
