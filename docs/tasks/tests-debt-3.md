# tests-debt-3 — долги ревью #256 и #371 (проектор пауз)

## 1. Паспорт
- id: tests-debt-3. Заголовок PR Агента: «tests-debt-3: долги ревью #256 и #371 (проектор пауз)».
- Ветка Агента: test/tests-debt-3. Режим: Р1, Агент Sonnet 5 (З2 ШТАБа). Зависит от: нет. Хэш сверки: main 164766a.

## 2. Цель
Коммент ШТАБа в PR #256 (дословно): «1) docstring «Нет строки или не тот статус → WARNING» — оговорка «кроме Д5» в следующей правке projector.py; 2) гонка pause_rejected → pause_started даёт WARNING (итог верный: отказ выигрывает) — гасить в проекторе (rejected в тихую ветку для pause_started) … Тест-долги — в «мелочи»: p12-bis (ended/cancelled), rejected→started в одном run_once, approved+started в одном пакете в обоих порядках, p3 до active, ProjectorResult в p11.» Долги #371 (SHTAB-DEBTS-2 §5): «# api-pause-3b» (test_projector_day_entered.py:84, test_projector_v3.py:32), имя test_version_is_7 (test_projector_sleep.py:79, test_projector_v3.py:31).
- закрыто: #256 п.3 (cancelled в _LATE_BUTTON_STATUSES) — projector.py:605; порядок approved → started в одном пакете — test_p6, test_p8.
- не делаем, долг ШТАБа: pause_started по cancelled остаётся с WARNING (З2 Ш3).
- PROJECTOR_VERSION не меняется (10): меняется только уровень лога пропуска, participant_state и строки пауз — как сейчас; версию поднимают за смену поведения (Д7 api-pause-3b). [ШТАБ-тех, К-5]

## 3. Решения
- Р1 pause_started по заявке rejected → return False (skipped), INFO «пропущен: пауза уже rejected», без WARNING; ветка до _skip; прочие статусы — _skip, как сейчас. [ШТАБ-тех, #256 п.2; канон 02 П.2 — «Канон и решения»]
- Р2 Docstring projector.py: оговорка у «→ WARNING» (строка 96), строка о rejected в pause_started (после 111). [ШТАБ-тех, #256 п.1]
- Р3 Тесты: p12b (ended, cancelled), p19 rejected→started, p20 started→approved, p21 approve с at = START → started; P11 — ProjectorResult(1, 0) (отказ Р15 → return True, projector.py:1429); P3 не меняется. [ШТАБ-тех, З2 Ш1, Ш2]
- Р4 «# api-pause-3b» → «# pause-move-1a2» (v10 — pause-move-1a2, docstring projector.py:118); test_version_is_7 → test_projector_version в обоих файлах. Один скрипт: все проверки, затем запись. [ШТАБ-тех, З2 Ш4; образец tests-debt-2]

## 4. Выдержки (Git Bash @164766a; К-2 п.5 — «как сейчас»)
- projector.py:1384-1386: «if pause.status not in ("requested", "approved"):» → «_skip(event_id, kind, "pause: status not allowed")» → «return False» (WARNING — тест P15). _set_pause_status 1290-1295: статус из quiet_from → logger.info("projector: %s пропущен: пауза уже %s, event id=%s", …), return False. _process_batch 1646-1649: False → skipped, True → processed.
- line-length в apps/api/pyproject.toml и ruff.toml не найден; test_projector_pause.py:37 — строка 99 знаков; блоки §9 — до 88 знаков. test_projector_pause.py кончается «))\n».

## 5. ЧТО ПРОЧИТАТЬ и 6. Файлы
- Читать: карточку, AGENT-BRIEF.md, docs/decisions/DECISIONS.md, docs/process/CANON-CHECK.md, apps/api/tests/test_projector_pause.py (25 412 Б); ≈ 70 КБ. projector.py (79 620 Б) и три файла версии не читать.
- Изменить (от apps/api/): app/projector.py, tests/test_projector_pause.py, tests/test_projector_sleep.py, tests/test_projector_v3.py, tests/test_projector_day_entered.py. Скрипт вне репо: /home/user/webapp/.tmp/tests_debt_3.py (редактором, не heredoc).
- 7. Контракт и 8. БД — не меняются, миграций нет.

## 9. Скрипт
Пути — от apps/api/. Якорь — строка файла целиком. Блоки 9.1–9.4 — с отступом markdown 4 пробела: строку брать без первых 4 пробелов, пустые — пустыми.
Проверки до любой записи; провал → print(<текст>), выход с кодом 1, ни один файл не меняется: (а) каждый якорь — ровно 1 раз в своём файле (A6 — тройка строк подряд), иначе print("A<n> <путь>: <число>"); (б) строка после A3 — «        _skip(event_id, kind, "pause: status not allowed")», иначе print("A3+1"); (в) каждый из 5 файлов кончается ровно одним "\n", иначе print("конец: <путь>").
- app/projector.py: A1 «    WARNING, пропуск. Переходы:» — заменить блоком 9.1; A2 «        pause_user, фаза phase_for_flags (Р4). Повтор — статус уже active → пропуск;» — после неё 9.2; A3 «    if pause.status not in ("requested", "approved"):» — после неё 9.3.
- tests/test_projector_sleep.py, tests/test_projector_v3.py: A4 «def test_version_is_7():» → «def test_projector_version():».
- tests/test_projector_v3.py, tests/test_projector_day_entered.py: A5 «    assert PROJECTOR_VERSION == 10  # api-pause-3b» → «    assert PROJECTOR_VERSION == 10  # pause-move-1a2».
- tests/test_projector_pause.py: A6 (P11) — «    _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)», «    run_once(db_engine)», «    assert _pause_row(db_engine, pause_id).status == "cancelled"» — среднюю заменить на «    assert run_once(db_engine) == ProjectorResult(processed=1, skipped=0)»; в конец — две пустые строки и 9.4, файл кончается одним "\n".
Записать файлы; print("правок: 9"). Запуск: python3 /home/user/webapp/.tmp/tests_debt_3.py.

9.1 — вместо A1:

        WARNING, пропуск; исключения — тихие пропуски (INFO, без WARNING): Д5 v9 и
        pause_started по rejected (ниже). Переходы:

9.2 — после A2:

            pause_started по rejected (гонка: отказ Автора раньше часов) — пропуск, INFO,
            без WARNING, отказ выигрывает (tests-debt-3, ревью #256 п.2);

9.3 — после A3:

            if pause.status == "rejected":
                # #256 п.2: гонка с отказом Автора — отказ выигрывает, без WARNING.
                logger.info(
                    "projector: %s пропущен: пауза уже %s, event id=%s",
                    kind,
                    pause.status,
                    event_id,
                )
                return False

9.4 — в конец tests/test_projector_pause.py:

    # P12b: поздние кнопки по заявке ended / cancelled — пропуск, INFO, без WARNING (Д5).
    @pytest.mark.parametrize("status", ["ended", "cancelled"])
    def test_p12b_late_buttons_ended_cancelled(db_engine, caplog, status):
        pid = _active(db_engine, 4820)
        pause_id = _pause(db_engine, pid)
        if status == "ended":
            _start(db_engine, pid, pause_id)
            _event(
                db_engine, pid, "pause_ended", {"pause_id": pause_id, "reason": "expired"},
                END + timedelta(minutes=5),
            )
        else:
            _event(db_engine, pid, "pause_cancel", {"pause_id": pause_id}, APPROVE_AT)
        run_once(db_engine)
        assert _pause_row(db_engine, pause_id).status == status
        caplog.clear()
        caplog.set_level(logging.INFO, logger="app.projector")
        late = END + timedelta(hours=1)
        _event(db_engine, pid, "pause_approved", {"pause_id": pause_id}, late)
        _event(db_engine, pid, "pause_rejected", {"pause_id": pause_id}, late)
        assert run_once(db_engine) == ProjectorResult(processed=0, skipped=2)
        assert _pause_row(db_engine, pause_id).status == status
        assert _warnings(caplog) == []
        assert sum(f"пропущен: пауза уже {status}" in m for m in _infos(caplog)) == 2


    # P19: rejected → started в одном run_once — отказ выигрывает, INFO, без WARNING.
    def test_p19_rejected_then_started_quiet(db_engine, caplog):
        pid = _active(db_engine, 4821)
        budget_before = _budget(db_engine, pid)
        pause_id = _pause(db_engine, pid)
        caplog.clear()
        caplog.set_level(logging.INFO, logger="app.projector")
        _event(db_engine, pid, "pause_rejected", {"pause_id": pause_id}, APPROVE_AT)
        _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
        assert run_once(db_engine) == ProjectorResult(processed=1, skipped=1)
        assert _pause_row(db_engine, pause_id).status == "rejected"
        assert list(_state(db_engine, pid).status_flags) == []
        assert _budget(db_engine, pid) == budget_before
        assert _warnings(caplog) == []
        assert any("пропущен: пауза уже rejected" in m for m in _infos(caplog))


    # P20: started → approved в одном run_once — active, бюджет 11, без WARNING.
    def test_p20_started_then_approved_one_batch(db_engine, caplog):
        pid = _active(db_engine, 4822)
        pause_id = _pause(db_engine, pid)
        caplog.clear()
        caplog.set_level(logging.INFO, logger="app.projector")
        _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
        late = START + timedelta(hours=1)
        _event(db_engine, pid, "pause_approved", {"pause_id": pause_id}, late)
        assert run_once(db_engine) == ProjectorResult(processed=1, skipped=1)
        assert _pause_row(db_engine, pause_id).status == "active"
        assert list(_state(db_engine, pid).status_flags) == ["pause_user"]
        assert _budget(db_engine, pid).days_budget_remaining_annual == 11
        assert _warnings(caplog) == []
        assert any("пропущен: пауза уже active" in m for m in _infos(caplog))


    # P21: approve с at = START, затем started в одном run_once — active (к P3).
    def test_p21_late_approve_then_started(db_engine):
        pid = _active(db_engine, 4823)
        pause_id = _pause(db_engine, pid)
        _event(db_engine, pid, "pause_approved", {"pause_id": pause_id}, START)
        _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
        assert run_once(db_engine) == ProjectorResult(processed=2, skipped=0)
        row = _pause_row(db_engine, pause_id)
        assert (row.status, row.stage_no, row.restart_no) == ("active", 2, 0)
        assert list(_state(db_engine, pid).status_flags) == ["pause_user"]
        assert _budget(db_engine, pid).days_budget_remaining_annual == 11

Цели: bash tools/check.sh api. Только CI (БД): p12b, p19–p21, P11; CI Агент не ждёт (А-CI).
Стоп (в ИТОГ, не чинить): скрипт напечатал текст и вышел с кодом 1; тест блока упал — проектор сверх 9.1–9.3 не трогать, тест не подгонять; ruff ругается на блок — вопрос ШТАБу; одна ошибка дважды.

## Задетые тесты (правило «Т»)
- Не ожидается. Основание — grep @164766a по apps/api/tests/ («pause_rejected», «пауза уже», «status not allowed»): test_db_roles_0018.py:612 — права БД, проектор не вызывает; test_projector_pause.py:430, 441 (P12) — rejected по active, путь _set_pause_status не меняется; :510 (P15) — pause_rescheduled, не меняется. Теста, который ждёт WARNING на pause_started по rejected, нет. P11 и имена тестов версии меняются по §9 как часть задачи.

## 10. Живые проверки — нет: выкат не нужен (проектор ждёт общей очереди).
## 11. Запреты — AGENT-BRIEF §3; projector.py сверх 9.1–9.3 (PROJECTOR_VERSION, _skip, текст WARNING Р15), pause_rules.py, миграции, conftest.py, прочие тесты и строки; новый помощник; sleep, потоки, реальные ID, heredoc, ожидание CI.
## 12. Готово — скрипт напечатал «правок: 9»; check.sh api зелёный; в diff только 9 правок §9; PROJECTOR_VERSION = 10.
## 13. Оценка — Sonnet 5: 200–300 кредитов, стоп 380 (принято ШТАБом в З2). Основание: §9 ≈ 150 строк (скрипт ≈ 60, тесты ≈ 70, проектор ≈ 13), 5 файлов, один — код приложения; факт Sonnet: tests-debt-1a #380 150–250 / 168, 1b/1c #382 250–400 / 238, tests-debt-2 #385 120–200 / 179 (У12). Часы Автора — промпт и мерж.
## 14. РЕВЬЮЕР — нет (старт ШТАБа): состояние участника не меняется, только уровень лога и тесты.

## Канон и решения
- (а) Канон 02 П.2 (цитата — docs/tasks/api-pause-3b.md §4): авто-старт — только при молчании Автора; после «✖ Отклонить» старта нет. По коду заявка rejected и сейчас не стартует (1384-1386) — меняется только лог. DECISIONS Р-6а — лимиты пауз, о гонке молчит.
- (б) Противоречий нет. (в) —. (г) Правок канона нет.
