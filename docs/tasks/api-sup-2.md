# api-sup-2 — Retry-After ≤ 30, суррогат в тексте, 4 теста (долг РЕВЬЮЕРА #217)

## 1. Паспорт
- Режим Р1, Агент Sonnet 5. Оценка 300–450 кр. (ориентир #382: Sonnet 250–400 / 238). Стоп: остаток ≥ 675.
- Ветка: fix/api-sup-2. Заголовок PR: «api-sup-2: Retry-After ≤ 30, суррогат → 422, тесты t14–t17 (долг #217)».
- Основание: коммент ШТАБа в PR #217 («В долг „тесты“»); код @5c08b5b сверен ШТАБом.
- Правило К — docs/process/CANON-CHECK.md. Канон не меняется: контракт «Retry-After (целое 1…30)» — докстринг support.py:18.

## 2. Причина
now() в Postgres — время начала транзакции. Запрос, ждавший замок participant:pid, видит max(created_at) позже своего now(): elapsed < 0 → Retry-After > 30.
Одиночный суррогат (\ud800 в JSON) проходит check_body и падает при записи в БД (не SQLAlchemyError → возможен 500).

## 3. Правки apps/api/app/routers/support.py (точные замены, каждая строка «найти» — 1 раз)
П1. Найти:
     len(text.strip()) < 2, len(text) > 2000 или NUL в тексте → 422 SUPPORT_TEXT_INVALID;
Заменить:
     len(text.strip()) < 2, len(text) > 2000, NUL или одиночный суррогат в тексте → 422 SUPPORT_TEXT_INVALID;

П2. Найти строку `def check_body(body: SupportQuestionIn) -> str:` и вставить ПЕРЕД ней (после — две пустые строки):
```python
def _utf8_ok(value: str) -> bool:
    """False, если в строке одиночный суррогат UTF-16: такой текст в БД не записать."""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True
```

П3. Найти:
```python
        or "\x00" in body.text
    ):
```
Заменить:
```python
        or "\x00" in body.text
        or not _utf8_ok(body.text)
    ):
```

П4. Найти:
```python
            retry_after = max(1, math.ceil(SUPPORT_MIN_INTERVAL_S - elapsed))
```
Заменить:
```python
            retry_after = min(
                SUPPORT_MIN_INTERVAL_S, max(1, math.ceil(SUPPORT_MIN_INTERVAL_S - elapsed))
            )
```

## 4. Правки apps/api/tests/test_support_db.py
Т1. Найти: `Тесты t1–t13 карточки api-sup-1 §9. tg_user_id 4301–4399. outbox фикстура db_engine не`
Заменить: `Тесты t1–t13 карточки api-sup-1 §9, t14–t17 — api-sup-2. tg_user_id 4301–4399. outbox фикстура db_engine не`

Т2. Импорты. Найти:
```python
import json
import logging
import uuid

from sqlalchemy import text
```
Заменить:
```python
import json
import logging
import threading
import uuid

from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
```
Найти: `from tests.conftest import _database_url, grant_access, valid_init_data`
Заменить: `from tests.conftest import _database_url, grant_access, valid_init_data, wait_for_lock_waiter`

Т3. Найти: `BODY = {"topic_code": "s3", "text": QUESTION}` и вставить ПОСЛЕ неё:
```python
LOCK_SQL = text("SELECT pg_advisory_xact_lock(hashtext('participant:' || CAST(:pid AS text)))")
```

Т4. Дописать в конец файла (после t13: пустые строки — две; файл кончается одним \n):
```python
# t14
def test_retry_after_capped_at_interval(db_api_client, db_engine):
    pid = _first_launch(db_api_client, 4314)
    assert _post(db_api_client, 4314).status_code == 201
    with db_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE support_questions SET created_at = created_at + interval '10 seconds' "
                "WHERE pid = :p"
            ),
            {"p": uuid.UUID(pid)},
        )
    r = _post(db_api_client, 4314)
    assert r.status_code == 429, r.text
    assert r.headers["Retry-After"] == "30"


# t15
def test_surrogate_text_rejected(db_api_client, db_engine):
    pid = _first_launch(db_api_client, 4315)
    headers = {
        INIT_DATA_HEADER: _init(4315),
        "X-Client-Op-Id": str(uuid.uuid4()),
        "Content-Type": "application/json",
    }
    raw = '{"topic_code": "s3", "text": "ab\\ud800cd"}'
    r = db_api_client.post(URL, content=raw, headers=headers)
    assert r.status_code == 422, r.text
    assert r.json()["code"] in ("VALIDATION_ERROR", "SUPPORT_TEXT_INVALID")
    assert _questions(db_engine, pid) == 0


# t16
def test_commit_failure_503(db_api_client, db_engine, monkeypatch):
    pid = _first_launch(db_api_client, 4316)

    def _boom(self):
        raise OperationalError("COMMIT", None, Exception("boom"))

    monkeypatch.setattr(Session, "commit", _boom)
    r = _post(db_api_client, 4316)
    assert r.status_code == 503, r.text
    assert r.json()["code"] == "SERVICE_UNAVAILABLE"
    assert _questions(db_engine, pid) == 0
    assert _outbox(db_engine, pid) == []


# t17
def test_parallel_same_pid_one_question(db_api_client, db_engine):
    pid = _first_launch(db_api_client, 4317)
    results = []
    with db_engine.connect() as conn:
        trans = conn.begin()
        backend = conn.execute(text("SELECT pg_backend_pid()")).scalar_one()
        conn.execute(LOCK_SQL, {"pid": pid})
        threads = [
            threading.Thread(target=lambda: results.append(_post(db_api_client, 4317)))
            for _ in range(2)
        ]
        for t in threads:
            t.start()
        assert wait_for_lock_waiter(db_engine, backend)
        trans.rollback()
    for t in threads:
        t.join(15)
    assert sorted(r.status_code for r in results) == [201, 429], [r.text for r in results]
    limited = next(r for r in results if r.status_code == 429)
    assert 1 <= int(limited.headers["Retry-After"]) <= 30
    assert _questions(db_engine, pid) == 1
    assert len(_outbox(db_engine, pid)) == 1
```

## 5. Задетые тесты (правило «Т») — нет
t11 подменяет support._INSERT_OUTBOX — импорт не меняется; t12 ждёт 429 в логе — путь тот же; t13 — константы не меняются. Сверено ШТАБом @5c08b5b.

## 6. Проверка
bash tools/check.sh api — 1 прогон. t14–t17 с БД в sandbox пропустятся (skip) — это норма, их проверит CI.
Упал тест вне списка или t14–t17 в CI → не чинить, стоп, имя и ошибка — в ИТОГ.

## 7. Запрещено
Всё, кроме П1–П4 и Т1–Т4; другие файлы; новые помощники и зависимости; вынос _INSERT_OUTBOX (отдельный долг); AGENT-BRIEF §3; heredoc.

## 8. Выкат
api — в общую очередь (PLAN §4), миграции нет, живой проверки нет.
