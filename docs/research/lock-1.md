# lock-1 — единый замок участника (api, projector, бот)

Hash 89d8302, ИССЛЕДОВАНИЕ, З2, Правило К. Пути — @89d8302. A=apps/api/app; AT=apps/api/tests; B=apps/bot/bot; BT=apps/bot/tests; I2=docs/architecture/normative/I2-wave-b.md. Канон — только из вывода Git Bash Автора (HEAD 89d8302, метка конца есть). [ШТАБ] — факт проверен ШТАБом, в окне не перечитывался.

## 1. Канон

| Ступень К-2 | Источник | Ключ |
|---|---|---|
| 1 решения | DECISIONS.md, R-2026-11-21.md — целиком | молчат |
| 2 normative | I2:506–510 short_lived: kind pg_advisory_xact_lock; key_recipe "hashtext('participant:' \|\| pid)"; scope single_transaction; use_cases [life_op, pause_change, single_event_write] | participant:, hashtext (int4) |
| 2 normative | I2:460–463 life_ops sql: BEGIN; PERFORM pg_advisory_xact_lock(hashtext('life:' \|\| pid)); SELECT lives … FOR UPDATE | life:, hashtext |
| 3 блоки | 03, 07, 12, 14 — совпадения только «participant» в другом смысле (03:243; 07:178–243; 12:48, 138; 14:78, 252) | молчат |
| 4 build | не открывался (запрет старта) | не проверено |

Итог: канон — hashtext('participant:' || pid), int4. I2 противоречит сам себе: :462 'life:' против :508, где use_cases прямо включает life_op. [ШТАБ-тех, К-5] Прав :508: это общий рецепт с явным life_op; на нём код api (A/participant_lock.py:34) и D-27; 'life:' отделил бы life_op от pause_change, и события одного pid пошли бы в проектор не по порядку (docstring A/participant_lock.py). Правка канона — врезка в шапку I2 + OVERRIDES AD-xx (§5). I2:463 (FOR UPDATE participant_state) — вне lock-1: в коде жизни применяет проектор, life_ops пишет только события; не правим, отмечено. Ключ бота hashtextextended ни одной строке канона не соответствует.

## 2. Где берётся замок participant:pid

| Где | Функция | Транзакция | До замка | lock_timeout |
|---|---|---|---|---|
| A/participant_lock.py:34, :43 | lock_participant: :pid = str(pid), CAST(:pid AS text) | вызывающего | — | — |
| A/life_ops.py:279 | close_one | своё соединение на pid, один commit | ничего (SET LOCAL :278) | 5s |
| A/pause_ops.py:322 | часы пауз | своя на pid | ничего (SET LOCAL :321) | 5s |
| A/notify_ladder.py:325; A/notify_ops.py:441, :619 | [ШТАБ] | не читались | не проверено | не проверено |
| роутеры checkup, day, onboarding_form, pause (:323, :385), support | active_pid_locked | транзакция запроса | find_active_participant (SELECT) → замок → повторный SELECT | нет |
| A/projector.py:253 | свой ключ participant_state_projector; participant:pid не берёт (pause-api-a3 §1) | своя | — | — |
| B/life.py:179 | apply: FIND → LOCK → STATE → KEY → EVENT | одна conn.transaction | FIND | нет |
| B/revive.py:218 | apply: то же + AFTER, WRITEOFFS | одна | FIND | нет |
| B/pause.py:226 | decide: DECIDE_ROW → LOCK → DECIDE_CHECK → KEY_TTL → EVENT | одна | DECIDE_ROW | нет |
| B/restart.py:213 | submit_request: [вне tx] FIND_BY_TG, STATE, eligible → [tx] LOCK → REQUEST_KEY → send_message → commit | одна | FIND, STATE вне tx | нет |
| B/restart.py:243 | decide: FIND_BY_SHORT → LOCK → DECISION_KEY → STATE → EVENT | одна | FIND | нет |

life_ops.tick вызывается из run_forever проектора, но close_one работает в своём соединении. B/access.py:48 ('access_grants:') вне задачи: в прочитанных транзакциях вместе с participant: не встречается.

Текст ключа (замечание 3). api: CAST(:pid AS text), где :pid = str(pid). Бот: 'participant:' || %s, где %s = str(pid), а pid приходит из SELECT по колонке uuid (psycopg → uuid.UUID; str — нижний регистр с дефисами; uuid::text в PG того же вида). Тексты совпадают до символа; тест §4 берёт pid из БД.

Двойной замок и взаимоблокировка:
- Повтор того же ключа в одной транзакции не блокирует: advisory-замки Postgres реентерабельны в своём сеансе. В прочитанном коде повтора нет; роутеры построчно не проверены.
- Второго advisory-замка в одной транзакции с participant: в прочитанном нет. notify_* не читались: если одна транзакция берёт замки нескольких pid, важен порядок → «Надо дочитать» п.1. У часов 5s, поэтому там это даст таймаут, а не зависание.
- Строки: везде «сначала замок, потом запись», FOR UPDATE по registry нет, ключи idempotency содержат pid → цикла «замок ↔ строка» нет.

Находки:
- Н1 [ШТАБ п.4] restart.submit_request: STATE и eligible проверяются до транзакции и замка. Между ними /revive или restart_paid может снять block_lives → заявка уйдёт в тему для участника, который уже не eligible. restart_paid не запишется: decide перепроверяет refusal под замком. Вред — лишняя заявка в теме.
- Н2 submit_request держит замок, пока идёт bot.send_message (сеть). После варианта А роутеры api по этому pid (без lock_timeout) ждут; часы ждут до 5s и пропускают тик. Таймаут aiogram не проверен.
- Н3 у бота нет lock_timeout: после А бот ждёт замок api без предела. Транзакции api короткие. [ШТАБ-тех] принять.

## 3. Варианты

| | А: бот → hashtext | Б: api → hashtextextended | В: другой ключ |
|---|---|---|---|
| Канон | совпадает с I2:508 | против I2:508 → AD-xx | 'life:' (I2:462) рвёт порядок событий pid; иных ключей канон не даёт |
| Код | B/life.py:32 — одна строка; pause, restart, revive импортируют LOCK | A/participant_lock.py:34 + docstring | api и бот |
| Тесты «Т» | BT/test_life, test_pause, test_restart, test_revive — правки нет (сравнивают с импортированной LOCK); AT — не задеты; новые — §4 | AT/test_participant_lock.py: TRY_SQL (стр. 10) → hashtextextended(…, 0); другие литералы hashtext в AT — grep не делался | всё из А и Б |
| Выкат (PLAN §4) | бот↔api не исключают уже сейчас; окно перезапуска хуже не делает; после — исключают; откат бота = нынешнее состояние | роутеры, life_ops, pause_ops, notify_* перезапускаются не в одну секунду → api↔api теряют исключение, которое есть сегодня | худшее из обоих |
| D-27 | без правки | правка ключа | правка |
| Прочее | AGENT-BRIEF §6, STATE — верны | AGENT-BRIEF §6, docstring, STATE | — |

Совет ШТАБу: А. Основания: канон I2:508 (К-2); одна строка в одном месте; 4 теста бота не меняются; выкат не открывает новой дыры; D-27 и AGENT-BRIEF уже верны. 64 бита из Б не нужны: коллизия hashtext только лишне сериализует два pid и корректность не ломает. ШТАБ согласен (замечание 2).

## 4. Тест гонки

Причина [ШТАБ, замечание 1]: при seed 0 младшие 32 бита hashtextextended = hashtext (требование PG к extended hash). hashtext — int4, в pg_advisory_xact_lock(bigint) он расширяется со знаком, а старшие 32 бита int8 другие → ключи разные.

Место: AT/test_participant_lock_bot.py (новый), живой postgres CI api, фикстура db_engine; помощник _participant — копия из AT/test_participant_lock.py. SQL бота — ast-разбор файла apps/bot/bot/life.py (константа LOCK, без импорта aiogram); ровно один %s → :pid. Нет файла — тест падает (не skip). Видит ли job api каталог apps/bot — не проверено (ci.yml не читался) → «Надо дочитать» п.2; запасной путь — литерал в тесте + страж бота. pid — из SELECT pid FROM tg_user_registry → str(pid), как в боте; api — lock_participant(conn, pid).

| Тест | Держит conn1 | Пробует conn2 | Ожидание |
|---|---|---|---|
| test_key_bits | — | k = 'participant:' \|\| pid: hashtext(k)::int8 = hashtextextended(k, 0); то же с & 4294967295 | False; True |
| test_old_bot_key_not_exclusive | литерал старого SQL hashtextextended(…, 0) | TRY_SQL api | True — «до правки не исключали» |
| test_bot_lock_blocks_api | LOCK бота | TRY_SQL api | False; после rollback conn1 — True |
| test_api_lock_blocks_bot | lock_participant | LOCK бота с pg_try_advisory_xact_lock | False |
| test_api_waits_then_fails | LOCK бота | SET LOCAL lock_timeout = '200ms'; lock_participant | OperationalError, pgcode 55P03 |

Страж бота — BT/test_lock_key.py (новый, без БД): LOCK == "SELECT pg_advisory_xact_lock(hashtext('participant:' || %s))"; pause.LOCK, restart.LOCK, revive.LOCK — тот же объект, что life.LOCK.

## 5. Карточки

lock-1a — Агент Opus 5.5 (замки, решение Автора 22.11). Область: бот + тест api. Файлы: B/life.py (:32), BT/test_lock_key.py (новый), AT/test_participant_lock_bot.py (новый). Задетые тесты: BT/test_life, test_pause, test_restart, test_revive — правки нет (сравнение с константой); BT с БД (test_access, test_card, test_outbox, test_outbox_group, test_support) — LOCK не используют [проверить grep до промпта]; AT/test_participant_lock, AT/test_life_ops (:478) — не задеты (ключ api не меняется). До промпта — цикл DOCS (DESIGNER «Канон и решения»): врезка в шапку I2 и AD-xx «life_ops sql: замок — hashtext('participant:' || pid) по short_lived.key_recipe; 'life:' не используется». РЕВЬЮЕР: нет (initData, GRANT, оплата не затронуты) [ШТАБ-тех].

lock-1b — отдельно, после 1a, не блокер. B/restart.py submit_request: STATE и eligible — внутри транзакции после LOCK (Н1). Задетые: BT/test_restart.py — тесты submit_request с последовательностью SQL: STATE переезжает после LOCK; имена тестов — в окне КАРТОЧКИ (файл не читался). Н2 [ШТАБ-тех]: принять — если вынести отправку из транзакции, ключ не откатится при сбое Telegram. Почему отдельно: 1a — одна строка с доказательством; 1b меняет поведение и последовательность SQL в тестах, ревью раздельное.

## 6. DEFECTS-FOUND

Запись (≈ 690 Б):

    D-NN (lock-1, 04.12) — замки участника api и бота не исключают друг друга. api: hashtext('participant:' || pid) (A/participant_lock.py:34; канон I2-wave-b.md:508). Бот: hashtextextended('participant:' || pid, 0) (B/life.py:32). int4 расширяется со знаком, старшие 32 бита int8 другие → ключи разные: /life, /revive, рестарт, решение паузы пересекаются с роутерами и часами api. Исправление — lock-1a: бот на hashtext, тест гонки в CI api. I2:462 ('life:' || pid) противоречит :508 — врезка + AD-xx.

D-27 — без правки (ключ = вариант А). Размер: 23 646 + ≈ 700 = ≈ 24 350 из < 25 000.

## 7. Вопросы Автору

Нет. Ключ замка — техника (К-5, замечание 5). Противоречие I2:462 и :508 решается внутри канона: общий key_recipe прямо называет life_op, продуктового выбора нет.
Канон: проверено DECISIONS.md, R-2026-11-21.md (целиком), I2-wave-b.md:460–463 и :506–510, блоки 03, 07, 12, 14 (grep) — ключ задан :508; :462 противоречит.

## Надо дочитать (окно КАРТОЧКИ)

1. A/notify_ladder.py:325, A/notify_ops.py:441 и :619 (sed -n ±15) — один pid на транзакцию?
2. .github/workflows/ci.yml, job api — виден ли apps/bot.
3. grep -n -e LOCK -e hashtext -- apps/bot/tests apps/api/tests.
4. BT/test_restart.py — для 1b.

## Прочитано

| Путь | КБ | Главный факт |
|---|---:|---|
| docs/process/DESIGNER.md | 22,0 | файл исследования ≤ 15 КБ, правило «Т», врезка + AD для normative |
| docs/process/PACK.md | 12,7 | метка конца есть; части, END, шаги |
| docs/STATE.md | 19,8 | писатель событий pid берёт participant:pid до INSERT |
| AGENT-BRIEF.md | 17,1 | §6: замок api — hashtext |
| docs/decisions/DECISIONS.md | 8,1 | о ключе замка молчит |
| docs/decisions/R-2026-11-21.md | — | паузы, 409; о замке молчит |
| docs/process/CANON-CHECK.md | 4,9 | К-2, К-4, К-5 |
| A/participant_lock.py | 3,3 | :34 hashtext; str(pid) |
| AT/test_participant_lock.py | 2,4 | TRY_SQL — литерал hashtext |
| B/life.py | 8,1 | :32 hashtextextended; apply FIND → LOCK |
| B/pause.py | 9,9 | decide DECIDE_ROW → LOCK |
| B/restart.py | 11,9 | submit_request: STATE до замка, Telegram под замком |
| B/revive.py | 10,5 | apply FIND → LOCK; preview без замка |
| docs/research/pause-api-a3.md | 14,0 | §2: часы 5s, замок первым; бот↔api не исключают |
| docs/research/pause-2.md | 18,1 | §7: 'life:' против participant: |
| A/life_ops.py (по необходимости) | 17,7 | close_one: SET LOCAL 5s → замок первым, своё соединение |

Итого ≈ 180 КБ + R-2026-11-21 + вывод Git Bash. Репозиторий не менялся, тесты не запускались.
