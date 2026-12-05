# lock-1a — бот берёт замок участника ключом api (hashtext) + тест гонки

## 1. Паспорт
- id: lock-1a · заголовок PR: «fix(bot): замок участника — ключ api hashtext (lock-1a)» · ветка: fix/lock-1a
- Режим: Р1 (Агент Opus 5.5). Зависит от: — . До промпта нужен цикл DOCS AD-xx (раздел «Канон и решения»).
- Пачка: lock-1a → lock-1b (docs/tasks/lock-1b.md). Основание — docs/research/lock-1.md (в main #351).

## 2. Цель
Бот (/life, /revive, рестарт, решение паузы) берёт замок participant:pid ключом hashtextextended(…, 0), а api — ключом hashtext(…).
Это разные ключи: int4 расширяется со знаком, а старшие 32 бита int8 другие. Поэтому бот и api по одному pid друг друга не исключают,
и порядок событий pid для проектора не гарантирован (research §2, §4). Задача: перевести бот на ключ api одной строкой (вариант А, research §3)
и доказать это тестом гонки на живом postgres в CI api и стражем ключа в тестах бота.

## 3. Решения Автора и ШТАБа
- Research lock-1 ШТАБ принял целиком (#351): вариант А [ШТАБ-тех, К-5].
- Модель Агента (решение Автора 22.11, docs/STATE.md): «простые задачи — Sonnet 5 (со слов Автора вдвое дешевле Opus), сложные — Opus 5.5». Замки → Opus 5.5.
- DECISIONS.md и R-2026-11-21.md о ключе замка молчат (research §1).

## 4. Выдержки архитектуры (по research lock-1 §1, вывод Git Bash Автора @89d8302)
- I2-wave-b.md:506–510, short_lived: kind pg_advisory_xact_lock; key_recipe "hashtext('participant:' || pid)"; scope single_transaction; use_cases [life_op, pause_change, single_event_write].
- I2-wave-b.md:460–463, life_ops sql: PERFORM pg_advisory_xact_lock(hashtext('life:' || pid)) — противоречит :508 (см. ниже).
- docs/STATE.md, «Для задач И2»: «каждый писатель событий существующего pid берёт замок participant:pid до INSERT».
- По коду: apps/api/app/participant_lock.py:34 — SELECT pg_advisory_xact_lock(hashtext('participant:' || CAST(:pid AS text))), :pid = str(pid).
- По коду: apps/bot/bot/life.py:32 — SELECT pg_advisory_xact_lock(hashtextextended('participant:' || %s, 0)), %s = str(pid).
- Текст ключа совпадает до символа: str(uuid.UUID) — нижний регистр с дефисами (research §2, замечание 3).

## Канон и решения
- (а) Используется: I2:506–510 (short_lived.key_recipe); I2:460–463 (life_ops).
- (б) DECISIONS.md не противоречит. Канон противоречит сам себе: :462 'life:' против :508, где use_cases включает life_op.
- (в) [ШТАБ-тех, К-5] канон: I2:508; :462 исправляет DOCS до промпта (AD-xx). Врезку в шапку I2 и запись OVERRIDES AD-xx
  «замок участника — hashtext('participant:' || pid)» делает ШТАБ циклом DOCS → sync ДО промпта Агенту. Агент канон не трогает.
- I2:463 (FOR UPDATE participant_state) — вне lock-1 (research §1). D-27 — без правки.

## 5. ЧТО ПРОЧИТАТЬ (Агент)
- apps/bot/bot/life.py — 8,1 КБ (правка :32 и docstring).
- apps/api/app/participant_lock.py — 3,3 КБ (lock_participant, ключ api).
- apps/api/tests/test_participant_lock.py — 2,4 КБ (образец: _participant, TRY_SQL на стр. 10).
- apps/api/tests/conftest.py — 9,4 КБ (db_engine; wait_for_lock_waiter на стр. 220).
- Чтение КОДЕРА ≈ 23,2 КБ плюс AGENT-BRIEF.md, DECISIONS.md и эта карточка.
- pause.py, restart.py, revive.py не открывать: страж проверяет их через импорт.

## 6. Файлы
- Изменить apps/bot/bot/life.py: строка 32 → LOCK = "SELECT pg_advisory_xact_lock(hashtext('participant:' || %s))";
  в docstring модуля добавить строку «Замок participant:pid — ключ api (app/participant_lock.py), hashtext; канон I2:508 (lock-1a)».
- Создать apps/api/tests/test_participant_lock_bot.py — тест гонки (§9).
- Создать apps/bot/tests/test_lock_key.py — страж ключа (§9).
- Удалить: нет.

## 7. Контракт
Эндпоинтов, полей и кодов ответов задача не меняет. Меняется только SQL-константа LOCK бота. Её импортируют pause, restart и revive (research §3).

## 8. БД
Миграции нет. Таблицы не меняются; expected_tables.txt не трогать.

## 9. Тесты
apps/api/tests/test_participant_lock_bot.py (живой postgres CI api, фикстура db_engine; в sandbox пропуск — это норма):
- Константы: BOT_LOCK_SQL = "SELECT pg_advisory_xact_lock(hashtext('participant:' || %s))" — литерал, равный apps/bot/bot/life.py:LOCK
  (job api работает в apps/api, бот не импортируется; равенство сторожит apps/bot/tests/test_lock_key.py). OLD_BOT_LOCK_SQL — прежний
  литерал с hashtextextended(…, 0). Помощник: assert sql.count("%s") == 1, затем замена %s → :pid; try-вариант —
  pg_advisory_xact_lock → pg_try_advisory_xact_lock. TRY_SQL api — копия литерала из test_participant_lock.py:10.
- pid — из RETURNING pid (помощник _participant — копия из test_participant_lock.py, tg_user_id 7101…7106), параметр str(pid), как у бота.
- test_key_bits: при k = 'participant:' || pid выражение hashtext(k)::int8 = hashtextextended(k, 0) → False; (hashtext(k)::int8 & 4294967295) = (hashtextextended(k, 0) & 4294967295) → True.
- test_old_bot_key_not_exclusive: holder берёт OLD_BOT_LOCK_SQL, other — TRY_SQL api → True (до правки не исключали).
- test_bot_lock_blocks_api: holder берёт BOT_LOCK_SQL, other — TRY_SQL api → False; rollback обоих → TRY_SQL → True.
- test_api_lock_blocks_bot: holder — lock_participant(holder, pid); other — try-вариант BOT_LOCK_SQL → False.
- test_api_waits_then_fails: holder берёт BOT_LOCK_SQL; other — SET LOCAL lock_timeout = '200ms', затем lock_participant →
  sqlalchemy.exc.OperationalError, код 55P03 (getattr(e.orig, "sqlstate", None) или pgcode).
- test_bot_waits_for_api: holder — lock_participant, backend pid = SELECT pg_backend_pid(); поток выполняет BOT_LOCK_SQL на other;
  wait_for_lock_waiter(db_engine, backend_pid) → True; holder.rollback(); поток завершается не дольше 5 с.
- Соединения закрывать в finally (как в test_second_session_cannot_take_lock).
apps/bot/tests/test_lock_key.py (без БД):
- test_lock_literal: life.LOCK == "SELECT pg_advisory_xact_lock(hashtext('participant:' || %s))" и life.LOCK.count("%s") == 1;
  комментарий: «литерал = BOT_LOCK_SQL в apps/api/tests/test_participant_lock_bot.py — менять вместе».
- test_modules_share_lock: pause.LOCK is life.LOCK, restart.LOCK is life.LOCK, revive.LOCK is life.LOCK.
- test_no_extended_participant_key: ни один файл apps/bot/bot/*.py не содержит «hashtextextended('participant:'» (чужие ключи, например access_grants:, не проверяются).
Цели: bash tools/check.sh api bot. Только в CI: все тесты test_participant_lock_bot.py (REQUIRE_DB_TESTS=1).
Задетые тесты (правило «Т»):
- BT/test_life.py, test_pause.py, test_restart.py, test_revive.py — правки нет: сравнивают с импортированной LOCK (research §5).
- AT/test_participant_lock.py:10 и AT/test_day_test_enter.py:22 (литерал hashtext) — не меняются, ключ api тот же (указание ШТАБа 2).
- AT/test_life_ops.py (:478) — не задет (research §5). Тесты с wait_for_lock_waiter (test_day_report_submit.py:433, test_day_window.py:303, test_day_writers.py:97) — не задеты.
- Упал тест вне списка → не чинить, «тест X вне списка» в ИТОГ, стоп.

## 10. Живые проверки (после выката: api и бот пересобираются в одном выкате, PLAN §4)
Бэкап не нужен (миграции нет). Только тестовые участники А2/А3; номера и pid в чат и репо не писать.
1. Г0 выката: 7/7 Up; в логах bot нет Traceback.
2. psql владельцем (вход — по infra/SERVER-IRONCLAD.md): SELECT pid FROM tg_user_registry WHERE short_no = <номер А2>;
3. В той же psql:
       BEGIN;
       SELECT pg_advisory_xact_lock(hashtext('participant:' || '<pid А2>'));
4. В Рабочей группе: /life #<номер А2> -1 (если жизней 3) или +1 (если меньше 3) → «Подтвердить». Ожидание: ответа бота нет, пока транзакция psql открыта.
5. Не позже чем через ≈ 10 с выполнить в psql ROLLBACK; → бот за несколько секунд отвечает «готово» (LIFE_DONE).
6. Обратной командой /life вернуть жизни А2 к исходным; проектор применил (lives как до шага 4).
Итог: до ROLLBACK ответа нет, после — есть → бот и api исключают друг друга.

## 11. Запреты
- AGENT-BRIEF.md §3: docs/architecture/**, .github/**, .githooks/**, .env; в main не пушить; новые зависимости нельзя.
- Не трогать apps/api/app/** (ключ api не меняется), apps/api/tests/conftest.py и apps/bot/bot/restart.py (это lock-1b).
- Не добавлять lock_timeout в бот (Н3 принят, research §2) [ШТАБ-тех]. Тест api не импортирует apps/bot и не читает его файлы — только литерал.
- pause.LOCK или revive.LOCK — не импорт из bot.life (тест «is» падает) → не чинить, вопрос ШТАБу в ИТОГ.
- CI не ждать (AGENT-BRIEF §5).

## 12. Критерии готовности
- life.LOCK — ключ hashtext; pytest бота зелёный локально; в api новые тесты пропущены без БД.
- В CI зелёные api (6 новых тестов) и bot (3 новых); остальные 5 проверок CI зелёные.
- PR по AGENT-BRIEF §10; отличия от карточки перечислены.

## 13. Оценка
Исполнитель — Агент Opus 5.5 (замки — решение Автора 22.11). a и b — одним промптом (вместе 5 файлов ≤ 10), два PR по очереди: сначала a.
Кредиты: вилку пишет ШТАБ по фактам Opus в STATE. Часы Автора: промпт, мерж, живая проверка §10 в общем выкате.

## 14. РЕВЬЮЕР
Нет: initData, 18+, согласия, rate-limit, роли/GRANT и оплату задача не трогает [ШТАБ-тех].
