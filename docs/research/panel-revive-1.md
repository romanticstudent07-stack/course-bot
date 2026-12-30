# Исследование panel-revive-1 — /revive и /life на ядро Панели
Окно ИССЛЕДОВАНИЕ, З2, 30.12.2026, @b1eca2f. bot/ = apps/bot/bot/, tests/ = apps/bot/tests/, core-bot = docs/tasks/panel-core-bot.md.
[П] — предложение окна; решения ШТАБа — §К. (Ф) — факт ШТАБа, сам файл окно не читало. 17-99 — по core-bot §4.

## А. Сейчас
| | /life | /revive |
|---|---|---|
| Вход | чат WORK_GROUP_ID, тема любая; автор в ACCESS_ADMIN_IDS; иначе молчание и лог, без БД | так же |
| Разбор | [#N] ±1…3, знак обязателен | [#N] [М.Д], 1…999; без М.Д — день 1 текущего модуля |
| Цель | #N или reply на пост бота | так же |
| Предпросмотр | FIND, STATE, check; без записи и замка | ещё AFTER, WRITEOFFS |
| «Подтвердить» | FIND, LOCK, STATE, check, KEY, EVENT | FIND, LOCK, STATE, check, AFTER, WRITEOFFS, KEY, EVENT |
| Событие | life_op {delta, reason: author_cmd} | revive_by_author {target {stage_no, module_no, day_no}, lives_returned} |
| actor, роль | bot, owner | bot, owner |
| Ключ | life_op:{pid}:{op} | revive:{pid}:{op} |
| Кнопки | life:y:… / life:n | rvb:y:… / rvb:n |
| Участнику | ничего | REVIVE_USER после COMMIT |

- Ключи — в idempotency_keys, ttl 1 ч (docstring life.py, revive.py).
- Предпросмотр старше 1 ч → *_STALE без БД. Итог дописывается к предпросмотру.
- LOCK = hashtext('participant:' || pid), тот же у ядра.
- Роутеры (bot/app.py): card → life → revive, panel — после них; команду берёт первый совпавший.
- Проектор v10 (Ф, docstring 1–70): условия life_op author_cmd те же, что в life.check; итог 0 → block_lives и sleeping. Автосписание missed_days — тоже life_op, только −1.
- Замок participant:pid держат те, кто пишет события (Ф, projector.py:154, :210–216). Берёт ли его проектор при применении — не проверено.

## Б. Сопоставление с Operation
| Поле | life | revive |
|---|---|---|
| participant / one_shot | True / False | True / False |
| parse | life.parse_args → {delta} | revive.parse_args → {module_no, day_no} |
| ask | None: нет параметра → USAGE | None |
| preview | check → Refusal или LIFE_PREVIEW | check → Refusal или REVIVE_PREVIEW |
| expected | alive, phase, blocked, lives | alive, phase, blocked, stage, module, day, returned |
| watch_kinds | §К п.4 | §К п.4 |
| audit_params | {delta} | {module_no, day_no}; null — по умолчанию |
| write_event | life.EVENT | revive.EVENT |
| result_text | LIFE_DONE | REVIVE_DONE |

Правила для карточки [П]:
1. «#N» ядро уже сняло. parse_args снова дал номер («/life #42 #43 +1») → USAGE, иначе команда уйдёт на #42.
2. alive = строка tg_user_registry по pid с tombstoned_at IS NULL: на «Да» ядро FIND не повторяет.
3. blocked = has_flag(block_lives), не весь status_flags.
4. short_no для предпросмотра операция читает по pid сама.
5. one_shot для /revive не подходит: ключ бессрочный (В4), второй блок дал бы «Уже принято».
6. check на «Да» ядро не вызывает: его заменяет expected, где есть все входы check.

Чего не хватает ядру (решения — §К п.1, п.5):
- Я1. Нет действия после COMMIT: REVIVE_USER отправить негде. write_event возвращает Notice(tg_user_id, text) или None; Outcome получает notice = None; panel_handlers шлёт после итога.
- Я2. write_event не видит сверенное состояние, повторное чтение может дать гонку. Четвёртый аргумент expected — то, что сверено под замком.
- Я3. _finish заменяет предпросмотр итогом: пропадают номер и «было → стало». Дописывать итог, как сейчас.
- Я4. Нет участника → всегда PANEL_TARGET_REQUIRED, даже для несуществующего #N и «/life» без аргументов. Цели нет: сначала parse, его отказ → текст операции и аудит rejected. Номер не найден → PANEL_TARGET_NOT_FOUND.
- Я5. Событие, записанное до предпросмотра и ещё не применённое, не ловится (core-bot §7.5). Второй /life покажет старое число, границы проверит проектор; второй /revive проектор пропустит, но участник получит второе сообщение.

## В. Отличия «сейчас → на ядре» (с Я1–Я4)
| Что | Сейчас | На ядре | Основание |
|---|---|---|---|
| Кто | ACCESS_ADMIN_IDS | owner из panel_whitelist | В1 |
| Чужой | молчание, лог | молчание, аудит ignored / role_denied | 17-99 whitelist |
| Срок | 1 ч от сообщения | 10 минут от команды, время БД | 17-99 timeout_min |
| Кнопки | [Подтвердить] [Отмена] | [Отмена] [Да] | 17-99 two_step |
| Два предпросмотра на участника | оба живые | новый отменяет старый | 17-99 concurrency |
| Чужой предпросмотр | нажмёт любой из списка | только начавший | 17-06 NR-17.9 |
| Состояние изменилось, но допустимо | запишет | «Данные изменились» | 17-99 stale_expected |
| Стало недопустимо | текст причины | «Данные изменились» | там же |
| Второе нажатие | «Уже записано» | «Мастер устарел или отменён», итог цел | 17-99 dialog_id_not_found |
| Отказы до «Да» | LIFE_*, REVIVE_* | те же, ещё аудит rejected | core-bot §7.3 |
| /revive, /life +1 без цели | *_USAGE | PANEL_TARGET_REQUIRED | ядро |
| Сбой БД | *_TRY_LATER, предела нет | PANEL_TRY_LATER, предел 3 с | 17-99 db_timeout_s |
| «Отмена» | без БД | аудит, БД нужна | 17-99 |
| Аудит | нет | panel_audit в транзакции события | 17-99 audit |
| Сообщение участнику | есть у /revive | есть (Я1) | сохраняем |

Риск: COMMIT прошёл, ответ БД потерян. Сейчас повтор даёт «Уже записано», на ядре — «Мастер устарел», и Автор может повторить /life +1. В таком случае сначала смотреть /card.

## Г. Ключи
Решение — §К п.3. Ключ обычный: actor, cmd, pid, dialog_id. Старый путь пишет свой ключ, как сейчас. Повтор той же кнопки второго события не даёт; новая команда — новое событие, как сейчас.

## Д. Флаг PANEL_ENABLED
Решение Д1 — §К п.2. Отклонены: Д2 (удалить старый код сразу) — нет отката флагом; Д3 (остальным старый путь) — против В1.
- panel_enabled = флаг и заданы BOT_DATABASE_URL, WORK_GROUP_ID; card_enabled — эти же и CARDS_TOPIC_ID, ACCESS_ADMIN_IDS (Ф, config.py:23, :233–234).
- Панель включена → только ядро, даже без карточек. Флаг true, а переменной нет → Панель выключена, старые роутеры работают при card_enabled.
- owner не в panel_whitelist → молчание и для Автора. На сервере owner внесён (Ф).
- Кнопки, выданные до переключения, после него не работают: команду повторить.

## Е. Миграция
Не нужна, по коду и карточкам: kind и INSERT те же, что сейчас; права на чтение есть (docstring revive.py); 0025 на сервере (Ф). CHECK и GRANT в файлах 0005, 0007, 0025 — не проверено.

## Ж. Задетые тесты
| Файл · тест | Правка |
|---|---|
| test_panel_handlers.py · test_no_working_operations_yet | [o.name for o in OPERATIONS] == ["life", "revive"]; переименовать |
| там же · test_real_dispatcher_order_and_legacy | life и revive нет в names; «/life» → LIFE_USAGE, в аудите одна строка rejected, reason usage |
| там же · test_wizard_full_path | edit.text == "предпросмотр\n\nПринято." (Я3) |
| там же · test_cancel_button | "предпросмотр\n\n" + PANEL_CANCELLED (Я3) |
| test_panel.py · FakeOp.write_event | аргумент expected (Я2) |
| там же · test_target_required_no_row | для 7 — PANEL_TARGET_NOT_FOUND (Я4) |

Не задеты при Д1 (поиск по всей apps/bot/tests — Ф):
- test_panel_handlers.py :289 и :304–305 — считают только роутер panel.
- test_life.py:317–318, test_revive.py:420–421 — в cfg() Панель выключена.
- test_legacy_and_common_not_taken — операции заданы явно; test_panel_registry.py — LEGACY и роли прежние.
- test_support.py:321 — только имя support. В test_pause.py сверки sub_routers нет.

## З. Правки канона
Точный текст — окно КАРТОЧКИ.
- 17-01, 17-07, 17-08 · добавить /revive (panel-1 §8 п.1).
- 17-07 · /life в sleeping: при block_lives или 0 жизней +N — отказ «используй revive» (panel-1 §8 п.3; R-2026-11-15 §2 А2).
- debt/02-C3 · «life_delta … scope: always» — §К п.6.

## И. Карточки
| № | Карточка | Файлы | Исполнитель | Чтение |
|---|---|---|---|---|
| 1 | panel-ops-core: Я1–Я4 | panel.py, panel_db.py, panel_handlers.py, texts.py, test_panel.py, test_panel_handlers.py | Агент: точечные правки общего слоя; РЕВЬЮЕР | ≈ 122 КБ |
| 2 | panel-revive-move: операции, Д1 | создать panel_ops.py, test_panel_ops.py; изменить panel_handlers.py (OPERATIONS), app.py, test_panel_handlers.py | Агент: меняет рабочие команды; РЕВЬЮЕР | ≈ 133 КБ |

Я1 — panel.py, panel_db.py, panel_handlers.py, test_panel.py, test_panel_handlers.py; Я2 — panel.py, panel_db.py, test_panel.py; Я3 — panel_handlers.py, test_panel_handlers.py; Я4 — panel_db.py, texts.py, test_panel.py.
- Порядок строгий: 1 → 2. 0025 и ядро на сервере с 29.12, флаг включён: после выката карточки 2 /life и /revive сразу идут через ядро.
- В чтение вошли test_panel.py (26 677 Б), AGENT-BRIEF, DECISIONS; сама карточка — сверху. По необходимости: config.py (13 028 Б), card.py (8 415 Б).
- Старый путь удалить позже, после живой проверки.

## К. Решения ШТАБа [ШТАБ-тех, К-5]
1. Я1–Я4 — да. Я1: ошибка отправки — WARNING без ID. Я4: PANEL_TARGET_NOT_FOUND «Участник не найден.» — заглушка, текст правит Автор.
2. Флаг — Д1: старые роутеры life и revive подключаются при card_enabled и не panel_enabled.
3. Ключ — только operation_key; в idempotency_keys операция на ядре не пишет.
4. watch_kinds. life: ("life_op", "revive_by_author", "restart_paid"). revive: те же и "day_report_submitted", "day_entered" — они меняют позицию (Ф), а она в expected. Цена: отчёт участника между предпросмотром и «Да» даёт «Данные изменились», команду повторить. day_closed не добавлять: позицию не меняет (Ф). Не проверено: паузы и смена фазы (muted, erased).
5. Я5 и риск из §В приняты как есть; долг ведёт ШТАБ (SHTAB-DEBTS-2).
6. debt/02-C3 против Р-20: по К-2 действует DECISIONS (Р-20 ШТАБом не перечитан); правка — §З.
7. Исполнителя, РЕВЬЮЕРА и оценку карточек решает ШТАБ; в §И — предложение окна.

## Л. Чтение
Надо дочитать до карточек:
- docstring projector.py со строки 71: паузы, revive_by_author, restart_paid, фазы (даст ШТАБ).
- Миграции 0005 (4 540 Б), 0007 (7 480 Б), 0025: CHECK, GRANT.
- Тексты правок: 17-01-command-catalog.md (2 955 Б), 17-07-matrix-command-state.md (7 630 Б), 17-08-matrix-command-role.md (4 113 Б), debt/02-C3.

Прочитано:
- Правила и решения: DESIGNER, PACK, CANON-CHECK, STATE, AGENT-BRIEF, DECISIONS, R-2026-12-27, R-2026-11-15, panel-1.
- Код bot/: life*, revive*, panel*, app.py, texts.py.
- tests/: test_life, test_revive, test_panel, test_panel_handlers, test_panel_registry, test_support, test_pause.
- Карточки и канон: panel-core-bot, bot-revive-1, bot-life-1, debt/02-C3.
