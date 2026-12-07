# t5n-1f-a — пункт «Пауза» в «Меню» по GET /pause

## 1. Паспорт
- id: t5n-1f-a · область: Mini App · исполнитель: КОДЕР
- Заголовок PR: feat(miniapp): t5n-1f-a — пункт «Пауза» в «Меню» по GET /pause
- Ветка: miniapp/t5n-1f-a
- Режим: Р0+ (0 кредитов)
- Зависит от: нет (main после #359). t5n-1f-b начинать после мержа этой задачи.

## 2. Цель
Сейчас пункт «Пауза» в «Меню» виден всегда (MenuPage.tsx:2, API не вызывается). Нужно сделать так:
«Меню» один раз читает GET /pause и показывает пункт только при ответе 200 с исходом «активна»
или «показать-и-объяснить». Константа HIDDEN_REFUSALS и функция isPauseHidden живут в новом
components/pauseMenu.ts. Их же возьмёт t5n-1f-b для экрана /paused.

## 3. Решения Автора
- Решение Автора 06.12 по В1: А
- Смысл «А» (research t5n-1f §9): правка только в Mini App (a, b), без API. В ban_mod и в pause_shadow
  поверх открытой паузы участника пункт пока виден. Карточки c нет. [Автор, канон проверен:
  DECISIONS, R-2026-11-26 §1, §3, 10-04 :24, :30, :34, :54, YAML]
- R-2026-11-26 §1 (решил ШТАБ, К-5): «вход — один пункт «Пауза» в «Меню»; в normal — запрос,
  в pause_user — управление и экран /paused».
- Р-1: оплаты в Mini App нет совсем.

## 4. Выдержки архитектуры (КОДЕР канон не читает)
- R-2026-11-26 §1: «Видимость пункта — по матрице 10-04: скрыт в ban_mod, block_lives, freeze_unpaid,
  pause_shadow, erased (V53).»
- 10-04 :54 и YAML (по research t5n-1f §0): normal — active (запрос), pause_user — active (управление),
  прочие пять — hidden.
- 10-04 :30 (Р79′, по research §0): нельзя в принципе — скрыть; временно — показать-и-объяснить;
  в pause_shadow допустимо скрыть.
- 10-04 :34 (V53, по research §0): скрытие — не защита. Отказ даёт сервер: POST /pause/request → 409 PAUSE_REFUSED.
10-04 больше 30 КБ, сам файл не открывался. Выдержки взяты из research t5n-1f §0 и R-2026-11-26 §1.

## Канон и решения
(а) Использует: R-2026-11-26 §1, §3; 10-04 :24, :30, :34, :54, YAML (по research §0).
(б) С DECISIONS.md противоречий нет. Канон расходится с кодом: GET /pause не отдаёт ban_mod и
pause_shadow поверх открытой строки. Это расхождение Автор принял решением В1 = А; поле API в эту пачку не входит.
(в) Правок DOCS нет.
(г) Правок канона нет.

Исходы (решения ШТАБа по research §3, §4 — К-5):
| Ответ GET /pause | Исход | Пункт | К-6 |
|---|---|---|---|
| refusal null | активна, запрос | виден | [канон 10-04 :30, :54] |
| already_open (pause не null) | активна, управление | виден | [канон 10-04 :30, :54] |
| block_lives (pause null) | скрыта | скрыт | [канон 10-04 :54] |
| state (pause null) | скрыта | скрыт | [ШТАБ-тех, 10-04 :30, оговорка pause_shadow] |
| gap_24h, stage_taken, no_budget | показать-и-объяснить | виден | [канон 10-04 :30] |
| not_approved, неизвестный код | показать-и-объяснить, общий текст | виден | [ШТАБ-тех] |
| загрузка; ошибка (сеть, 401, 404, 429, 5xx) | — | скрыт | [ШТАБ-тех, research §4] |
Факт ШТАБа: в GET код not_approved недостижим, потому что _refusal (routers/pause.py:325–355) передаёт
status=pause_rules.STATUS_APPROVED.
Флаги ban_mod, pause_shadow, freeze_unpaid в apps/api/app и apps/bot никто не пишет (факт ШТАБа @4372ea6).

## 5. ЧТО ПРОЧИТАТЬ
- apps/miniapp/src/pages/MenuPage/MenuPage.tsx — 1 008 Б (изменить)
- apps/miniapp/src/components/nav.ts — 874 Б (только читать)
- apps/miniapp/src/components/nav.test.ts — 2 279 Б (изменить)
Чтение КОДЕРА ≈ 4,1 КБ + эта карточка.
Не открывать: apps/miniapp/src/api/client.ts (31 584 Б, больше 30 КБ) — всё нужное из него есть в §7.
App.tsx не открывать и не менять: его исходник читают TabBar.test.ts и OnboardingFlow.test.ts.

## 6. Файлы
- Создать: apps/miniapp/src/components/pauseMenu.ts; apps/miniapp/src/components/pauseMenu.test.ts
- Изменить: apps/miniapp/src/pages/MenuPage/MenuPage.tsx; apps/miniapp/src/components/nav.test.ts
- Не трогать: nav.ts (в MENU_ITEMS остаются 5 пунктов), App.tsx, routes.tsx, client.ts, pausedScreen.ts, PausedPage.tsx.

## 7. Контракт
GET /miniapp/v1/pause вызывается через getPause из client.ts. Сигнатура (client.ts:779):
    export const getPause = (signal?: AbortSignal) =>
Ответ — тип PauseStatus (экспортирован из client.ts). Поля, как в pausedScreen.test.ts:
budget_days_left, budget_days_total, cycle_ends_at, pause (PauseOut | null), can_request,
refusal (string | null), start_date. Ошибка приходит как reject (ApiError или TypeError сети);
различать ошибки здесь не нужно.

pauseMenu.ts — без React, без часов и таймеров, импорт только типа:
    import type { PauseStatus } from '../api/client.ts';
    export const PAUSE_MENU_ITEM_ID = 'pause';
    export const HIDDEN_REFUSALS = ['block_lives', 'state'] as const;
    export function isPauseHidden(s: Pick<PauseStatus, 'pause' | 'refusal'>): boolean
isPauseHidden возвращает true тогда и только тогда, когда s.pause === null и s.refusal входит в HIDDEN_REFUSALS.
В шапке файла: ссылки на t5n-1f-a, R-2026-11-26 §1 и строка «скрытие — не защита, отказ на сервере (V53)».

MenuPage.tsx:
- У MenuView появляется необязательный проп. Сигнатура такая, чтобы вызов без пропсов работал:
    export function MenuView({ showPause = false }: { showPause?: boolean } = {})
  Пункт с id PAUSE_MENU_ITEM_ID рисуется только при showPause. Остальные 4 пункта рисуются всегда, порядок — как в MENU_ITEMS.
- В MenuPage: useState(false) для showPause и один useEffect с пустым списком зависимостей:
  создать AbortController → getPause(ac.signal) → при успехе и !ac.signal.aborted вызвать setShowPause(!isPauseHidden(s));
  в catch при !ac.signal.aborted вызвать setShowPause(false); в cleanup вызвать ac.abort().
- Без автоповтора, без setTimeout и setInterval, без POST.
- Шапку файла (строки 2–3) переписать: «Пауза» показывается по GET /pause (t5n-1f-a), один запрос при монтировании,
  пока идёт загрузка и при ошибке пункт скрыт.
- Примечание: в dev-режиме React StrictMode эффект может сработать дважды. В сборке запрос один.

## 8. БД
Нет.

## Задетые тесты
- nav.test.ts, describe «исходники: нет данных участника». Тест «HomePage.tsx и MenuPage.tsx не содержат
  api/client» заменить двумя:
    it('HomePage.tsx не содержит api/client', () => {
      expect(source('../pages/HomePage/HomePage.tsx')).not.toContain('api/client');
    });
    it('MenuPage.tsx: только GET /pause (getPause), без POST', () => {
      const text = source('../pages/MenuPage/MenuPage.tsx');
      expect(text).toContain('getPause');
      expect(text).not.toContain('postPause');
    });
- Прочие тесты nav.test.ts не трогать (MENU_ITEMS — 5 пунктов, пути в routes.tsx и App.tsx, HomeView).
- pausedScreen.test.ts в этой задаче не задет. Основание — grep ШТАБа @4372ea6: совпадения
  pausedView|refusalText|REFUSAL_TEXTS|MenuView|MENU_ITEMS среди тестов есть только в nav.test.ts и pausedScreen.test.ts.

## 9. Тесты
pauseMenu.test.ts: vitest, environment node, без DOM. Файл .ts, поэтому без JSX: createElement и
renderToStaticMarkup. MenuView обернуть в MemoryRouter из react-router-dom, потому что Link требует роутер.
1. HIDDEN_REFUSALS равен ['block_lives', 'state'].
2. isPauseHidden при pause null: для block_lives и state — true.
3. isPauseHidden — false для refusal null, gap_24h, stage_taken, no_budget, not_approved, 'something_new',
   а также для already_open с pause в статусе active.
4. pause не null и refusal 'state' → false (скрываем только когда нет открытой строки).
5. MenuView без пропсов и с showPause false: в разметке нет «Пауза», есть «Моя карточка», «Карта изменений»,
   «Мои согласия», «Помощь».
6. MenuView с showPause true: «Пауза» есть, ссылок 5, порядок как в MENU_ITEMS.
7. Исходник MenuPage.tsx: 'getPause(' встречается ровно один раз; есть 'AbortController' и 'isPauseHidden';
   нет 'setInterval', 'setTimeout', 'postPause'.
Цель: bash tools/check.sh miniapp. Только в CI: vite build, docker miniapp.

## 10. Живые проверки (после выката образа miniapp; очередь — SHTAB-DEBTS §1)
1. А2, Mini App → «Меню» → пункт «Пауза» виден (normal: фаза не sleeping, без block_lives; состояние А2 сервер сверяет до проверки).
2. Нажать «Пауза» → экран /paused открывается.
3. block_lives и state — реальные исходы (projector.py:235, :331–340; pause_rules.py), но тестовые аккаунты ради проверки в них не вводим; ban_mod, pause_shadow, freeze_unpaid никто не ставит. Скрытые исходы закрывают тесты §9.
Mini App после пересборки — закрыть и открыть заново (кэш Telegram).

## 11. Запреты
- AGENT-BRIEF §3: не править docs/architecture/**, .github/**, .githooks/**, .env; не пушить в main;
  не добавлять новые зависимости; не встраивать оплату; не логировать initData и ПДн.
- Не менять файлы из §6 «Не трогать». Не добавлять поля API и новые маршруты.
- Не делать автоповтор GET и таймеры. client.ts целиком не открывать.

## 12. Критерии готовности
- bash tools/check.sh miniapp зелёный; изменены и созданы только файлы §6.
- Пока идёт загрузка и при ошибке пункт скрыт; block_lives и state скрывают пункт; прочие коды пункт показывают.
- HIDDEN_REFUSALS объявлена только в pauseMenu.ts.

## 13. Оценка
Часы Автора ≈ 0,5 (пакет КОДЕРА, раскладка, PR). Кредиты: 0 (Р0+).

## 14. РЕВЬЮЕР
Нет: задача не трогает initData, 18+, согласия, rate-limit, роли БД и оплату.
