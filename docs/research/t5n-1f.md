# t5n-1f — видимость «Пауза» в Mini App по 10-04: исследование
Hash 4372ea6 (пути @4372ea6). Закрывает Б1 из docs/research/t5n-1.md:70. Канон (К-2): DECISIONS → R-2026-11-26 §1, §3 → 10-04 по выдержкам ШТАБа (:24, :28–34, :54, YAML :225–233). Код — «как сейчас». Тексты — заглушки [ШТАБ-тех].

## §0 Канон
- R-2026-11-26 §1: одна точка входа — «Пауза» в «Меню»; скрыт в ban_mod, block_lives, freeze_unpaid, pause_shadow, erased.
- 10-04 :54, YAML: normal — active (запрос), pause_user — active (управление), прочие пять — hidden.
- 10-04 :30 (Р79′): нельзя в принципе — скрыть; временно — показать-и-объяснить; в pause_shadow допустимо скрыть.
- 10-04 :34 (V53): скрытие — не защита; отказ на сервере — routers/pause.py, docstring шаг 5 (:32–33) → 409 PAUSE_REFUSED. Сервер здесь не проверялся.
- DECISIONS: Р-1 (оплаты в Mini App нет), Р-20; решений про ban_mod и freeze_unpaid нет.

## §1 Код сейчас
- nav.ts:17 — пункт pause → /paused; MenuPage.tsx:2 — пункт виден всегда, API не вызывается; nav.test.ts — MenuPage не содержит 'api/client'.
- routes.tsx:35 — /paused без гарда; startup.ts:91 disabledTabsFor — по фазе App, не по 10-04.
- pausedScreen.ts: pause null → can_request ? request : refused + refusalText; REFUSAL_TEXTS — только already_open (:25–29).
- client.ts:747–757: в PauseStatus нет поля состояния (grep ШТАБа); lifecycle_phase наружу не отдаётся (pause.py:148, :348).

## §2 (а) Что Mini App различает сейчас
Ничего: «Меню» API не вызывает. Косвенный источник один — GET /pause (read_status :407–429: pause, can_request, refusal).
| Состояние | Признак в GET /pause | Однозначно |
|---|---|---|
| normal | refusal null, gap_24h, stage_taken, no_budget; already_open при pause.status requested/approved | да, если нет ban_mod/freeze_unpaid |
| pause_user | already_open, pause.status active | нет: так же выглядят pause_shadow или ban_mod поверх строки |
| block_lives | block_lives | да, без открытой строки |
| pause_shadow | state без открытой строки | нет: state общий (§3) |
| erased | 404 PARTICIPANT_NOT_FOUND | да при tombstone; иначе state — не проверено |
| ban_mod, freeze_unpaid | нет | нет |

## §3 (б) refusal → состояние → исход
Открытая строка → already_open; иначе start_refusal(status="approved", days=1, завтра 00:00). Порядок: not_approved → block_lives → state → gap_24h → stage_taken → no_budget.
state (pause_rules.py, уточнение ШТАБа 18.11): фаза вне START_PHASES (onboarding, active), или day_no NULL, или в status_flags есть флаг из PAUSE_FLAGS (pause_user, author_pause, pause_shadow).
not_approved в GET недостижим: status — константа "approved" (docstring pause.py:18–19). Код _refusal не прочитан (§8 п.4).
| refusal | Состояние 10-04 | Исход Р79′ | Участник видит |
|---|---|---|---|
| null | normal | активна, запрос | пункт; «Взять паузу» |
| already_open | pause_user / normal с заявкой | активна, управление | пункт; «Отменить» / «Выйти досрочно», полосы |
| not_approved | недостижим | как неизвестный | общий текст |
| block_lives | block_lives | скрыта | пункта нет; /paused → /menu |
| state | pause_shadow и др. | скрыта | пункта нет; /paused → /menu |
| gap_24h, stage_taken | normal | показать-и-объяснить | пункт; заглушка причины, кнопки нет |
| no_budget | normal | показать-и-объяснить | то же + полоса бюджета |
| неизвестный | — | показать-и-объяснить | общий текст |
К-6: null, already_open, block_lives, gap_24h, stage_taken, no_budget — [канон 10-04 :30, :54]. state → скрыта — [ШТАБ-тех, 10-04 :30, оговорка pause_shadow]: если объяснить причину, тайный режим раскроется. Цена: при day_no NULL пункт тоже скрыт (В1, вариант Б). not_approved, неизвестный — [ШТАБ-тех].

## §4 (в) Пока ответа нет или ошибка
[ШТАБ-тех, решает ШТАБ]: пункт показывается только при 200 и исходе «активна» или «показать-и-объяснить». Пока идёт загрузка и при сети, 401, 404, 429, 5xx — пункт скрыт. Один GET при монтировании «Меню», без автоповтора.
Основание: 10-04 :30 (в pause_shadow не мигать «есть → нет»); V53 — защита на сервере. Активную паузу DayGuard всё равно показывает через /day → /paused (t5n-1.md §1). Минус: при сбое участник в normal не видит пункт до нового входа в «Меню».

## §5 (г) Прямой вход на /paused
Гарда нет (routes.tsx:35). [ШТАБ-тех]: в pausedView — kind hidden (pause null, refusal из HIDDEN_REFUSALS); PausedPage → Navigate /menu replace. Одна константа на «Меню» и /paused. Защита — POST /pause/request → 409 PAUSE_REFUSED (V53, pause.py шаг 5).

## §6 (д) Чего по GET /pause не различить
| Состояние | Сейчас | Решение | К-6 |
|---|---|---|---|
| ban_mod | ветки в start_refusal нет → can_request true | где живёт — не проверено (§8 п.1); флаг → поле API; фаза вне START_PHASES → уже state | [канон 10-04 :54]; В1 |
| freeze_unpaid | ветки нет | по Р-1/Р-20 оплаты в продукте нет; нет в коде (§8 п.1) → закрыто без API | [канон 10-04 :54], [Р-1, Р-20] после grep |
| pause_shadow | без строки → state → скрыт; со строкой → already_open → виден | нужно поле API | [канон 10-04 :54] |
| erased | 404 или state → скрыт | закрыто без API | [канон 10-04 :54], [ШТАБ-тех] |
Наблюдение (сервер не проверял): по 10-04 :34 за каждой скрытой клеткой должен стоять отказ на сервере, а веток ban_mod и freeze_unpaid в start_refusal нет. Если флаги есть в коде — кандидат в DEFECTS-FOUND.
Поле при В1 = Б [ШТАБ-тех]: pause_entry = hidden / request / manage, по приоритету 10-04 :24. Причину не отдавать.

## §7 (е) Карточки
Порядок a → b; c — только при В1 = Б и после §8 п.1.
| id | Область | Файлы | Задетые тесты | Кто | Чтение |
|---|---|---|---|---|---|
| t5n-1f-a | Mini App | новые components/pauseMenu.ts (исход, HIDDEN_REFUSALS: block_lives, state) и pauseMenu.test.ts; MenuPage.tsx (getPause, комментарий :2); nav.test.ts | nav.test.ts «нет данных участника» — 'api/client' только для HomePage; прочие — §8 п.3 | КОДЕР | ≈ 5 КБ |
| t5n-1f-b | Mini App | pausedScreen.ts (kind hidden, заглушки gap_24h, stage_taken, no_budget), PausedPage.tsx (hidden → /menu) | тест pausedScreen — §8 п.3 | КОДЕР | ≈ 16 КБ + тест |
| t5n-1f-c | API | routers/pause.py, схема, test_pause_api_db.py | после grep | Агент (pause.py > 30 КБ) | — |

## §8 Надо дочитать (решает ШТАБ)
1. grep -rn "ban_mod\|freeze_unpaid\|pause_shadow\|erased" apps/api/app apps/bot — §6, В1.
2. grep -n "getPause" apps/miniapp/src/api/client.ts — сигнатура для a.
3. grep -rln "pausedView\|refusalText\|REFUSAL_TEXTS\|MenuView\|MENU_ITEMS" apps/miniapp/src — правило «Т».
4. pause.py, _refusal (около :348) — status="approved" кодом.

## §9 Вопросы Автору
В1. Как скрывать «Паузу» при бане модератора и при тайной паузе поверх открытой паузы участника?
Канон: проверено DECISIONS (Р-1, Р-6а, Р-20), R-2026-11-26 §1, §3, 10-04 :24, :30, :34, :54, YAML — противоречит коду: канон скрывает пункт в ban_mod и pause_shadow, а GET /pause этих состояний не отдаёт.
А — только Mini App (a, b): без API, КОДЕР; в двух клетках пункт пока виден. Б — А + API c: матрица целиком, Агент. Мнение: А; Б — если grep покажет флаг ban_mod.

## Прочитано
База (DESIGNER, PACK, STATE, AGENT-BRIEF); DECISIONS, CANON-CHECK, R-2026-11-26, R-2026-11-21; research t5n-1, pause-contract; pause_rules.py; miniapp: nav, nav.test, MenuPage, routes, TabBar, pausedScreen, PausedPage, startup, App. Итого 187 660 Б, сверх списка 0.
КОНЕЦ ФАЙЛА t5n-1f.md
