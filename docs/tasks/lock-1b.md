# lock-1b — restart.submit_request: состояние участника читать под замком (Н1)

## 1. Паспорт
- id: lock-1b · заголовок PR: «fix(bot): рестарт — состояние под замком (lock-1b)» · ветка: fix/lock-1b
- Режим: Р1 (Агент Opus 5.5). Зависит от: lock-1a.
- Ветка — от main после мержа lock-1a. Если Агент делает a и b одним промптом — от того же main, что и a (файлы не пересекаются);
  перед мержем b — «Update branch» на сайте GitHub после мержа a и зелёный CI [ШТАБ-тех].
- Основание — docs/research/lock-1.md §2 (Н1), §5.

## 2. Цель
submit_request проверяет STATE и eligible до транзакции и замка. Между этой проверкой и замком /revive или restart_paid может снять block_lives,
и заявка уйдёт в тему для участника, который уже не eligible (research §2, Н1; вред — лишняя заявка, restart_paid не запишется:
decide перепроверяет под замком). Задача: читать STATE и проверять eligible внутри транзакции после LOCK.

## 3. Решения Автора и ШТАБа
- Research lock-1 ШТАБ принял целиком (#351) [ШТАБ-тех, К-5].
- Н2 (send_message под замком) — в 1b не входит: если вынести отправку из транзакции, ключ заявки не откатится при сбое Telegram (research §5) [ШТАБ-тех].
- Н3 (у бота нет lock_timeout) — в 1b не входит: транзакции api короткие, принять (research §2) [ШТАБ-тех].
- Модель Агента (решение Автора 22.11, docs/STATE.md): «сложные — Opus 5.5».

## 4. Выдержки архитектуры
- I2-wave-b.md:506–510 (research §1): замок participant:pid, scope single_transaction — чтение и запись под одним замком в одной транзакции.
- docs/STATE.md, «Для задач И2» (образец для api): «day_started_at из participant_state в той же транзакции».
- По коду @536ef66 (apps/bot/bot/restart.py, submit_request): clean_word → FIND_BY_TG → STATE → eligible → [транзакция] LOCK → REQUEST_KEY → send_message → commit.
- По коду: decide уже идёт FIND_BY_SHORT → LOCK → DECISION_KEY → STATE → refusal в одной транзакции.

## Канон и решения
- (а) Используется I2:506–510. (б) Противоречий с DECISIONS.md нет.
- (в) Правок канона в этой задаче нет; ключ замка (I2:462 против :508) исправляет цикл DOCS AD-xx до промпта lock-1a.

## 5. ЧТО ПРОЧИТАТЬ (Агент)
- apps/bot/bot/restart.py — 11,9 КБ (submit_request).
- apps/bot/tests/test_restart.py — 16,5 КБ (FakeConn, тесты заявки).
- Чтение КОДЕРА ≈ 28,4 КБ плюс AGENT-BRIEF.md, DECISIONS.md и эта карточка (life.py уже прочитан в lock-1a).

## 6. Файлы
- Изменить apps/bot/bot/restart.py, submit_request. Новый порядок:
  clean_word (None → NOTHING) → FIND_BY_TG вне транзакции (нет строки → NOTHING) → async with conn.transaction():
  LOCK → STATE → state is None или not eligible(*state) → return NOTHING (транзакция закрывается без записи, как ветка ALREADY_TODAY)
  → stage_no = state[2] → REQUEST_KEY (rowcount 0 → ALREADY_TODAY) → send_message (ошибка → _SendFailed → откат → TRY_LATER) → SENT.
- Docstring submit_request: «FIND вне транзакции; STATE и eligible — под замком (lock-1b, Н1); запись — одна транзакция.»
- В docstring модуля строку про Н2 не добавлять. SQL-константы не менять.
- Создать и удалить: нет. Изменить apps/bot/tests/test_restart.py — новые тесты (§9).

## 7. Контракт
Коды заявки (NOTHING, SENT, ALREADY_TODAY, TRY_LATER) и тексты участнику прежние. Меняется только место чтения STATE: теперь под замком.

## 8. БД
Миграции нет. SQL и права app_bot прежние (SELECT participant_state уже есть, restart.py docstring).

## 9. Тесты
Новые в apps/bot/tests/test_restart.py (вызов restart.submit_request напрямую, bot = AsyncMock(), как в test_request_send_fail_rollback_try_later):
- test_request_state_read_under_lock: FakeConn() → код SENT; conn.log ==
  [(restart.FIND_BY_TG, (USER,)), "begin", (LOCK, (str(PID),)), (restart.STATE, (PID,)), (restart.REQUEST_KEY, (KEY_TODAY,)), "commit"];
  STATE ровно один раз.
- test_request_not_eligible_under_lock: parametrize — те же state, что в test_request_not_eligible_silence → код NOTHING;
  conn.log == [(restart.FIND_BY_TG, (USER,)), "begin", (LOCK, (str(PID),)), (restart.STATE, (PID,)), "commit"];
  bot.send_message не вызван; conn.keys == {}.
- test_request_not_found_no_lock: FakeConn(found=False) → NOTHING; conn.log == [(restart.FIND_BY_TG, (USER,))].
- В test_request_key_msk_date_and_topic_message добавить: sql.index(LOCK) < sql.index(restart.STATE).
Цели: bash tools/check.sh bot. Только в CI: job bot целиком (те же тесты).
Задетые тесты (правило «Т», сверено по @536ef66):
- test_restart.py — существующие тесты правки не требуют: весь порядок SQL submit_request ни один не сверяет;
  test_request_key_msk_date_and_topic_message проверяет LOCK < REQUEST_KEY; test_request_not_eligible_silence — нет отправок и REQUEST_KEY;
  test_request_send_fail_rollback_try_later и test_commit_fails_after_send — откат и ключи. Всё это при новом порядке верно.
- Другие тест-файлы бота, вызывающие submit_request, — ШТАБ сверяет grep до промпта. Упал тест вне списка → не чинить, «тест X вне списка» в ИТОГ, стоп.

## 10. Живые проверки
Без отдельной живой проверки: для заявки нужен участник с block_lives, а поведение покрыто тестами [ШТАБ-тех].
Выкат — образом bot вместе с lock-1a (PLAN §4); в Г0 — нет Traceback в логах bot.

## 11. Запреты
- AGENT-BRIEF.md §3. Не трогать life.py, decide, тексты и SQL-константы.
- Не выносить send_message из транзакции (Н2) и не добавлять lock_timeout (Н3) [ШТАБ-тех].
- FIND_BY_TG в транзакцию не переносить (вне задачи; tombstoned перепроверяет decide).
- CI не ждать.

## 12. Критерии готовности
- STATE и eligible в submit_request — после LOCK внутри транзакции; 3 новых теста и добавленная проверка зелёные; pytest бота зелёный.
- PR по AGENT-BRIEF §10.

## 13. Оценка
Исполнитель — Агент Opus 5.5 (замки — решение Автора 22.11), тем же промптом, что lock-1a, вторым PR.
Кредиты: вилку пишет ШТАБ по фактам Opus в STATE. Часы Автора: мерж после lock-1a.

## 14. РЕВЬЮЕР
Нет (initData, 18+, согласия, rate-limit, GRANT и оплата не затронуты) [ШТАБ-тех].
