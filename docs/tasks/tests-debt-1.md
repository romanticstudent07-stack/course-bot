# tests-debt-1 — тесты-долги ревью #284, #286, #293 (api)

Основание: docs/process/SHTAB-DEBTS-2.md §7, строка «Мелкая задача тестов» (A1 — ревью #284, A2 — #286, a4 — #293). Код сверен ШТАБом @10afa90.
Режим: Р1 «Агент-исполнитель», модель Sonnet 5 (SHTAB-DEBTS §0, 27.11: мелочи кода — Sonnet, пока кредиты сгорают 18-го).
Область: только apps/api/tests. Код приложения не меняется.
Правило К — docs/process/CANON-CHECK.md. Канон не задет: тесты фиксируют уже принятое поведение (по коду: app/security_events.py, migrations 0022, routers/pause.py — docstring и _run).

## 1. В работе
- A1: caplog при нарушении CHECK; отказ TRUNCATE для app_bot/app_projector; отказ UPDATE/DELETE/TRUNCATE для audit_reader; граница 64; op_kind 65; pid NULL.
- A2: коллизия при params_hash NULL; в логе IDEMPOTENCY_CONFLICT нет pid, op, start_date; start_date на границе поясов в POST.
- a4: pause_id=0 → 422; ключ pause_op с NULL params_hash → 409 (cancel/resume); record_security_event=False → 409; строка лога audit=; после 409 по коллизии маркера pause_cancel/pause_resume нет.

## 2. Остаётся в долге (SHTAB-DEBTS-2 §7) — не делать
- A2 «tz None»: ШТАБ не проверил, может ли participant_state.tz быть NULL, и не видел DEFAULT_TZ.
- A2 «гонка шага 6»: без потоков — только подмена _OPEN_SQL, но тогда шаг 5 может ответить stage_taken (код отказа ШТАБом не сверен).
- A2 «упавший _rollback и второе соединение пула»: не тест по образцу.

## 3. Тесты (готовый код; вставлять как есть)

### 3.1 apps/api/tests/test_db_roles_0022.py
а) В PRIVILEGE_CHECKS_0022 сразу после строки `("audit-insert", _any("audit_reader", "INSERT"), False),` добавить:
```python
    ("audit-update", _any("audit_reader", "UPDATE"), False),
    ("audit-delete", _table("audit_reader", "DELETE"), False),
    ("audit-truncate", _table("audit_reader", "TRUNCATE"), False),
```
б) Строку
```python
    *((f"{r}-delete", _table(r, "DELETE"), False) for r in ("app_bot", "app_projector")),
```
заменить на:
```python
    *(
        (f"{r}-{v.lower()}", _table(r, v), False)
        for r in ("app_bot", "app_projector")
        for v in ("DELETE", "TRUNCATE")
    ),
```
в) В BAD_VALUES сразу после строки `("op-kind-empty", "op_kind", ""),` добавить:
```python
    ("op-kind-65", "op_kind", "x" * 65),
    ("pid-null", "pid", None),
```
г) Сразу после функции test_checks_0022 (до блока «5. ПОСЛЕДНИМ») добавить:
```python
def test_bounds_64_accepted_0022(db_engine):
    pid = uuid.uuid4()
    params = {**GOOD, "pid": pid, "op_kind": "k" * 64, "client_op_id": "o" * 64}
    with db_engine.begin() as conn:
        conn.execute(OWNER_INSERT, params)
    assert _count(db_engine, pid) == 1
```

### 3.2 apps/api/tests/test_security_events.py — дописать в конец
```python
def test_record_check_violation_logs_class_only(db_engine, caplog):
    caplog.set_level(logging.ERROR, logger="app.security_events")
    pid = uuid.uuid4()
    op = "y" * 65
    assert _record(db_engine, pid, op=op) is False
    errors = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
    assert "security_event_write_failed (IntegrityError)" in errors
    assert str(pid) not in caplog.text
    assert "pause_start" not in caplog.text
    assert op not in caplog.text
```

### 3.3 apps/api/tests/test_pause_api.py
В _TARGET_CASES после строки `("pause_id_str", "v4", {"pause_id": "x"}),` добавить:
```python
    ("pause_id_zero", "v4", {"pause_id": 0}),
```

### 3.4 apps/api/tests/test_pause_api_db.py — дописать в конец
```python


# ============================ tests-debt-1 (ревью #286, #293) ============================


EDGE = datetime(2026, 11, 20, 21, 30, tzinfo=timezone.utc)  # 21.11 00:30 МСК; по UTC ещё 20.11


def _log(caplog) -> str:
    return "\n".join(r.getMessage() for r in caplog.records if r.name == LOGGER)


def test_request_key_null_hash_conflict(client, db_engine):
    pid = _participant(client, db_engine, 8880)
    op = str(uuid.uuid4())
    _key(db_engine, day_keys.key_pause_request(pid, op), day_keys.KIND_PAUSE_REQUEST)
    r = _request(client, 8880, op=op)
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "IDEMPOTENCY_CONFLICT"
    assert _security_events(db_engine, pid) == [("client_op_id_conflict", "pause_request", op)]
    assert _rows(db_engine, pid) == []


def test_conflict_log_has_no_pid_op_start_date(client, db_engine, caplog):
    pid = _participant(client, db_engine, 8881)
    op = str(uuid.uuid4())
    assert _request(client, 8881, op=op).status_code == 201
    caplog.set_level(logging.INFO, logger=LOGGER)
    r = _request(client, 8881, days=5, op=op)
    assert r.status_code == 409, r.text
    joined = _log(caplog)
    assert "pause/request: tg_user_id=8881 status=IDEMPOTENCY_CONFLICT audit=ok" in joined
    for word in (str(pid), op, TOMORROW.date().isoformat(), TZ):
        assert word not in joined


def test_request_start_date_tz_edge(client, db_engine):
    from main import app

    app.dependency_overrides[pause.get_now] = lambda: EDGE
    _participant(client, db_engine, 8882)
    _refused(_request(client, 8882, start_date="2026-11-21"), "start_date_passed")
    r = _request(client, 8882, start_date="2026-11-22")
    assert r.status_code == 201, r.text
    start_at = datetime.fromisoformat(r.json()["pause"]["start_at"].replace("Z", "+00:00"))
    assert start_at == datetime(2026, 11, 21, 21, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("user_id", "path", "op_kind"),
    [(8883, "/pause/cancel", "pause_cancel"), (8884, "/pause/resume", "pause_resume")],
    ids=["cancel", "resume"],
)
def test_target_key_null_hash_conflict(client, db_engine, user_id, path, op_kind):
    pid = _participant(client, db_engine, user_id)
    pause_id = _request(client, user_id).json()["pause"]["id"]
    op = str(uuid.uuid4())
    _key(db_engine, day_keys.key_pause_op(pid, op), day_keys.KIND_PAUSE_OP)
    headers = {**_init(user_id), "X-Client-Op-Id": op}
    r = client.post(PREFIX + path, json={"pause_id": pause_id}, headers=headers)
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "IDEMPOTENCY_CONFLICT"
    assert _security_events(db_engine, pid) == [("client_op_id_conflict", op_kind, op)]
    assert not _key_exists(db_engine, day_keys.key_pause_cancel(pid, pause_id))
    assert not _key_exists(db_engine, day_keys.key_pause_resume(pid, pause_id))


def test_target_audit_failed_still_409_and_log(client, db_engine, monkeypatch, caplog):
    _participant(client, db_engine, 8885)
    pause_id = _request(client, 8885).json()["pause"]["id"]
    op = str(uuid.uuid4())
    assert _cancel(client, 8885, pause_id, op=op).status_code == 202
    monkeypatch.setattr(pause, "record_security_event", lambda *a, **k: False)
    caplog.set_level(logging.INFO, logger=LOGGER)
    r = _cancel(client, 8885, pause_id + 1, op=op)
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "IDEMPOTENCY_CONFLICT"
    assert "pause/cancel: tg_user_id=8885 status=IDEMPOTENCY_CONFLICT audit=failed" in _log(caplog)


def test_target_collision_log_ok_and_no_marker(client, db_engine, caplog):
    pid = _participant(client, db_engine, 8886)
    pause_id = _request(client, 8886).json()["pause"]["id"]
    op = str(uuid.uuid4())
    assert _cancel(client, 8886, pause_id, op=op).status_code == 202
    caplog.set_level(logging.INFO, logger=LOGGER)
    r = _resume(client, 8886, pause_id, op=op)
    assert r.status_code == 409, r.text
    assert "pause/resume: tg_user_id=8886 status=IDEMPOTENCY_CONFLICT audit=ok" in _log(caplog)
    assert not _key_exists(db_engine, day_keys.key_pause_resume(pid, pause_id))
    r = _cancel(client, 8886, pause_id + 1, op=op)
    assert r.status_code == 409, r.text
    assert not _key_exists(db_engine, day_keys.key_pause_cancel(pid, pause_id + 1))
```

## 4. Основания по коду (@10afa90)
- security_events.py: отказ → `logger.error("security_event_write_failed (%s)", type(exc).__name__)`, False; pid/op в лог не идут.
- 0022: CHECK op_kind и client_op_id — 1..64, NOT NULL на pid; права: app_api — INSERT 4 колонок + USAGE seq; audit_reader — SELECT.
- pause.py docstring: request/cancel/resume — ключ есть, params_hash не равен (в том числе NULL) → _OpIdConflict; cancel/resume — тело {"pause_id": int >= 1}, иначе 422.
- pause.py _run: `"%s: tg_user_id=%s status=IDEMPOTENCY_CONFLICT audit=%s"`, "ok"/"failed"; имена "pause/request", "pause/cancel", "pause/resume" — маршруты стр. 890–957.
- test_pause_api_db.py: фикстура client ставит get_now через dependency_overrides, db_api_client их очищает; хелперы _key, _key_exists, _security_events, _rows, _refused; логгер LOGGER = "app.pause".
- day_clock.next_midnight по поясу: 21.11 00:30 МСК → 22.11 00:00 МСК = 2026-11-21T21:00Z.

## 5. Закрывает ШТАБ до промпта (не Агент)
- tg_user_id 8880–8886 свободны в test_pause_api_db.py.
- PauseTargetIn: pause_id с ge=1 (сейчас основание — только docstring).

## 6. Задетые тесты (правило «Т»)
Только 4 файла §3. Существующие тесты не меняются, кроме дописок §3.1 а–в и §3.3 (строки списков). Упал тест вне списка — не чинить, «тест X вне списка» в ИТОГ, стоп.

## 7. Чтение Агента
AGENT-BRIEF.md; docs/decisions/DECISIONS.md; docs/process/CANON-CHECK.md; эта карточка; 4 файла §3 целиком. Код приложения не открывать: выдержки — §4.

## 8. Проверка
bash tools/check.sh api — 1 прогон. Тесты с БД — в CI (в sandbox пропускаются).

## 9. Оценка
По аналогам STATE «Оценка / факт 07–14.12»: 1b-2 #377 — Sonnet 350–500 / 254; 1b-1 #376 — Sonnet / 284. Стоп: остаток ≥ 1,5 × 500 (PLAN §1).

## 10. Запрещено
apps/api/app/**, миграции, apps/bot/**, apps/miniapp/**, docs/**, infra/**, .github/**, зависимости; пункты §2; реальные ID и имена; heredoc.
