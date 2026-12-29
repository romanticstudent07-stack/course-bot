# Исследование panel-revive-1 — /revive и /life на ядро Панели
Окно ИССЛЕДОВАНИЕ, З1, 29.12.2026. Все ссылки — @b1eca2f. bot/ = apps/bot/bot/, tests/ = apps/bot/tests/, core-bot = docs/tasks/panel-core-bot.md.
[П] = [ШТАБ-тех, К-5, предложение окна]. Миграции, config.py, card.py и проектор не читались. Канон 17-99 — по выдержкам core-bot §4.

## А. Сейчас
| | /life | /revive |
|---|---|---|
| Вход | чат = WORK_GROUP_ID, тема любая; автор в ACCESS_ADMIN_IDS; иначе молчание и лог, без БД | так же |
| Разбор | [#N] ±1…3, знак обязателен | [#N] [М.Д], 1…999; без М.Д — день 1 текущего модуля |
| Цель | #N или reply на пост бота (card.number_from_reply) | так же |
| Предпросмотр | FIND, STATE, check; без записи и замка | ещё AFTER, WRITEOFFS |
| «Подтвердить» | FIND, LOCK, STATE, check, KEY, EVENT | FIND, LOCK, STATE, check, AFTER, WRITEOFFS, KEY, EVENT |
| Событие | life_op {delta, reason: author_cmd} | revive_by_author {target {stage_no, module_no, day_no}, lives_returned} |
| actor, роль | bot, owner | bot, owner |
| Ключ | life_op:{pid}:{op}, kind life_op | revive:{pid}:{op}, kind revive |
| Кнопки | life:y:… / life:n | rvb:y:… / rvb:n |
| Участнику | ничего | REVIVE_USER после COMMIT |

- Файлы: bot/life.py, life_handlers.py, revive.py, revive_handlers.py; тексты LIFE_*, REVIVE_* — bot/texts.py.
- Ключи лежат в idempotency_keys, ttl — DEFAULT 1 ч (docstring life.py, revive.py). Пункт core-bot §15 «ключ /revive» закрыт, ключ /life подтверждён.
- Предпросмотр старше 1 ч → *_STALE, в БД не ходит. Итог дописывается к предпросмотру.
- LOCK — hashtext('participant:' || pid), один для обеих команд и ядра.
- Роутеры (bot/app.py): card → life → revive в ветке card_enabled; panel — последний. Первый совпавший роутер забирает команду: при двух подключённых ядро /life не получит.

## Б. Сопоставление с Operation
| Поле | life | revive |
|---|---|---|
| participant / one_shot | True / False | True / False |
| parse | life.parse_args → {delta} | revive.parse_args → {module_no, day_no} |
| ask | None: нет параметра → USAGE, как сейчас | None |
| preview | check → Refusal(код, текст) или LIFE_PREVIEW | так же, REVIVE_PREVIEW |
| expected | alive, phase, blocked, lives | alive, phase, blocked, stage, module, day, returned |
| audit_params | {delta} | {module_no, day_no}; null — по умолчанию |
| write_event | life.EVENT | revive.EVENT |
| result_text | LIFE_DONE | REVIVE_DONE |

Правила для карточки [П]:
1. «#N» ядро уже сняло. Если parse_args снова вернул номер («/life #42 #43 +1») → USAGE, иначе команда молча уйдёт на #42.
2. alive = строка tg_user_registry по pid с tombstoned_at IS NULL. На «Да» ядро FIND не повторяет, а команды сейчас повторяют.
3. blocked = has_flag(block_lives), а не весь status_flags: чужой флаг не должен давать отказ.
4. Номер для предпросмотра операция читает сама: SELECT short_no по pid. Ядро short_no в операцию не передаёт.
5. one_shot для /revive не подходит: ключ бессрочный (В4), второй блок того же участника получил бы «Уже принято».
6. check на «Да» ядро не вызывает. Замена — expected содержит все входы check: совпало → результат тот же.

watch_kinds (долг #474) [П]: ("life_op", "revive_by_author", "restart_paid") для обеих.
- Основание: это виды событий про жизни и блок, найденные в коде бота (life.EVENT, revive.EVENT, revive.AFTER).
- Уже применённое изменение ловит expected; watch_kinds ловит событие, которое проектор ещё не применил.
- Не проверено: kind автосписания за пропуск и смены фазы (muted, erased). Нужен список kinds из docstring проектора.
- Вид события /revert добавит карточка /revert.

Чего ядру не хватает:
- Я1. Нет действия после COMMIT: REVIVE_USER отправить негде. [П] write_event возвращает Notice(tg_user_id, text) или None; Outcome получает поле notice = None; panel_handlers шлёт после итога, ошибка — WARNING.
- Я2. write_event не видит сверенное состояние. Повторное чтение даст гонку, если проектор не берёт замок (не проверено). [П] четвёртый аргумент expected — то, что сверено под замком.
- Я3. _finish заменяет предпросмотр итогом: из группы пропадают номер и «было → стало». [П] дописывать итог, как сейчас.
- Я4. Нет участника → всегда PANEL_TARGET_REQUIRED, даже для #N, которого нет, и для «/life» без аргументов. [П] цели нет: сначала parse, его отказ → текст операции и аудит rejected; номер не найден → новый PANEL_TARGET_NOT_FOUND «Участник не найден.»
- Я5. Событие, записанное до предпросмотра и ещё не применённое, не ловится (core-bot §7.5). У app_bot нет прав на отметку проектора (список прав — bot-life-1 §4). [П] оставить принятое ограничение life.py: границы жизней проверит проектор. Последствия: предпросмотр второго /life может показать старое число; второй /revive пропустит проектор, но участник получит второе сообщение.

## В. Отличия «сейчас → на ядре» (с Я1–Я4)
| Что | Сейчас | На ядре | Основание |
|---|---|---|---|
| Кто | ACCESS_ADMIN_IDS | owner из panel_whitelist | В1 |
| Чужой | молчание, лог | молчание, ещё аудит ignored / role_denied | 17-99 whitelist |
| Срок | 1 ч от сообщения | 10 минут от команды, время БД | 17-99 timeout_min |
| Кнопки | [Подтвердить] [Отмена] | [Отмена] [Да] | 17-99 two_step |
| Два предпросмотра на участника | оба живые | новый отменяет старый | 17-99 concurrency |
| Чужой предпросмотр | нажмёт любой из списка | только начавший | 17-06 NR-17.9 |
| Состояние изменилось, но допустимо | запишет | «Данные изменились» | 17-99 stale_expected |
| Стало недопустимо | текст причины | «Данные изменились» | там же |
| Второе нажатие | «Уже записано» | «Мастер устарел или отменён», итог цел | 17-99 dialog_id_not_found |
| Отказы до «Да» | LIFE_*, REVIVE_* | те же тексты, ещё аудит rejected | core-bot §7.3 |
| /revive или /life +1 без цели | *_USAGE | PANEL_TARGET_REQUIRED | ядро |
| Сбой БД | *_TRY_LATER, предела нет | PANEL_TRY_LATER, предел 3 с | 17-99 db_timeout_s |
| «Отмена» | без БД | пишет аудит, БД нужна | 17-99 |
| Аудит | нет | panel_audit в транзакции события | 17-99 audit |
| Сообщение участнику | есть у /revive | есть (Я1) | сохраняем |

Риск: COMMIT прошёл, а ответ БД потерян. Сейчас повтор даёт «Уже записано», на ядре — «Мастер устарел», и Автор может повторить /life +1. Для точного ответа нужна строка мастера до уборки или право на dialog_id; вопрос уже стоит в core-bot §15. До решения — проверять /card.

## Г. Ключи
- [П] На ядре только operation_key; в idempotency_keys операция не пишет. Ключ обычный: actor, cmd, pid, dialog_id.
- Старый путь (Панель выключена) сохраняет свой ключ.
- Два ключа вместе пользы не дают: op и dialog_id новые у каждого предпросмотра.
- Повтор той же кнопки — второго события нет. Новая команда — новый мастер и новое событие, как сейчас.

## Д. Флаг PANEL_ENABLED
| Вариант | Плюсы | Минусы |
|---|---|---|
| Д1. false — старые роутеры; true — только ядро | откат флагом; старые тесты целы | две ветки кода на время |
| Д2. Старый код удалить сразу | одна ветка | при false команд нет; тесты переписывать |
| Д3. true — ядро, остальным старый путь | никто не потеряет доступ | против В1, действия мимо аудита |

- [П] Д1: в app.py роутеры life и revive подключать, только если не config.panel_enabled. Старый код убрать отдельной карточкой после живой проверки.
- Флаг true, а owner нет в panel_whitelist → /life и /revive молчат и для Автора, в аудите ignored. До включения внести owner (core-bot §10).
- Кнопки, выданные до переключения, после него не отвечают в обе стороны: команду повторить.
- Условия card_enabled и panel_enabled разные; config.py не читался.

## Е. Миграция
Не нужна, по коду и карточкам:
- kind и INSERT те же, что сейчас; CHECK на kind не помешает. Текст 0005 не читался; bot-life-1 §4 даёт «kind text NOT NULL».
- Чтение: tg_user_registry (pid, tg_user_id, tombstoned_at, short_no), participant_state, life_writeoffs, participant_events (id, pid, kind) — права есть (docstring revive.py).
- Таблицы Панели и права — 0025 (docstring panel_db.py). Файлы миграций — не проверено.

## Ж. Задетые тесты
| Файл · тест | Правка |
|---|---|
| tests/test_panel_handlers.py · test_no_working_operations_yet | [o.name for o in OPERATIONS] == ["life", "revive"]; переименовать |
| там же · test_real_dispatcher_order_and_legacy | life и revive нет в names; «/life» → LIFE_USAGE, в аудите одна строка rejected, reason usage |
| там же · test_wizard_full_path | edit.text == "предпросмотр\n\nПринято." (Я3) |
| там же · test_cancel_button | текст "предпросмотр\n\n" + PANEL_CANCELLED (Я3) |
| tests/test_panel.py · FakeOp.write_event | добавить аргумент expected (Я2) |
| там же · test_target_required_no_row | для 7 — PANEL_TARGET_NOT_FOUND (Я4) |

Не задеты при Д1:
- test_life.py, test_revive.py: в cfg() Панель выключена, роутеры на месте.
- test_legacy_and_common_not_taken: операции заданы явно.
- test_panel_registry.py: статус LEGACY и роли прежние.
- test_support.py: проверяет только имя support. В test_pause.py сверки sub_routers нет, вопреки старту; там число текстов PAUSE_*.
Не читались: test_card*, test_access, test_restart, test_bot — ШТАБу найти в них sub_routers и panel_flag.

## З. Правки канона
Файлы 17-* не открывались: тексты «найди → замени» — до карточек.
- 17-01, 17-07, 17-08 · добавить /revive (panel-1 §8 п.1).
- 17-07 · /life в sleeping: при block_lives или 0 жизней +N — отказ «используй revive» (п.3; R-2026-11-15 §2 А2).
- Сверх п.1 и п.3, решает ШТАБ: debt/02-C3 · «life_delta … scope: always» расходится с Р-20 (отказ при 0).

## И. Карточки
| № | Карточка | Файлы | Исполнитель | Чтение |
|---|---|---|---|---|
| 1 | panel-ops-core: Я1–Я4 | panel.py, panel_db.py, panel_handlers.py, texts.py, test_panel.py, test_panel_handlers.py | Агент: точечные правки общего слоя; РЕВЬЮЕР | ≈ 95 КБ + test_panel.py |
| 2 | panel-revive-move: операции, Д1 | создать panel_ops.py, test_panel_ops.py; изменить panel_handlers.py (OPERATIONS), app.py, test_panel_handlers.py | Агент: меняет рабочие команды; РЕВЬЮЕР | ≈ 106 КБ + test_panel.py |

- Порядок строгий: 1 → 2. Обе не выкатываются отдельно от 0025.
- В чтение вошли AGENT-BRIEF и DECISIONS; карточка и test_panel.py (размер не замерен) — сверху.
- КОДЕРУ карточка 1 невыгодна: ради нескольких строк он выдаёт шесть файлов целиком.
- Удаление старого пути — позже, после живой проверки.

## К. Вопросы
Автору: нет. Канон: проверено DECISIONS, R-2026-12-27, R-2026-11-15 §2, debt/02-C3, 17-99 и 17-06 (выдержки) — отличия §В закрыты каноном и В1 или сохраняются Я1–Я4.
ШТАБу [ШТАБ-тех, К-5, предложение окна]:
1. Доработка ядра Я1–Я4 — да?
2. Флаг — Д1?
3. Ключ — только operation_key?
4. watch_kinds — три вида из §Б, дополнить после docstring проектора?
5. Я5 и риск потерянного ответа — принять как есть?

## Л. Чтение
Надо дочитать до карточек:
- docstring apps/api/app/projector.py: kinds, замок participant:pid (файл 80 КБ — выдержка от ШТАБа).
- Миграции 0005, 0007, 0025: CHECK и GRANT.
- bot/config.py: card_enabled, panel_enabled.
- 17-01, 17-07, 17-08: точные места правок.
- Тесты из «Не читались» в §Ж.

Прочитано (КБ · факт):
- DESIGNER 22,0; PACK 12,9; CANON-CHECK (не замерен) — правила окна и вопросов.
- STATE 19,6; AGENT-BRIEF 17,3 — сервер и запреты.
- DECISIONS 8,2; R-2026-12-27 2,0 — В1, В4.
- R-2026-11-15 15,5 — §2 А2: revive переедет в Панель (файл открылся целиком).
- panel-1 12,2 — строка panel-revive-move.
- revive.py 10,5; revive_handlers.py 8,4 — ключ revive:{pid}:{op}, сообщение участнику.
- life.py 8,2; life_handlers.py 7,4 — ключ life_op:{pid}:{op}.
- panel.py 7,5; panel_db.py 15,4 — Operation, шаги «Да».
- panel_handlers.py 11,9; panel_registry.py 4,6 — OPERATIONS пуст, LEGACY.
- panel_store.py 4,9 — срок 10 минут.
- app.py 12,5; texts.py 20,2 — порядок роутеров, тексты.
- test_revive.py 17,2; test_life.py 12,6 — Панель в cfg() выключена.
- test_panel_handlers.py 14,6; test_panel_registry.py 7,0 — четыре правки и ноль правок.
- debt/02-C3 4,6 — revive = жизнь и откат одной транзакцией.
- panel-core-bot 28,2 — контракт ядра, §15 (файл открылся целиком).
- bot-revive-1 17,9; bot-life-1 13,3 — права, риск Ш3.
- Сверх списка (не замерены): test_panel.py — FakeOp и FakeDb ядра; test_support.py, test_pause.py — указание 6 старта.
