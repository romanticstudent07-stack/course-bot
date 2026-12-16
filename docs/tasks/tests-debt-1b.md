# tests-debt-1b — тесты-долги ревью #284, #286 (A2: POST /pause/request)

## 1. Паспорт
- id: tests-debt-1b. Заголовок PR (общий с 1c): «tests-debt-1b/1c: тесты-долги ревью #284, #286, #293 (паузы, IDEMPOTENCY_CONFLICT)».
- Ветка Агента: test/tests-debt-1b — одна на 1b и 1c: один промпт, один PR. Режим: Р1, Агент Sonnet 5 (решение Автора 14.12).
- Зависит от: нет. Пара — docs/tasks/tests-debt-1c.md (a4 и test_pause_api.py; туда же A2 «упавший _rollback» — лимит 150 строк). A1 закрыт PR #380 — не трогать.
## 2. Цель
Закрыть долг A2 (SHTAB-DEBTS-2.md:55 @312c831) тестами POST /pause/request: каждый пункт — отдельный тест. Код приложения и миграции не меняются.
## 3. Решения Автора
- 14.12: исполнитель — Агент Sonnet 5, Р1, только тесты (старт ШТАБа). Ответы на вопросы З1 — решил ШТАБ (К-5).
## 4. Выдержки (apps/api/app/routers/pause.py @312c831; К-2 п.5 — «как сейчас»)
- Шаг 2, _repeat: «if key_row.params_hash != h:» → «raise _OpIdConflict(pid, op, OP_KIND_REQUEST)»: NULL != h — тоже коллизия. Помощник тестов _key(engine, key, kind) пишет ключ без params_hash (NULL).
- _run, ветка _OpIdConflict: «_rollback(session)» → «record_security_event(session.get_bind(), …)» (своё соединение, engine.begin()) → лог «"%s: tg_user_id=%s status=IDEMPOTENCY_CONFLICT audit=%s"» с "ok" / "failed" → 409 при любом итоге.
- tz — из таблицы participant_state (_STATE_SQL): «"SELECT lifecycle_phase, day_no, tz, status_flags, stage_no "» «"FROM participant_state WHERE pid = :pid"»; в request_pause и read_status: «tz = state.tz if state is not None else None» — строки нет → tz None.
- POST, шаг 4: «start_at, end_at = _bounds(now, tz, days)»; «if start_at.astimezone(day_clock.zone(tz)).date() != start_date:» → 409 PAUSE_REFUSED start_date_passed (раньше правил шага 5, там без строки состояния — отказ state).
- GET, _local_start_date: «start = day_clock.next_midnight(now, tz)»; «return _utc(start).astimezone(day_clock.zone(tz)).date()». Пояс при tz None выбирает day_clock.zone (файл не читался) — тест сравнивает GET и POST между собой.
- Шаг 6: «"ON CONFLICT (pid, client_op_id) DO NOTHING RETURNING id"»; IntegrityError с constraint_name == OPEN_INDEX ("participant_pauses_one_open_user_uq") → 409 PAUSE_ALREADY_OPEN; пусто → _repeat ещё раз → 201 repeat. Индекс 0018:134–136 — (pid), kind = 'user' AND status IN ('requested', 'approved') (сверил ШТАБ).
- _OPEN_SQL и _repeat — имена модуля pause: гонку тест делает monkeypatch (как _INSERT_EVENT_SQL в test_db_error_is_503_and_rolls_back), без sleep и потоков.
## 5. ЧТО ПРОЧИТАТЬ
- Эта карточка, docs/tasks/tests-debt-1c.md, AGENT-BRIEF.md, docs/decisions/DECISIONS.md, docs/process/CANON-CHECK.md. Чтение Агента ≈ 50 КБ.
- apps/api/tests/test_pause_api_db.py (32 462 Б) и apps/api/app/routers/pause.py (42 090 Б) целиком не читать: только место упавшего теста.
## 6. Файлы
- Изменить: apps/api/tests/test_pause_api_db.py (только добавление). Скрипт вне репо: /home/user/webapp/.tmp/tests_debt_1b.py.
## 7. Контракт и 8. БД — не меняются, миграций нет.
## 9. Тесты
Скрипт (файл создать редактором, не heredoc): прочитать apps/api/tests/test_pause_api_db.py; n = число строк, равных якорю целиком; n != 1 → print(n), выход с кодом 1, файл не менять; иначе вставить перед строкой якоря блок 9.1 (строки между рамками, без рамок) и после него две пустые строки; записать; print("вставлено: 1"). Запуск: python3 /home/user/webapp/.tmp/tests_debt_1b.py.
Якорь — строка целиком (якорь: 1 раз, сверено по файлу @312c831):
# ============================ pause-api-a4: цель pause_id и X-Client-Op-Id ============================
----- БЛОК 9.1 НАЧАЛО -----
def test_request_key_null_hash_409(client, db_engine):
    # A2: коллизия при params_hash NULL
    pid = _participant(client, db_engine, 8866)
    op = str(uuid.uuid4())
    _key(db_engine, day_keys.key_pause_request(pid, op), day_keys.KIND_PAUSE_REQUEST)
    r = _request(client, 8866, op=op)
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "IDEMPOTENCY_CONFLICT"
    assert _security_events(db_engine, pid) == [("client_op_id_conflict", "pause_request", op)]
    assert _rows(db_engine, pid) == []


def test_request_conflict_log_no_pid_op_date(client, db_engine, caplog):
    # A2: лог ветки IDEMPOTENCY_CONFLICT без pid, op, start_date
    pid = _participant(client, db_engine, 8867)
    op = str(uuid.uuid4())
    assert _request(client, 8867, op=op).status_code == 201
    caplog.set_level(logging.INFO, logger=LOGGER)
    assert _request(client, 8867, op=op, start_date="2026-11-22").status_code == 409
    records = [x.getMessage() for x in caplog.records if x.name == LOGGER]
    assert "pause/request: tg_user_id=8867 status=IDEMPOTENCY_CONFLICT audit=ok" in records
    joined = "\n".join(records)
    for word in (str(pid), op, "2026-11-21", "2026-11-22", TZ):
        assert word not in joined


VLAT = "Asia/Vladivostok"  # UTC+10 без летнего времени: 14:00 UTC = 00:00 местных


@pytest.mark.parametrize(
    ("user_id", "now", "expected", "other"),
    [
        (8868, datetime(2026, 11, 20, 13, 59, tzinfo=timezone.utc), "2026-11-21", "2026-11-22"),
        (8869, datetime(2026, 11, 20, 14, 1, tzinfo=timezone.utc), "2026-11-22", "2026-11-21"),
    ],
    ids=["before_local_midnight", "after_local_midnight"],
)
def test_request_start_date_zone_boundary(client, db_engine, user_id, now, expected, other):
    # A2: start_date на границе поясов — по поясу участника (по МСК оба дали бы 21.11)
    from main import app

    pid = _participant(client, db_engine, user_id)
    sql = text("UPDATE participant_state SET tz = :tz WHERE pid = :p")
    with db_engine.begin() as conn:
        conn.execute(sql, {"tz": VLAT, "p": pid})
    app.dependency_overrides[pause.get_now] = lambda: now
    assert _get(client, user_id).json()["start_date"] == expected
    _refused(_request(client, user_id, start_date=other), "start_date_passed")
    r = _request(client, user_id, start_date=expected)
    assert r.status_code == 201, r.text
    start = datetime.fromisoformat(r.json()["pause"]["start_at"]).astimezone(ZoneInfo(VLAT))
    assert (start.date().isoformat(), start.hour) == (expected, 0)


def test_request_start_date_tz_none(client, db_engine):
    # A2: start_date при tz None — строки participant_state нет; дата GET = дата POST
    pid = _pid(client, 8870)
    got = _get(client, 8870)
    assert got.status_code == 200, got.text
    local = datetime.fromisoformat(got.json()["start_date"]).date()
    later = (local + timedelta(days=1)).isoformat()
    _refused(_request(client, 8870, start_date=later), "start_date_passed")
    _refused(_request(client, 8870, start_date=local.isoformat()), "state")  # шаг 4 пройден
    assert _rows(db_engine, pid) == []


def test_request_step6_same_op_race_is_repeat(client, db_engine, monkeypatch):
    # A2: гонка шага 6, тот же op: шаг 2 «не видит» строку, INSERT пуст → 201 repeat
    pid = _participant(client, db_engine, 8871)
    op = str(uuid.uuid4())
    first = _request(client, 8871, op=op)
    assert first.status_code == 201, first.text
    calls: list[str] = []
    original = pause._repeat

    def repeat(session, pid_, op_, h):
        calls.append("repeat")
        return None if len(calls) == 1 else original(session, pid_, op_, h)

    no_rows = text("SELECT id FROM participant_pauses WHERE pid = :pid AND false")
    monkeypatch.setattr(pause, "_repeat", repeat)
    monkeypatch.setattr(pause, "_OPEN_SQL", no_rows)
    r = _request(client, 8871, op=op)
    assert r.status_code == 201, r.text
    assert r.json()["pause"]["id"] == first.json()["pause"]["id"]
    assert calls == ["repeat", "repeat"]


def test_request_step6_open_index_race_is_409(client, db_engine, monkeypatch):
    # A2: гонка шага 6, другой op: шаг 3 «не видит» заявку → индекс → 409
    pid = _participant(client, db_engine, 8872)
    assert _request(client, 8872).status_code == 201
    no_rows = text("SELECT id FROM participant_pauses WHERE pid = :pid AND false")
    monkeypatch.setattr(pause, "_OPEN_SQL", no_rows)
    op = str(uuid.uuid4())
    r = _request(client, 8872, op=op)
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "PAUSE_ALREADY_OPEN"
    assert not _key_exists(db_engine, day_keys.key_pause_request(pid, op))
    assert _security_events(db_engine, pid) == []
----- БЛОК 9.1 КОНЕЦ -----
Пункт долга → тест: коллизия при NULL — test_request_key_null_hash_409; лог без pid, op, start_date — test_request_conflict_log_no_pid_op_date; граница поясов — test_request_start_date_zone_boundary; tz None — test_request_start_date_tz_none; гонка шага 6 — test_request_step6_same_op_race_is_repeat и test_request_step6_open_index_race_is_409; упавший _rollback — в tests-debt-1c.
Цели: bash tools/check.sh api. Только CI: все тесты блока (нужен DATABASE_URL); CI Агент не ждёт (А-CI).
Стоп (в ИТОГ, не чинить): тест блока упал — код приложения не трогать, тест не подгонять; гонка с другим op дала 201 вместо 409 — стоп и запись в ИТОГ; одна ошибка дважды — стоп.
## Задетые тесты (правило «Т»)
- apps/api/tests/test_pause_api_db.py — только добавление блока 9.1; существующие тесты и conftest.py не меняются.
## 10. Живые проверки — нет: только тесты.
## 11. Запреты
- Код приложения (apps/api/app/**), миграции, conftest.py, существующие тесты; sleep и потоки; реальные ID и имена; heredoc; ожидание CI.
## 12. Критерии готовности
- Блок 9.1 вставлен без отличий (скрипт: «вставлено: 1»); check.sh api зелёный; в diff только добавленные строки test_pause_api_db.py.
## 13. Оценка
- Часы Автора — промпт и мерж (общий с 1c). Кредиты не считаются: оценку и стоп даёт ШТАБ в промпте.
## 14. РЕВЬЮЕР
- Нет: только тесты; initData, 18+, согласия, rate-limit, роли и GRANT, оплата не меняются (решил ШТАБ, К-5).
## Канон и решения
- (а) Канон по К-2 не сверялся, основание — код pause.py @312c831 («как сейчас»), как в tests-debt-1.md. (б), (в) — нет. (г) Правок канона нет.
