# t5n-1f — видимость «Пауза» в Mini App по 10-04: исследование
Hash 4372ea6 (все пути — @4372ea6). Закрывает Б1 из docs/research/t5n-1.md:70. Канон по К-2: DECISIONS → R-2026-11-26 §1, §3 → 10-04 (только выдержки старта ШТАБа: :24, :28–34, :54, YAML :225–233). Код — «как сейчас». Тексты — заглушки [ШТАБ-тех].

## §0 Канон
- R-2026-11-26 §1 (К-5 ШТАБа): одна точка входа — «Пауза» в «Меню»; видимость по 10-04: скрыт в ban_mod, block_lives, freeze_unpaid, pause_shadow, erased.
- 10-04 :54, YAML: normal — active (запрос), pause_user — active (управление), остальные пять — hidden.
- 10-04 :30 (Р79′): нельзя в принципе — скрыть; нельзя временно — показать-и-объяснить; в pause_shadow можно скрыть и то, что по общему правилу показывается.
- 10-04 :34 (V53): скрытие пункта — не защита. Серверный отказ: routers/pause.py, docstring шаг 5 (:32–33), start_refusal(status="approved") → 409 PAUSE_REFUSED. В этом окне сервер не проверялся (указание ШТАБа 2).
- DECISIONS: Р-1 (в Mini App нет оплаты), Р-2 (доступ по промокоду), Р-20 (из block_lives — рестарт или revive). Отдельного решения про ban_mod и freeze_unpaid нет.

## §1 Код сейчас
| Что | Где | Факт |
|---|---|---|
| Пункт | components/nav.ts:17 | id pause, to /paused |
| «Меню» | pages/MenuPage/MenuPage.tsx:2 | «Пауза» видна всегда; к API не обращается |
| «Меню» в later | components/App.tsx, shell | только help (MENU_ITEMS.filter) |
| Маршрут | navigation/routes.tsx:35 | /paused → PausedPage, без гарда |
| Панель | components/startup.ts:91 | disabledTabsFor — по фазе App, не по 10-04 |
| Экран | components/pausedScreen.ts, pausedView | pause null: can_request → request, иначе refused + refusalText; requested/approved → cancel; active → resume |
| Тексты | pausedScreen.ts:25–29 | REFUSAL_TEXTS — только already_open, остальное → REFUSAL_FALLBACK_TEXT |
| Данные | api/client.ts:747–757 (выдержка) | PauseStatus: budget_*, cycle_ends_at, pause, can_request, refusal, start_date |
| Состояние | client.ts (grep ШТАБа) | lifecycle, block_lives, ban, erased, freeze, shadow, sleeping — нет |
| API | routers/pause.py:148, :348 (факт ШТАБа) | lifecycle_phase читается, но наружу не отдаётся |
| Тест | components/nav.test.ts, «исходники: нет данных участника» | MenuPage.tsx не содержит 'api/client' |

## §2 (а) Какие состояния Mini App различает сейчас
Никакие: «Меню» запросов не шлёт, а пункт виден всегда. Отдельного поля с состоянием 10-04 в API нет. Косвенный источник один — GET /pause (read_status, :407–429: pause, can_request, refusal); сейчас его читают только PausedPage и DayGuard.
| Состояние | Признак в GET /pause | Однозначно |
|---|---|---|
| normal | refusal null, gap_24h, stage_taken, no_budget; already_open при pause.status requested/approved | да, если нет ban_mod/freeze_unpaid (§6) |
| pause_user | already_open, pause.status active | нет: так же выглядят pause_shadow или ban_mod поверх открытой строки; связь с флагом — у проектора, не проверено |
| block_lives | refusal block_lives | да, но только без открытой строки (already_open проверяется раньше) |
| pause_shadow | refusal state, если открытой строки user нет | нет: state общий для нескольких случаев (§3) |
| erased | 404 PARTICIPANT_NOT_FOUND (find_active_participant) | по tombstone да; фаза erased без tombstone → state, не проверено |
| ban_mod, freeze_unpaid | признака нет | нет |

## §3 (б) refusal → состояние → исход
read_status: если строка открыта → already_open; иначе start_refusal(status="approved", days=1, start_at — завтра 00:00). Порядок start_refusal: not_approved → block_lives → state → gap_24h → stage_taken → no_budget.
state (pause_rules.py, start_refusal и docstring, уточнение ШТАБа 18.11) — любое из трёх: фаза не входит в START_PHASES (onboarding, active); day_no NULL; в status_flags есть флаг из PAUSE_FLAGS (pause_user, author_pause, pause_shadow).
not_approved в ответе GET появиться не может: status — константа "approved" (docstring pause.py:18–19); в start_refusal not_approved — только при status != "approved". Подтверждено по docstring, тело _refusal не прочитано (§8 п.4).
| refusal | Состояние 10-04 | Исход Р79′ | Что видит участник (предложение) |
|---|---|---|---|
| null | normal | активна (запрос) | пункт; /paused — срок и «Взять паузу» |
| already_open | pause_user или normal с заявкой | активна (управление) | пункт; /paused — «Отменить» или «Выйти досрочно», полосы, ETA |
| not_approved | в GET недостижим | как неизвестный код | общий текст (как сейчас) |
| block_lives | block_lives | скрыта | пункта нет; /paused → /menu (§5) |
| state | pause_shadow, author_pause, фаза вне START_PHASES, day_no NULL | скрыта | пункта нет; /paused → /menu |
| gap_24h | normal | показать-и-объяснить | пункт; /paused — заглушка причины, без кнопки |
| stage_taken | normal | показать-и-объяснить | то же |
| no_budget | normal | показать-и-объяснить | то же и полоса бюджета |
| неизвестный | нет | показать-и-объяснить | общий текст (pausedScreen.ts:25–29) |
К-6: строки null, already_open, block_lives, gap_24h, stage_taken, no_budget — [канон 10-04 :30, :54]. state → скрыта — [ШТАБ-тех, основание 10-04 :30, оговорка про pause_shadow]: если показать причину, она выдаст тайный режим. Цена: участник в normal с day_no NULL (до первого дня) пункт тоже не видит, хотя по общему правилу ему положено «показать-и-объяснить» (В1, вариант Б). not_approved и неизвестный код — [ШТАБ-тех].

## §4 (в) Нет ответа или ошибка
Предложение [ШТАБ-тех, решает ШТАБ]: пункт виден только при ответе 200 и исходе «активна» или «показать-и-объяснить». Пока идёт загрузка, а также при ошибке сети, 401, 404, 429 или 5xx пункт скрыт. «Меню» делает один GET при каждом монтировании, без таймеров и автоповтора.
Почему так. 10-04 :30: в pause_shadow важнее спокойствие, пункт не должен мигать «есть → нет». V53: при ошибке скрытие ничего не открывает, защита на сервере. При активной паузе DayGuard и так переводит /day → /paused (t5n-1.md §1), управление не теряется. При ошибке сети или 5xx не пройдёт и POST. 401 — initData истекла, не работает весь Mini App. 404 — участника нет (erased).
Минус: при сбое участник в normal не видит пункт, пока снова не войдёт в «Меню». Другой вариант — показывать пункт при ошибке: /paused сам выводит ошибку и «Повторить» (DayGuardErrorView). Но тогда в pause_shadow пункт мигает.

## §5 (г) Прямой вход на /paused при скрытом пункте
Гарда у /paused нет (routes.tsx:35), путь открывается из истории HashRouter. Сейчас при block_lives или state экран — refused с общим текстом, без кнопки.
Предложение [ШТАБ-тех]: в pausedView добавить kind hidden (pause null, refusal из HIDDEN_REFUSALS); PausedPage при hidden → Navigate /menu replace (так же, как прямой вход в /help ведёт на /menu). Список скрытых кодов — одна константа и для «Меню», и для /paused. Защита — на сервере: POST /pause/request → 409 PAUSE_REFUSED (V53, docstring pause.py, шаг 5).

## §6 (д) Чего по GET /pause не различить
| Состояние | Сейчас | Решение | К-6 |
|---|---|---|---|
| ban_mod | признака нет; в start_refusal ветки нет → при одном ban_mod can_request true, пункт активен | где живёт ban_mod, не проверено (§8 п.1). Если это флаг — нужно поле API. Если фаза вне START_PHASES — уже state, пункт скрыт | [канон 10-04 :54]; способ — В1 |
| freeze_unpaid | признака нет; ветки в start_refusal нет | DECISIONS состояние явно не отменяет, но Р-1, Р-2, Р-20 убрали оплату из продукта. В коде нет (§8 п.1) → вопрос закрыт без API | [канон 10-04 :54], [Р-1, Р-20] — после grep |
| pause_shadow | без открытой строки → state → скрыт; с открытой строкой → already_open → активен (пара легальна, 10-04 :54) | различить нельзя, нужно поле API | [канон 10-04 :54] |
| erased | tombstone → 404 → скрыт; фаза erased → state → скрыт | закрыто без API | [канон 10-04 :54], [ШТАБ-тех] |
Наблюдение для ШТАБа (сервер не проверял, факт из pause_rules.py): по 10-04 :34 за каждой скрытой клеткой должен стоять серверный отказ, а в start_refusal веток ban_mod и freeze_unpaid нет. Если эти флаги есть в коде — это кандидат в docs/DEFECTS-FOUND.md.
Поле API при В1 = Б [ШТАБ-тех, предложение]: GET /pause отдаёт pause_entry со значением hidden, request или manage; сервер считает его по приоритету 10-04 :24. Причину не отдавать: ответ сети тоже не должен выдавать pause_shadow.

## §7 (е) Карточки
Порядок: a → b; c — только при В1 = Б и после §8 п.1.
| id | Область | Файлы | Задетые тесты | Кто | Чтение КОДЕРА |
|---|---|---|---|---|---|
| t5n-1f-a | Mini App | создать components/pauseMenu.ts (pauseMenuOutcome → hidden, explain, active; HIDDEN_REFUSALS: block_lives, state), components/pauseMenu.test.ts; изменить pages/MenuPage/MenuPage.tsx (один getPause, пункт pause по исходу, комментарий :2), components/nav.test.ts | nav.test.ts «исходники: нет данных участника» — проверку 'api/client' оставить только для HomePage.tsx; остальное — после §8 п.3 | КОДЕР | MenuPage 1, nav.ts 0,9, nav.test 2,3, выдержка client.ts в карточке; ≈ 5 КБ |
| t5n-1f-b | Mini App | изменить components/pausedScreen.ts (kind hidden; заглушки gap_24h, stage_taken, no_budget в REFUSAL_TEXTS), pages/PausedPage/PausedPage.tsx (hidden → /menu) | тест pausedScreen — имя файла и кейсы refused после §8 п.3 | КОДЕР | pausedScreen 6,5, PausedPage 9,5, тест не измерен; ≈ 16 КБ + тест |
| t5n-1f-c | API | routers/pause.py, схема ответа, tests/test_pause_api_db.py | после поиска | Агент (pause.py 32 КБ > 30) | нет |
Задачи a и b — без БД и без миграций; c — оценка после §8 п.1.

## §8 Надо дочитать (решает ШТАБ)
1. grep -rn "ban_mod\|freeze_unpaid\|pause_shadow\|erased" apps/api/app apps/bot — где эти состояния живут в коде (§6, В1); projector.py — 75 КБ.
2. grep -n "getPause" apps/miniapp/src/api/client.ts — сигнатура для карточки a (client.ts > 30 КБ).
3. grep -rln "pausedView\|refusalText\|REFUSAL_TEXTS\|MenuView\|MenuPage\|MENU_ITEMS" apps/miniapp/src — задетые тесты (правило «Т») и размер теста для b.
4. pause.py, функция _refusal (рядом с :348) — подтвердить status="approved" кодом (§3).

## §9 Вопросы Автору
В1. Как скрывать «Паузу» в состояниях, которых Mini App не видит: модерационный бан и тайная пауза поверх уже открытой паузы участника?
Канон: проверено DECISIONS (Р-1, Р-6а, Р-20), R-2026-11-26 §1, §3, 10-04 :24, :30, :34, :54, YAML :225–233 — противоречит коду: канон велит скрыть пункт в ban_mod и pause_shadow, а GET /pause этих состояний не отдаёт (в client.ts нет поля состояния, lifecycle_phase наружу не отдаётся).
А — только Mini App, по refusal (карточки a, b). Плюс: без API, делает КОДЕР. Минус: в двух клетках 10-04 пункт виден, пока не сделана отдельная задача.
Б — А плюс задача API c (pause_entry). Плюс: матрица исполняется целиком, а для day_no NULL можно «показать-и-объяснить». Минус: Агент, кредиты; оценка — после §8 п.1.
Мнение: сейчас А; Б — если grep покажет, что ban_mod в коде уже есть флагом. Если в коде нет ни ban_mod, ни freeze_unpaid, вопрос сужается до тайной паузы.

## Прочитано
- база: DESIGNER 21 971 (правила исследования), PACK 12 747 (метка есть), STATE 19 793 (T5-N, открытых решений по теме нет), AGENT-BRIEF 17 110 (запреты).
- DECISIONS 8 091 (Р-1, Р-20; про ban_mod и freeze_unpaid решений нет), CANON-CHECK 4 856 (К-4, К-6), R-2026-11-26 10 317 (§1 видимость по 10-04), R-2026-11-21 7 034 (start_date).
- research: t5n-1 15 294 (Б1, DayGuard → /paused), pause-contract 15 339 (refusal enum, 404 PARTICIPANT_NOT_FOUND).
- pause_rules.py 7 191 — state из трёх условий, веток ban_mod и freeze_unpaid нет.
- miniapp: nav.ts 874, nav.test.ts 2 279, MenuPage 1 008, routes 1 616, TabBar 3 937, pausedScreen 6 452, PausedPage 9 476, startup 5 908, App 16 367 — «Пауза» видна всегда; refused — общий текст.
- Сверх списка — ничего. Итого 187 660 Б.
КОНЕЦ ФАЙЛА t5n-1f.md
