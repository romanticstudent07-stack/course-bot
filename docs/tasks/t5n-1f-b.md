# t5n-1f-b — экран /paused: скрытый исход и тексты отказов

## 1. Паспорт
- id: t5n-1f-b · область: Mini App · исполнитель: КОДЕР
- Заголовок PR: feat(miniapp): t5n-1f-b — /paused: скрытый исход → /menu, заглушки отказов
- Ветка: miniapp/t5n-1f-b
- Режим: Р0+ (0 кредитов)
- Зависит от: t5n-1f-a — начинать после её мержа (нужен components/pauseMenu.ts).

## 2. Цель
У маршрута /paused нет гарда (routes.tsx:35). При скрытом исходе (pause null, refusal из HIDDEN_REFUSALS)
pausedView должен отдавать kind 'hidden', а PausedPage — уводить на /menu с заменой истории.
Для gap_24h, stage_taken и no_budget нужны тексты-заглушки; not_approved и неизвестный код
получают общий текст (как сейчас).

## 3. Решения Автора
- Решение Автора 06.12 по В1: А
- Смысл «А» (research t5n-1f §9): правка только в Mini App, без API, карточки c нет.
  [Автор, канон проверен: DECISIONS, R-2026-11-26 §1, §3, 10-04 :24, :30, :34, :54, YAML]
- R-2026-11-26 §1 (решил ШТАБ, К-5): «вход — один пункт «Пауза» в «Меню»; в normal — запрос,
  в pause_user — управление и экран /paused».

## 4. Выдержки архитектуры (КОДЕР канон не читает)
- R-2026-11-26 §1: «Видимость пункта — по матрице 10-04: скрыт в ban_mod, block_lives, freeze_unpaid,
  pause_shadow, erased (V53).»
- 10-04 :30 (Р79′, по research t5n-1f §0): нельзя в принципе — скрыть; временно — показать-и-объяснить;
  в pause_shadow допустимо скрыть.
- 10-04 :34 (V53, по research §0): скрытие — не защита. Отказ даёт сервер: POST /pause/request → 409 PAUSE_REFUSED.
10-04 больше 30 КБ, сам файл не открывался. Выдержки взяты из research §0 и R-2026-11-26 §1.

## Канон и решения
(а) Использует: R-2026-11-26 §1; 10-04 :30, :34, :54 (по research §0).
(б) С DECISIONS.md противоречий нет. Расхождение канона с кодом (ban_mod, pause_shadow поверх открытой строки)
Автор принял решением В1 = А.
(в) Правок DOCS нет.
(г) Правок канона нет.
Решения ШТАБа (К-5):
- research §3: refusal state → скрыт [ШТАБ-тех, 10-04 :30]; block_lives → скрыт [канон 10-04 :54];
  gap_24h, stage_taken, no_budget → показать-и-объяснить [канон 10-04 :30]; not_approved и неизвестный код →
  общий текст [ШТАБ-тех]. В GET код not_approved недостижим (факт ШТАБа: routers/pause.py:325–355).
- research §5: /paused при скрытом исходе → Navigate /menu replace; одна константа HIDDEN_REFUSALS
  (block_lives, state) на «Меню» и /paused [ШТАБ-тех].

## 5. ЧТО ПРОЧИТАТЬ
- apps/miniapp/src/components/pausedScreen.ts — 6 452 Б (изменить)
- apps/miniapp/src/components/pausedScreen.test.ts — 11 885 Б (изменить)
- apps/miniapp/src/pages/PausedPage/PausedPage.tsx — 9 476 Б (изменить)
- apps/miniapp/src/components/pauseMenu.ts — ≈ 1 КБ (из t5n-1f-a, только читать)
Чтение КОДЕРА ≈ 28 КБ + эта карточка. client.ts (31 584 Б) не открывать.

## 6. Файлы
- Изменить: apps/miniapp/src/components/pausedScreen.ts; apps/miniapp/src/components/pausedScreen.test.ts;
  apps/miniapp/src/pages/PausedPage/PausedPage.tsx
- Не трогать: pauseMenu.ts, MenuPage.tsx, nav.ts, routes.tsx, App.tsx, client.ts, pause.ts, DayGuard.tsx.

## 7. Контракт
pausedScreen.ts:
- Добавить импорт: import { isPauseHidden } from './pauseMenu.ts'. Список кодов здесь не повторять.
- В PausedKind добавить 'hidden'.
- В pausedView, в ветке p === null, первой проверкой:
    if (isPauseHidden(data)) return { kind: 'hidden', buttons: [], bars: [], eta: null, message: null };
  Проверка closed остаётся выше и по-прежнему важнее.
- В REFUSAL_TEXTS добавить три заглушки интерфейса [ШТАБ-тех]. Это не тексты курса:
    gap_24h: 'Паузу можно взять позже.'
    stage_taken: 'Пауза на этом Этапе уже была.'
    no_budget: 'Дней паузы в цикле не хватает.'
  already_open и REFUSAL_FALLBACK_TEXT оставить как есть. Для not_approved и неизвестного кода
  refusalText отдаёт общий текст (код функции не менять).
- Обновить комментарий к REFUSAL_TEXTS и docstring pausedView: «скрытый исход → hidden (t5n-1f-b)».
PausedPage.tsx:
- Navigate импортировать из react-router-dom (рядом с useNavigate).
- Сразу после строки с model.kind === 'closed' добавить:
    if (model.kind === 'hidden') return <Navigate to="/menu" replace/>;
  Все хуки остаются выше всех return. Новых таймеров нет (setTimeout в файле — по-прежнему 2).
- В шапку добавить строку: «скрытый исход (t5n-1f-b) → Navigate /menu replace; защита — сервер (V53)».

## 8. БД
Нет.

## Задетые тесты
- Существующие тесты pausedScreen.test.ts не меняются. Проверено чтением файла целиком: в тестах встречаются
  только refusal already_open и something_new, обе ветки остаются refused; проверка «setTimeout ровно 2 раза»
  и запрет postPause* в PausedPage.tsx остаются верны.
- В pausedScreen.test.ts добавить только новый describe (§9) и, если нужно, импорт.
- nav.test.ts не задет.

## 9. Тесты
Новый describe в pausedScreen.test.ts «pausedView: скрытый исход и тексты (t5n-1f-b)», на хелперах файла
pauseStatus, pauseOut, snap:
1. pause null, can_request false, refusal block_lives → kind 'hidden', buttons [], bars [], message null; то же для state.
2. refusal 'state' при pause в статусе active → kind 'active' (скрываем только когда нет открытой строки).
3. closed: true вместе с refusal block_lives → kind 'closed'.
4. gap_24h, stage_taken, no_budget → kind 'refused'; message равен REFUSAL_TEXTS[code]; текст задан и отличается от REFUSAL_FALLBACK_TEXT.
5. not_approved → kind 'refused', message REFUSAL_FALLBACK_TEXT.
6. Исходник pausedScreen.ts содержит "from './pauseMenu.ts'" и не содержит "'block_lives'" (константа одна).
7. Исходник PausedPage.tsx содержит 'Navigate to="/menu" replace'.
Цель: bash tools/check.sh miniapp. Только в CI: vite build, docker miniapp.

## 10. Живые проверки (после выката образа miniapp; очередь — SHTAB-DEBTS §1)
1. А2, Mini App → «Меню» → пункт «Пауза» виден (normal: фаза не sleeping, без block_lives; состояние А2 сервер сверяет до проверки).
2. Нажать «Пауза» → экран /paused открывается, на /menu не перебрасывает.
3. block_lives и state — реальные исходы (projector.py:235, :331–340; pause_rules.py), но тестовые аккаунты ради проверки в них не вводим; ban_mod, pause_shadow, freeze_unpaid никто не ставит. Скрытые исходы закрывают тесты §9.
Mini App после пересборки — закрыть и открыть заново (кэш Telegram).

## 11. Запреты
- AGENT-BRIEF §3: не править docs/architecture/**, .github/**, .githooks/**, .env; не пушить в main;
  не добавлять новые зависимости; не встраивать оплату; не логировать initData и ПДн.
- Не менять файлы из §6 «Не трогать». Список кодов скрытия не дублировать.
- Не добавлять гард в routes.tsx и не добавлять таймеры. Существующие тесты не переписывать.

## 12. Критерии готовности
- bash tools/check.sh miniapp зелёный; изменены только файлы §6.
- block_lives и state при pause null уводят с /paused на /menu (replace); прочие отказы показывают текст без кнопки.

## 13. Оценка
Часы Автора ≈ 0,5. Кредиты: 0 (Р0+).

## 14. РЕВЬЮЕР
Нет: задача не трогает initData, 18+, согласия, rate-limit, роли БД и оплату.
