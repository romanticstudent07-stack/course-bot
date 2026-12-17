# outbox-sql-1 — общий модуль для _INSERT_OUTBOX (долг #217)

## 1. Паспорт
- Режим Р1, Агент Sonnet 5. Оценка 150–250 кр. (ориентиры #394 — 219, #396 — 209).
- Ветка: refactor/outbox-sql-1. Заголовок PR: «outbox-sql-1: _INSERT_OUTBOX в app/outbox_sql.py (долг #217)».
- Основание: коммент ШТАБа в PR #217 («support.py импортирует приватный notify_ops._INSERT_OUTBOX — вынести в общий модуль»). Код @1027378 сверен ШТАБом.
- Правило К — docs/process/CANON-CHECK.md. Канон и поведение не меняются: SQL тот же, символ за символом.

## 2. Решение [ШТАБ-тех]
SQL переезжает в новый модуль app/outbox_sql.py под именем INSERT_OUTBOX. notify_ops.py и support.py импортируют его как `_INSERT_OUTBOX`. Поэтому notify_ladder.py (notify_ops._INSERT_OUTBOX), test_notify_ops.py:328 и test_support_db.py t11 (monkeypatch support._INSERT_OUTBOX) не меняются.

## 3. Новый файл apps/api/app/outbox_sql.py (целиком, кончается одним \n)
```python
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
```

## 4. Правки (точные замены; каждая строка «найти» — ровно 1 раз)
П1. apps/api/app/notify_ops.py — найти:
```python
from app.participant_lock import lock_participant
```
Заменить:
```python
from app.outbox_sql import INSERT_OUTBOX as _INSERT_OUTBOX
from app.participant_lock import lock_participant
```

П2. apps/api/app/notify_ops.py — удалить блок (вместе с одной пустой строкой перед ним; после удаления между предыдущим `)` и `@dataclass` остаются ровно две пустые строки):
```python

# Без возврата строк: у app_projector нет SELECT на outbox (миграция 0009).
# tx_id — xid8 NOT NULL без DEFAULT; pg_current_xact_id() — номер транзакции, не время.
_INSERT_OUTBOX = text(
    """
    INSERT INTO outbox (aggregate_id, event_type, payload, tx_id)
    VALUES (:aggregate_id, :event_type, CAST(:payload AS jsonb), pg_current_xact_id())
    """
)
```
Импорт `text` в notify_ops.py не трогать (он нужен другим SQL).

П3. apps/api/app/routers/support.py — найти:
```python
from app.notify_ops import _INSERT_OUTBOX
```
Заменить:
```python
from app.outbox_sql import INSERT_OUTBOX as _INSERT_OUTBOX
```

П4. apps/api/tests/test_support_db.py — дописать в конец (после t17 две пустые строки; файл кончается одним \n):
```python
# t18 (outbox-sql-1)
def test_insert_outbox_shared():
    from app import notify_ops, outbox_sql

    assert support._INSERT_OUTBOX is outbox_sql.INSERT_OUTBOX
    assert notify_ops._INSERT_OUTBOX is outbox_sql.INSERT_OUTBOX
```

## 5. Задетые тесты (правило «Т») — нет
notify_ladder.py:270, :304 и test_notify_ops.py:328 обращаются к notify_ops._INSERT_OUTBOX — имя остаётся. t11 подменяет support._INSERT_OUTBOX — имя остаётся. day.py:221 — только комментарий. Сверено ШТАБом по выводу Git Bash @1027378.

## 6. Проверка
bash tools/check.sh api — 1 прогон. t18 без БД — должен пройти в sandbox.
Упал тест вне списка → не чинить, стоп, имя и ошибка — в ИТОГ.

## 7. Запрещено
Всё, кроме §3 и П1–П4; другие файлы (notify_ladder.py, day.py, test_notify_ops.py — не трогать); менять текст SQL; новые зависимости; AGENT-BRIEF §3; heredoc.

## 8. Выкат
api — в общую очередь (PLAN §4); миграции нет, живой проверки нет.
