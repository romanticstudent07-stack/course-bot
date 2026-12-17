# tests-debt-4 — pause_started по cancelled: тихий пропуск (долг tests-debt-3 Ш3)

## 1. Паспорт
- id: tests-debt-4. Заголовок PR Агента: «tests-debt-4: pause_started по cancelled — INFO (долг Ш3)».
- Ветка Агента: test/tests-debt-4. Режим: Р1, Агент Sonnet 5 (SHTAB-DEBTS §0, 27.11: мелочи кода — Sonnet, пока кредиты сгорают 18-го). Зависит от: нет. Хэш сверки: main 27dbd13. Карточку пишет ШТАБ (SHTAB §3-Б: одна область, 2 файла, без исследования).

## 2. Цель
- Долг tests-debt-3 §2 (дословно): «не делаем, долг ШТАБа: pause_started по cancelled остаётся с WARNING (З2 Ш3).»
- Сейчас (projector.py:1387-1398 @27dbd13): статус не requested/approved → rejected — INFO и return False; прочие — _skip(…, "pause: status not allowed") с WARNING. cancelled даёт WARNING, хотя заявка отменена раньше часов (pause_cancel участника) или уже погашена отказом Р15 (повтор pause_started).
- PROJECTOR_VERSION не меняется (10): participant_state и строки пауз — как сейчас, меняется только уровень лога (как в tests-debt-3 §2, Д7 api-pause-3b). [ШТАБ-тех, К-5]

## 3. Решения
- Р1 pause_started по заявке cancelled → та же ветка, что rejected: INFO «пропущен: пауза уже cancelled», return False (skipped), без WARNING. active, ended и прочие — _skip, как сейчас. [ШТАБ-тех, К-5; канон — «Канон и решения»]
- Р2 Docstring projector.py: строка 97 и одна новая строка после 114. Комментарий 1389. [ШТАБ-тех]
- Р3 Тест p22: pause_cancel → pause_started в одном run_once. [ШТАБ-тех]

## 4. Выдержки (Git Bash @27dbd13; К-2 п.5 — «как сейчас»)
- projector.py:97 «    pause_started по rejected (ниже). Переходы:»
- projector.py:114 «        без WARNING, отказ выигрывает (tests-debt-3, ревью #256 п.2);»
- projector.py:1388 «        if pause.status == "rejected":»
- projector.py:1389 «            # #256 п.2: гонка с отказом Автора — отказ выигрывает, без WARNING.»
- test_projector_pause.py кончается «    assert _budget(db_engine, pid).days_budget_remaining_annual == 11\n» (один \n). tg 4824 в apps/api/tests не занят.
- pause_cancel {pause_id}: requested | approved → cancelled (docstring projector.py; тесты P15, P12b используют _event(…, "pause_cancel", {"pause_id": pause_id}, APPROVE_AT)).

## 5. ЧТО ПРОЧИТАТЬ и 6. Файлы
- Читать: карточку, AGENT-BRIEF.md, docs/decisions/DECISIONS.md, docs/process/CANON-CHECK.md, apps/api/tests/test_projector_pause.py (29 235 Б); ≈ 65 КБ. projector.py (≈ 80 КБ) не читать — правки по якорям скриптом.
- Изменить (от apps/api/): app/projector.py, tests/test_projector_pause.py. Скрипт вне репо: /home/user/webapp/.tmp/tests_debt_4.py (редактором, не heredoc).
- 7. Контракт и 8. БД — не меняются, миграций нет.

## 9. Скрипт
Пути — от apps/api/. Якорь — строка файла целиком. Блоки 9.1–9.5 — с отступом markdown 4 пробела: строку брать без первых 4 пробелов, пустые — пустыми.
Проверки до любой записи; провал → print(<текст>), выход с кодом 1, ни один файл не меняется: (а) каждый якорь B1–B4 — ровно 1 раз в projector.py, иначе print("B<n>: <число>"); (б) строка после B3 — B4, иначе print("B3+1"); (в) оба файла кончаются ровно одним "\n", иначе print("конец: <путь>").
- app/projector.py: B1 = строка 4.1 (97) — заменить блоком 9.1; B2 = строка 4.2 (114) — после неё вставить 9.2; B3 = строка 4.3 (1388) — заменить 9.3; B4 = строка 4.4 (1389) — заменить 9.4.
- tests/test_projector_pause.py: в конец — две пустые строки и 9.5, файл кончается одним "\n".
Записать файлы; print("правок: 5"). Запуск из корня репо: python3 /home/user/webapp/.tmp/tests_debt_4.py.

9.1 — вместо B1:

        pause_started по rejected и cancelled (ниже). Переходы:

9.2 — после B2:

            pause_started по cancelled — так же, INFO (tests-debt-4);

9.3 — вместо B3:

            if pause.status in ("rejected", "cancelled"):

9.4 — вместо B4:

                # #256 п.2, tests-debt-4: отказ или отмена выигрывают, без WARNING.

9.5 — в конец tests/test_projector_pause.py:

    # P22: cancel → started в одном run_once — отмена выигрывает, INFO, без WARNING.
    def test_p22_cancel_then_started_quiet(db_engine, caplog):
        pid = _active(db_engine, 4824)
        budget_before = _budget(db_engine, pid)
        pause_id = _pause(db_engine, pid)
        caplog.clear()
        caplog.set_level(logging.INFO, logger="app.projector")
        _event(db_engine, pid, "pause_cancel", {"pause_id": pause_id}, APPROVE_AT)
        _event(db_engine, pid, "pause_started", {"pause_id": pause_id}, STARTED_AT)
        assert run_once(db_engine) == ProjectorResult(processed=1, skipped=1)
        assert _pause_row(db_engine, pause_id).status == "cancelled"
        assert list(_state(db_engine, pid).status_flags) == []
        assert _budget(db_engine, pid) == budget_before
        assert _warnings(caplog) == []
        assert any("пропущен: пауза уже cancelled" in m for m in _infos(caplog))

Цели: bash tools/check.sh api. Только CI (БД): p22. CI Агент не ждёт (А-CI).
Стоп (в ИТОГ, не чинить): скрипт напечатал текст и вышел с кодом 1; тест упал — проектор сверх 9.1–9.4 не трогать, тест не подгонять; одна ошибка дважды.

## Задетые тесты (правило «Т»)
- Не ожидается. Основание — Git Bash @27dbd13 по apps/api/tests («pause_cancel», «status not allowed», «"cancelled"»): «status not allowed» ждёт только test_projector_pause.py:510 (P15) — это pause_rescheduled, другая функция; P4, P11 — cancelled после отказа Р15 без второго pause_started; P12b — pause_approved/pause_rejected (путь _set_pause_status не меняется); P19 — rejected, ветка та же. Теста, который ждёт WARNING на pause_started по cancelled, нет.

## 10. Живые проверки — нет: выкат не нужен (проектор ждёт общей очереди, PLAN §4).
## 11. Запреты — AGENT-BRIEF §3; projector.py сверх 9.1–9.4 (PROJECTOR_VERSION, _skip, ветки active/ended, текст WARNING Р15), pause_rules.py, миграции, conftest.py, прочие тесты и строки; новый помощник; sleep, потоки, реальные ID, heredoc, ожидание CI.
## 12. Готово — скрипт напечатал «правок: 5»; check.sh api зелёный; в diff только 5 правок §9 (+≈19 / −3); PROJECTOR_VERSION = 10.
## 13. Оценка — Sonnet 5: 120–200 кредитов, стоп 300. Основание: §9 ≈ 25 строк, 2 файла, один — код приложения; факт Sonnet: tests-debt-2 #385 120–200 / 179, tests-debt-3 #387 200–300 / 244 (9 правок, 5 файлов) (У12). Часы Автора — промпт и мерж.
## 14. РЕВЬЮЕР — нет: состояние участника не меняется, только уровень лога и тест.

## Канон и решения
- (а) Канон 02 П.2 (цитата — docs/tasks/api-pause-3b.md §4, как в tests-debt-3): авто-старт — только по заявке, которую не отклонили и не отменили; после отмены старта нет. По коду заявка cancelled и сейчас не стартует (projector.py:1387) — меняется только уровень лога. DECISIONS Р-6а — лимиты пауз, о гонке молчит. [ШТАБ-тех]
- (б) Противоречий нет. (в) —. (г) Правок канона нет.
