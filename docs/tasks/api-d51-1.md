# api-d51-1 — отказ отметок и отчёта дня при 0 жизней (D-51)

## 1. Паспорт
- id: api-d51-1. Дефект: D-51 (docs/DEFECTS-FOUND.md).
- Заголовок PR: fix(api): отметки и отчёт дня не принимаются при 0 жизней (D-51)
- Ветка: fix/api-d51-1. Режим: Р1, Агент, Sonnet 5.
- Зависит от: правка DOCS (раздел 5) смержена и синхронизирована в course-bot.
- Основа: main @71b7da4. Номера строк — по этому hash.

## 2. Цель
При lives = 0 PUT /day/marks и POST /day/report/submit отвечают 409 DAY_BLOCKED_NO_LIVES
и ничего не пишут в БД. Сейчас lives читается в _STATE_SQL, но не проверяется.

## 3. Решения
- Условие отказа — row.lives == 0. [канон: 02 §2.4; ШТАБ подтвердил]
- block_lives и фаза sleeping в условие не входят. [ШТАБ-тех]
  Справка, по docstring projector.py:44: «lives + delta = 0 → флаг block_lives».
- lives IS NULL не блокирует: GET /day/current считает NULL за 3 жизни. [по коду]
- Ответ — 409 DAY_BLOCKED_NO_LIVES, message-заглушка. [ШТАБ, К-5; канон молчит]
  DAY_NOT_ACTIVE не подходит: это окно до 04:00. Настоящий текст — долг 0-Б.
- put_day_mark: проверка после позиции, до окна дня. [ШТАБ-тех]
- submit_day_report: проверка после повтора op_id и позиции, до контента и окна. [ШТАБ-тех]
  Повтор уже принятого отчёта по-прежнему даёт 200.
- Новый замок не нужен: обе функции читают состояние после active_pid_locked. [по коду]

## 4. Выдержки канона
- docs/architecture/02-access-lives-pause.md §2.4: «Потеря всех 3 жизней → блокировка доступа.
  Разблокировка — рестарт по промокоду (Р-20: повторный доступ лично выдаёт Автор, деньги —
  в личке, Р-1/Р-2) или revive_by_author (debt/02-C3).»
- docs/decisions/R-2026-11-15.md:24: «Из блокировки по жизням (0 жизней) два разных выхода
  (debt/02-C3): рестарт или revive_by_author; разные события, экраны, метки журнала.»

## 5. Канон и решения. Правка DOCS до промпта
Противоречий с DECISIONS.md в использованных местах не найдено. В контракте нет нового кода.
Репо DOCS-course-bot, файл architecture/build/miniapp-api-contract.yaml, две замены.
Каждый текст «Найти» должен встретиться ровно один раз; иначе стоп и вопрос ШТАБу.

Замена 1, строка 458 (/day/report/submit). Найти:
    "409": { description: "IDEMPOTENCY_CONFLICT / DAY_NOT_STARTED / DAY_NOT_ACTIVE / DAY_CLOSED / DAY_ALREADY_SUBMITTED" }
Заменить на:
    "409": { description: "IDEMPOTENCY_CONFLICT / DAY_NOT_STARTED / DAY_NOT_ACTIVE / DAY_CLOSED / DAY_ALREADY_SUBMITTED / DAY_BLOCKED_NO_LIVES" }

Замена 2, внутри строки 471 (/day/marks). Найти:
    "409": { description: "DAY_NOT_STARTED / DAY_NOT_ACTIVE / DAY_CLOSED / DAY_ALREADY_SUBMITTED" }
Заменить на:
    "409": { description: "DAY_NOT_STARTED / DAY_NOT_ACTIVE / DAY_CLOSED / DAY_ALREADY_SUBMITTED / DAY_BLOCKED_NO_LIVES" }

## 6. ЧТО ПРОЧИТАТЬ (Агент)
- AGENT-BRIEF.md — 17 346 Б
- docs/tasks/api-d51-1.md — эта карточка
- apps/api/app/routers/day.py — 43 869 Б
- apps/api/tests/test_day_marks.py — 5 989 Б
- apps/api/tests/test_day_report_submit.py — 22 262 Б
Итого без карточки: 89 466 Б ≈ 87 КБ.

## 7. РАЗРЕШЕНО (изменить только эти файлы)
- apps/api/app/routers/day.py
- apps/api/tests/test_day_marks.py
- apps/api/tests/test_day_report_submit.py
Создать или удалить: ничего.

## 8. Правки day.py
(а) Константы, перед строкой DayStatus = Literal[…]:
    # D-51: отказ отметок и отчёта при 0 жизней. Текст — заглушка до 0-Б.
    CODE_DAY_BLOCKED_NO_LIVES = "DAY_BLOCKED_NO_LIVES"
    MSG_DAY_BLOCKED_NO_LIVES = "[заглушка] Доступ закрыт: жизни закончились."

(б) Функция, сразу после _day_already_submitted:
    def _day_blocked_no_lives() -> HTTPException:
        return _error(
            status.HTTP_409_CONFLICT, CODE_DAY_BLOCKED_NO_LIVES, MSG_DAY_BLOCKED_NO_LIVES
        )

(в) put_day_mark (:655) и submit_day_report (:692): в каждой сразу после блока, который
поднимает _day_not_started(), вставить:
    if row.lives == 0:  # D-51, канон 02 §2.4
        raise _released(session, _day_blocked_no_lives())

(г) responses 409: в конец description добавить « / DAY_BLOCKED_NO_LIVES».
- /day/marks (:911): строку разбить на две, чтобы не превысить длину.
- /day/report/submit (:948): дописать во вторую часть строки.

put_day_marks (:917) и post_day_report_submit — обёртки, их тело не менять.

## 9. Контракт ответа
HTTP 409, code DAY_BLOCKED_NO_LIVES, message из MSG_DAY_BLOCKED_NO_LIVES, без details.
Порядок для отчёта: повтор op_id (200 / IDEMPOTENCY_CONFLICT) → DAY_NOT_STARTED →
DAY_BLOCKED_NO_LIVES → остальные проверки в прежнем порядке.

## 10. БД
Миграции нет. SQL-запросы и права ролей не меняются.

## 11. Новые тесты (4 проверки, 5 функций; с БД — только CI)
Жизни задавать прямым UPDATE participant_state SET lives через db_engine (образец —
_set_report_created_at) после _open_day; run_once после UPDATE не вызывать.
БД отклонила UPDATE → стоп, вопрос ШТАБу. Код и message сверять по константам из day.py.
test_day_marks.py:
- test_zero_lives_409_nothing_written: lives = 0 → 409, day_marks пуст.
- test_one_life_mark_accepted: lives = 1 → отметка сохранена.
test_day_report_submit.py:
- test_zero_lives_409_nothing_written: lives = 0 → 409, _nothing_written.
- test_repeat_same_op_id_zero_lives_200: отчёт принят, затем lives = 0, тот же op_id и то же
  тело → тот же ответ, событие одно.
- test_one_life_submit_accepted: lives = 1 → отчёт принят, событие одно.

## 12. Задетые тесты (правило «Т»)
Ожидаемых правок в существующих тестах: 0.
test_day_marks.py, вызывают put_day_mark (6): test_mark_and_toggle_keeps_at,
test_block_not_in_day_422, test_day_already_submitted_409, test_day_not_started_409,
test_tombstoned_404_without_write, test_pid_and_day_started_at_from_body_ignored.
test_day_report_submit.py, вызывают submit с БД (18): test_marks_incomplete_422,
test_submit_verdicts, test_repeat_same_op_id_same_body, test_same_op_id_other_body_409,
test_new_op_id_after_submit_409, test_day_not_started_409, test_tombstoned_404_nothing_written,
test_pid_and_day_started_at_from_body_ignored, test_p31_commit_fails_503_nothing_written,
test_p31_insert_fails_503_nothing_written, test_queue_key_conflict_503_nothing_written,
test_parallel_submits_one_200_one_409, test_double_tap_same_op_id_both_200,
test_repeat_within_ttl_after_projector_200, test_repeat_after_ttl_409,
test_result_ref_outside_verdicts_503, test_report_key_created_at_is_request_now,
test_lives_unchanged_and_get_submitted.
ШТАБ сверяет до промпта: ставят ли lives = 0 (в том числе событиями списания):
test_day_queue.py, test_day_reflection.py, test_day_window.py, test_day_writers.py,
test_life_ops_race.py, test_session_auth.py. Поиск «lives = 0» и block_lives в них пуст.
Упал тест вне двух файлов раздела 7 → не чинить, написать «тест X вне списка», остановиться.

## 13. ЗАПРЕЩЕНО
- Менять participant_lock.py, projector.py, life_ops.py, GET /day/current, Mini App, docs/**.
- Добавлять проверку фазы, block_lives или паузы; менять порядок остальных проверок.
- Писать в participant_state из кода приложения; ослаблять существующие тесты.
- Общие запреты — AGENT-BRIEF.md, раздел 3. Ждать CI не нужно.

## 14. Известное ограничение
Событие списания последней жизни уже записано, а проектор ещё не обновил lives: в этот
промежуток отметка или отчёт ещё пройдут. Замок участника это не закрывает: у проектора
другой ключ. В этой задаче не исправляется.

## 15. Критерии готовности
- lives = 0: оба маршрута дают 409 DAY_BLOCKED_NO_LIVES, в БД ничего не записано.
- Повтор принятого op_id при lives = 0 даёт 200; при lives = 1 всё принимается.
- Описания 409 в day.py совпадают с контрактом по набору кодов.
- Изменены только 3 файла раздела 7; tools/check.sh и CI зелёные.

## 16. Сервер после выката
На тестовом аккаунте с 0 жизней (метку из А1–А4 выбирает ШТАБ) отметка и отчёт → 409
DAY_BLOCKED_NO_LIVES. Бэкап до миграции не нужен: миграции нет.

## 17. Оценка и РЕВЬЮЕР
- Кредиты: 150–250. Основа: docs/STATE.md «Учёт кредитов»: #380 (150–250 / 168), #402 (150–250 / 184).
- Надбавка «Т» п.4 не добавлена: правок в задетых тестах 0, новые тесты входят в оценку.
- Часы Автора: не оценено, данных нет.
- РЕВЬЮЕР: нет (initData, 18+, согласия, rate-limit, роли БД и оплата не затронуты).
