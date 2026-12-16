# tests-debt-1c — тесты-долги ревью #293 (a4: cancel / resume) и A2 «упавший _rollback»

## 1. Паспорт
- id: tests-debt-1c. Заголовок PR — общий с 1b: «tests-debt-1b/1c: тесты-долги ревью #284, #286, #293 (паузы, IDEMPOTENCY_CONFLICT)».
- Ветка Агента: test/tests-debt-1b — та же, что у 1b: один промпт, один PR. Режим: Р1, Агент Sonnet 5 (решение Автора 14.12).
- Зависит от: нет (якоря независимы от 1b). Пункт A2 «упавший _rollback и второе соединение пула» перенесён сюда из 1b: 1b не влезал в 150 строк.
## 2. Цель
Закрыть долг a4 (SHTAB-DEBTS-2.md:55 @312c831; ревью #293) и пункт A2 «упавший _rollback» тестами; каждый пункт — отдельный тест. Код приложения и миграции не меняются.
## 3. Решения Автора — как в tests-debt-1b §3.
## 4. Выдержки (apps/api/app/routers/pause.py @312c831; К-2 п.5 — «как сейчас»)
- PauseTargetIn: «pause_id: int = Field(ge=1)» → pause_id=0 — 422 VALIDATION_ERROR.
- _finish_pause, шаг 2: ключ pause_op:{pid}:{op}; «if key_row.params_hash != h:» → «raise _OpIdConflict(pid, op, op_kind)», op_kind OP_KIND_CANCEL = "pause_cancel" / OP_KIND_RESUME = "pause_resume"; NULL != h — тоже коллизия.
- Шаг 5 (после шага 2): маркер own_key(pid, target.id) — day_keys.key_pause_cancel / key_pause_resume, «ON CONFLICT DO NOTHING RETURNING key»; при коллизии до него не доходит.
- _run: «_rollback(session)» → «saved = record_security_event(session.get_bind(), …)» → лог «"%s: tg_user_id=%s status=IDEMPOTENCY_CONFLICT audit=%s"», name "pause/cancel" / "pause/resume", "ok" if saved else "failed" → 409 при любом saved. _rollback: «with suppress(Exception): session.rollback()».
- record_security_event (apps/api/app/security_events.py): своё соединение пула и своя транзакция (engine.begin()); отказ → False.
## 5. ЧТО ПРОЧИТАТЬ — как в tests-debt-1b §5; apps/api/tests/test_pause_api.py (4 857 Б) — можно целиком.
## 6. Файлы
- Изменить: apps/api/tests/test_pause_api_db.py и apps/api/tests/test_pause_api.py (только добавление). Скрипт вне репо: /home/user/webapp/.tmp/tests_debt_1c.py.
## 7. Контракт и 8. БД — не меняются, миграций нет.
## 9. Тесты
Скрипт (файл создать редактором, не heredoc): сначала обе проверки, потом запись. (1) test_pause_api_db.py: n = число строк, равных якорю 9.1 целиком; n != 1 → print(n), выход 1. (2) test_pause_api.py кончается строкой «    assert r.json()["code"] == "TG_INIT_MISSING"» и "\n"; нет → print("конец файла не тот"), выход 1. Обе прошли → блок 9.1 и две пустые строки перед строкой якоря; в конец test_pause_api.py — "\n\n" + блок 9.2 + "\n"; print("вставлено: 2"). Запуск: python3 /home/user/webapp/.tmp/tests_debt_1c.py.
Якорь 9.1 — строка целиком (якорь: 1 раз, сверено по файлу @312c831):
# ============================ pause-move-1a1: перенос паузы ============================
----- БЛОК 9.1 НАЧАЛО -----
_A4_CALL = {"cancel": _cancel, "resume": _resume}


def _a4_target(client, engine, user_id: int, action: str) -> tuple[uuid.UUID, int]:
    pid = _participant(client, engine, user_id)
    if action == "cancel":
        return pid, _request(client, user_id).json()["pause"]["id"]
    return pid, _pause_row(engine, pid, "active", NOW - timedelta(hours=9))


@pytest.mark.parametrize(("user_id", "action"), [(8874, "cancel"), (8875, "resume")])
def test_target_op_key_null_hash_409(client, db_engine, user_id, action):
    # a4: ключ pause_op с NULL params_hash → 409, op_kind pause_cancel / pause_resume
    pid, pause_id = _a4_target(client, db_engine, user_id, action)
    op = str(uuid.uuid4())
    _key(db_engine, day_keys.key_pause_op(pid, op), day_keys.KIND_PAUSE_OP)
    r = _A4_CALL[action](client, user_id, pause_id, op=op)
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "IDEMPOTENCY_CONFLICT"
    assert _security_events(db_engine, pid) == [("client_op_id_conflict", f"pause_{action}", op)]


@pytest.mark.parametrize(("user_id", "action"), [(8876, "cancel"), (8877, "resume")])
def test_target_audit_failed_still_409(client, db_engine, monkeypatch, user_id, action):
    # a4: record_security_event=False → всё равно 409
    pid, pause_id = _a4_target(client, db_engine, user_id, action)
    op = str(uuid.uuid4())
    assert _A4_CALL[action](client, user_id, pause_id, op=op).status_code == 202
    monkeypatch.setattr(pause, "record_security_event", lambda *a, **k: False)
    r = _A4_CALL[action](client, user_id, pause_id + 1, op=op)
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "IDEMPOTENCY_CONFLICT"
    assert _security_events(db_engine, pid) == []


@pytest.mark.parametrize(
    ("user_id", "action", "saved", "word"),
    [(8878, "cancel", True, "ok"), (8879, "resume", False, "failed")],
)
def test_target_conflict_log_audit(
    client, db_engine, monkeypatch, caplog, user_id, action, saved, word
):
    # a4: строка лога audit= при коллизии; pid, op и pause_id в логе нет
    pid, pause_id = _a4_target(client, db_engine, user_id, action)
    op = str(uuid.uuid4())
    assert _A4_CALL[action](client, user_id, pause_id, op=op).status_code == 202
    monkeypatch.setattr(pause, "record_security_event", lambda *a, **k: saved)
    caplog.set_level(logging.INFO, logger=LOGGER)
    assert _A4_CALL[action](client, user_id, pause_id + 1, op=op).status_code == 409
    line = f"pause/{action}: tg_user_id={user_id} status=IDEMPOTENCY_CONFLICT audit={word}"
    records = [x.getMessage() for x in caplog.records if x.name == LOGGER]
    assert line in records
    joined = "\n".join(records)
    for word_ in (str(pid), op, "pause_id="):
        assert word_ not in joined


@pytest.mark.parametrize(
    ("user_id", "action", "first"), [(8880, "cancel", "resume"), (8881, "resume", "cancel")]
)
def test_target_conflict_no_marker(client, db_engine, user_id, action, first):
    # a4: после 409 коллизии нет маркера pause_cancel / pause_resume
    pid = _participant(client, db_engine, user_id)
    ids = {
        "cancel": _request(client, user_id).json()["pause"]["id"],
        "resume": _pause_row(db_engine, pid, "active", NOW - timedelta(hours=9)),
    }
    op = str(uuid.uuid4())
    assert _A4_CALL[first](client, user_id, ids[first], op=op).status_code == 202
    r = _A4_CALL[action](client, user_id, ids[action], op=op)
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "IDEMPOTENCY_CONFLICT"
    marker = day_keys.key_pause_cancel if action == "cancel" else day_keys.key_pause_resume
    assert not _key_exists(db_engine, marker(pid, ids[action]))


def test_conflict_audit_when_rollback_fails(client, db_engine, monkeypatch):
    # A2 (из 1b): упавший _rollback и второе соединение пула — аудит записан, 409
    pid = _participant(client, db_engine, 8873)
    op = str(uuid.uuid4())
    assert _request(client, 8873, op=op).status_code == 201
    failed: list[str] = []
    original = pause._rollback

    def rollback(session):
        def boom():
            failed.append("rollback")
            raise RuntimeError("rollback failed")

        session.rollback = boom  # только у этого экземпляра и на один вызов
        try:
            original(session)
        finally:
            del session.rollback

    monkeypatch.setattr(pause, "_rollback", rollback)
    r = _request(client, 8873, days=5, op=op)
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "IDEMPOTENCY_CONFLICT"
    assert failed == ["rollback"]
    assert _security_events(db_engine, pid) == [("client_op_id_conflict", "pause_request", op)]
----- БЛОК 9.1 КОНЕЦ -----
Блок 9.2 — в конец apps/api/tests/test_pause_api.py (якорь — конец файла, проверка скрипта (2); строка «def test_no_init_data_without_body_is_401(api_client, path):» — 1 раз):
----- БЛОК 9.2 НАЧАЛО -----
@pytest.mark.parametrize("path", ["/pause/cancel", "/pause/resume"])
def test_target_pause_id_zero_is_422(api_client, path):
    # a4: pause_id=0 → 422 (PauseTargetIn: Field(ge=1))
    headers = {INIT_DATA_HEADER: _init(8806), "X-Client-Op-Id": str(uuid.uuid4())}
    r = api_client.post(PREFIX + path, json={"pause_id": 0}, headers=headers)
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "VALIDATION_ERROR"
----- БЛОК 9.2 КОНЕЦ -----
Пункт долга → тест: pause_id=0 в 422 — test_target_pause_id_zero_is_422; pause_op с NULL → 409 — test_target_op_key_null_hash_409; record_security_event=False → 409 — test_target_audit_failed_still_409; строка лога audit= — test_target_conflict_log_audit; нет маркера после 409 — test_target_conflict_no_marker; A2 упавший _rollback и второе соединение пула — test_conflict_audit_when_rollback_fails.
Цели: bash tools/check.sh api. Только CI: тесты блока 9.1 (нужен DATABASE_URL); CI Агент не ждёт (А-CI).
Стоп (в ИТОГ, не чинить): тест упал — код приложения не трогать, тест не подгонять; test_conflict_audit_when_rollback_fails завис или упал по таймауту пула — стоп, ИТОГ; одна ошибка дважды — стоп.
## Задетые тесты (правило «Т»)
- apps/api/tests/test_pause_api_db.py (блок 9.1) и apps/api/tests/test_pause_api.py (блок 9.2) — только добавление; существующие тесты и conftest.py не меняются.
## 10. Живые проверки — нет: только тесты.
## 11. Запреты — как в tests-debt-1b §11.
## 12. Критерии готовности — блоки 9.1 и 9.2 без отличий (скрипт: «вставлено: 2»); check.sh api зелёный; в diff только добавленные строки двух файлов.
## 13. Оценка — часы Автора: промпт и мерж (общий с 1b); кредиты не считаются — оценку и стоп даёт ШТАБ в промпте.
## 14. РЕВЬЮЕР — нет: только тесты, чувствительные области не меняются (решил ШТАБ, К-5).
## Канон и решения — (а) канон по К-2 не сверялся, основание — код pause.py и security_events.py @312c831; (г) правок канона нет.
