"""Тест-сверка трёх копий SQL паузы (долг п.7.1, SHTAB-DEBTS-2 §7).

«Этап занят» (Р10) и «конец прошлой паузы» есть в pause_ops, projector и routers/pause.
Условия WHERE должны совпадать; параметры :s/:r и :stage/:restart приводятся к одному виду.
"""

import re

from app import pause_ops, projector
from app.routers import pause as pause_router

_ALIAS = {"s": "stage", "r": "restart"}


def _where(clause) -> str:
    sql = " ".join(clause.text.split())
    where = sql.split("WHERE", 1)[1].strip().rstrip(")").strip()
    return re.sub(r":(\w+)", lambda m: ":" + _ALIAS.get(m.group(1), m.group(1)), where)


def test_stage_taken_where_same_in_three_copies():
    copies = [
        pause_ops._STAGE_TAKEN,
        projector._SELECT_STAGE_TAKEN,
        pause_router._STAGE_TAKEN_SQL,
    ]
    found = {_where(c) for c in copies}
    assert len(found) == 1, found


def test_last_pause_end_where_same_in_three_copies():
    copies = [
        pause_ops._LAST_END,
        projector._SELECT_LAST_PAUSE_END,
        pause_router._LAST_END_SQL,
    ]
    found = {_where(c) for c in copies}
    assert len(found) == 1, found
    assert all("max(ended_at)" in c.text for c in copies)
