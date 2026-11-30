# jwt-2d — Mini App для session_jwt (исследование, окно 4 из 4)
Hash 182f152. PLAN §5 п.24; после jwt-2a #322, jwt-2b #324, jwt-2c #327. Источники: DECISIONS.md → R-2026-11-29 (R-29) → Ш-1…Ш-26. docs/architecture в окне не читался (запрет старта).
Пути — apps/miniapp/src/…@182f152. Номера строк — подсчёт по тексту jsdelivr; где номера нет — имя функции (сверка grep -n — «Надо дочитать»).

## 1. Отправка запросов
Факт: api/client.ts:9 import retrieveRawInitData (@telegram-apps/sdk-react); :11 INIT_DATA_HEADER = 'X-Telegram-Init-Data'; :49–55 readInitData() → retrieveRawInitData(), ошибка → undefined; :105–133 apiRequest — единственный fetch; :107–108 «const initData = readInitData(); if (initData) headers[INIT_DATA_HEADER] = initData;». Все вызовы (onboarding, texts, day, form, checkup, me, support, pause) — через apiRequest. init.ts: initData.restore() «только для ОТРИСОВКИ», заголовков нет. startup.ts — запросов нет. pauseSend.ts sendPauseOp → postPause* → apiRequest.
Вывод: замена в одном месте — client.ts.
Черновик: в client.ts переменные модуля (только память): token, срок, inflight. ensureSession(): токена нет → POST /auth с X-Telegram-Init-Data = readInitData(), без X-Client-Op-Id (Ш-5). apiRequest: await ensureSession() → Authorization: Bearer; X-Telegram-Init-Data в прочих запросах не ставить (Ш-20). readTgUserId (:76–78) оставить: локальная привязка черновиков и очереди, на сервер не уходит. Токен не в лог (R-29 §3 п.6).

## 2. Хранение
Факт: IndexedDB открывается через переменную factory, поэтому grep «indexedDB.open» пуст: pauseQueueStore.ts openDb → factory.open(PAUSE_DB_NAME, PAUSE_DB_VERSION), factory = globalThis.indexedDB (createPauseQueueStore); drafts.ts openDb → factory.open('course-bot', 1), factory = indexedDB (createDraftStore, createSupportDraftStore). Две БД: course-bot (ключи onboarding, support) и course-bot-pause-queue (pauseQueueStore.ts:42).
pauseQueueStore.ts:8 «без токенов, данных запуска Telegram»; parsePauseSlot пропускает только ownerId, kind, args, opId, phase, attempt, notBefore, savedAt. drafts.ts parseStoredDraft — v, tgUserId, savedAt, step; parseStoredSupportDraft — topic, text. Лишние поля отбрасываются.
Вывод: R-29 §3 п.7 выполняется, если токен — только переменная модуля client.ts; в карточке — запрет передавать токен в store и в лог.

## 3. Продление
Факт: таймеров сессии и обработчиков возврата в коде нет (grep Автора: только mockEnv.ts:29). Событие возврата — в коде нет; варианты: document visibilitychange или событие Telegram activated (Bot API 8.0) — для версии SDK не проверено.
Черновик:
- Срок — по expires_in из ответа (имя поля — сверить со схемой SessionToken, jwt-2b) + performance.now() при получении; часы телефона не используются (R-29 §3 п.2).
- Таймер на (expires_in − 300) с → refresh. В фоне таймеры могут стоять → на visibilitychange (visible): остаток < 300 с → refresh; истёк → п.4.
- Одно продление: inflight-промис; все apiRequest ждут его (R-29 §3 п.1).
- В apiRequest перед любым запросом: остаток < 60 с → сначала refresh. Это покрывает отчёт (рефлексия — поле reflection в теле postDayReport) и паузы.
- Потолок 24 ч (Ш-16): refresh после потолка → ошибка → п.4. Код этой ошибки — не проверено.

## 4. Ошибки
Факт: client.ts:121–131 — любой !ok → ApiError(status, code, message, retryAfter, details); повтора и разбора 401/403/404 нет. Экраны: OnboardingFlow.tsx errorMessage, 401 → «Не удалось подтвердить вход через Telegram. Нажмите «Повторить» или откройте приложение заново.»; dayScreen.ts dayErrorMessage, 404 PARTICIPANT_NOT_FOUND → «Участник не найден. Закройте и откройте приложение заново.». pauseQueue.ts handleError: «if (status === 401 || status === 403) { authOwner = slot.ownerId; return; }» — слот остаётся (uncertain записан до send), ждёт resumeAuth(); 404 → stopped.
Черновик (в apiRequest, флаг retried — один раз на запрос):
- 401 не от /auth и /auth/refresh → сброс токена → POST /auth → один повтор с тем же X-Client-Op-Id. /auth ответил 401 (initData старше 60 мин) → ApiError наверх → экраны уже пишут «откройте приложение заново». Возраст initData клиент не считает.
- 403 AUTH_PARTICIPANT_REQUIRED → один refresh → один повтор (Ш-2). ACCESS_NOT_GRANTED, AGE_GATE_UNDERAGE — как сейчас.
- 404 PARTICIPANT_NOT_FOUND — как сейчас (Ш-4).
- Очередь пауз: после успешного /auth или refresh — runtime.queue().resumeAuth(). Кто вызывает resumeAuth сейчас — не проверено.
- Цикла нет: не больше одного /auth на исходный запрос; лимит /auth 10/мин (Ш-9).

## 5. First-launch
Факт: OnboardingFlow.tsx submit: postFirstLaunch(buildFirstLaunchBody(state), clientOpIdRef.current).then(created → setShortNo, setStep('done')); clientOpIdRef один на онбординг. client.ts:158–159 postFirstLaunch. App.tsx first-launch не вызывает; первый запрос — getOnboardingStatus (:159–161).
Черновик: в .then после 201 — await refreshSession() (Ш-1), ошибку глотать: маршрут участника даст 403 AUTH_PARTICIPANT_REQUIRED → refresh (п.4). Ответ потерян → «Повторить» с тем же X-Client-Op-Id → 201 тот же pid (AGENT-BRIEF §7) → refresh. Reconsent — refresh безвреден. Старт: POST /auth до GET status — внутри apiRequest; ошибка → start-error (App.tsx).

## 6. Отчёт: 409 IDEMPOTENCY_CONFLICT позже 1 ч (Ш-23)
Факт: в dayScreen.ts обработки отчёта нет; в drafts.ts отчёта нет; client.ts postDayReport — «повтор после ошибки — с ним же». Где хранится opId и разбирается ошибка — DayPage.tsx, не читался. Отчёт на устройство не пишется → повтор позже 1 ч только при экране, открытом больше 1 ч.
Черновик [ШТАБ-тех]: 409 IDEMPOTENCY_CONFLICT от report/submit → GET /day/current; submitted или queued → как успех, без нового текста; иначе — текущая ошибка. Новый текст «уже принято» — только по К-4.

## 7. Закрытие и смена пользователя
Факт: обработчиков закрытия нет. Ответы сервера — только state React (App.tsx шапка: «только в памяти до закрытия»). На устройстве: шаг онбординга, черновик поддержки (24 ч, Р-19), слот пауз. У очереди ключ tg_user_id уже есть: ownerId = String(readTgUserId()) (pauseSend.ts pauseOwnerId); claimOwner 'changed' → wipeAll обеих БД (pauseStartupGate, при монтировании App). Черновики: чужой tgUserId → очистка (openDraft).
Вывод: R-29 §2 выполняется без правок: кэш данных на устройство не пишется, токен в памяти умирает при закрытии. Черновики — не кэш (Р-19 «черновик хранится»).

## 8. Две вкладки
Факт: pauseQueue.ts шапка — navigator.locks 'course-bot-pause-queue' ifAvailable; без него «повтор безопасен: тот же opId». Утверждение SHTAB-DEBTS §9 — не проверено.
Вывод: продление своё в каждой вкладке (токен в памяти вкладки; старый JWT действует до exp, R-29 §3 п.1); общий lock не нужен. Риск: две вкладки → два POST /auth; лимита 10/мин хватает.

## 9. Задетые тесты (правило «Т»)
Тесты не читались (запрет старта). Ожидание:
| файл | что сломается |
|---|---|
| client.test.ts | проверка X-Telegram-Init-Data или мок retrieveRawInitData; моки fetch получат первым POST /auth |
| OnboardingFlow.test.ts | упоминает initData (grep Автора); лишние /auth и /auth/refresh после 201 |
| pause*.test.ts | логика очереди не меняется — правок не ожидается; новый тест на resumeAuth |
| dayMarks, checkup, onbForm .test.ts | только если мокают fetch целиком — не проверено |
mockEnv.ts — правка не нужна: dev-мок, hash фиктивный, /auth отклонит его, как и сейчас любой запрос.
Черновик: экспорт сброса сессии для тестов; в моках fetch первым — ответ /auth.

## Вопросы Автору
Нет. Канон: проверено DECISIONS.md, R-2026-11-29 §1–§3 — поведение клиента в них решено; docs/architecture в окне не читался.

## Для ШТАБА
- Ш-27. Сессия — в client.ts, ensureSession внутри apiRequest; экраны не меняются, кроме п.5 и вызова resumeAuth.
- Ш-28. Возраст initData клиент не считает: 401 на /auth → текст 401 из errorMessage.
- Ш-29. Порог «< 60 с» — для всех запросов в apiRequest.
- Ш-30. Возврат в приложение — document visibilitychange; Telegram activated — после сверки SDK.
- Ш-31. Откат api при закэшированном новом Mini App: /auth 404 → вход ломается. Вариант: 404 от /auth → старый заголовок initData. Решает ШТАБ.
- Ш-32. Ш-23 — refetch /day/current вместо нового текста.
- Ш-33. Одна карточка Mini App: client.ts, OnboardingFlow.tsx, App.tsx (resumeAuth), тесты п.9.

## Надо дочитать
- jwt-2b.md: схема SessionToken (поля), коды 401 «истёк»/«невалиден», ответ refresh после 24 ч.
- DayPage.tsx: grep -n "postDayReport\|IDEMPOTENCY_CONFLICT".
- grep -rn "resumeAuth" apps/miniapp/src.
- apps/miniapp/package.json: версия @telegram-apps/sdk-react.
- Тесты п.9: grep -n "Init-Data\|INIT_DATA_HEADER\|retrieveRawInitData\|fetch".
- LaterSteps.tsx: где initData (grep Автора).
- grep -n по функциям без номера строки.

## Прочитано
| путь | КБ | главный факт |
|---|---|---|
| docs/process/DESIGNER.md | 21,5 | файл исследования ≤ 15 КБ |
| docs/process/PACK.md | 12,4 | метка конца есть |
| docs/STATE.md | 18,5 | session_jwt — Р-12, PLAN §5 п.24 |
| AGENT-BRIEF.md | 16,7 | §7 first-launch повтор → тот же pid |
| docs/process/CANON-CHECK.md | ≈2 | К-4, К-6; сверх списка (Правило К в старте) |
| docs/decisions/DECISIONS.md | 7,9 | JWT 29.11 → R-29 |
| docs/decisions/R-2026-11-29.md | 9,8 | §1 продление за 5 мин, потолок 24 ч |
| api/client.ts | 22,1 | один fetch, :107–108 заголовок initData |
| components/App.tsx | 13,9 | первый запрос — GET status |
| components/startup.ts | 4,4 | запросов нет |
| init.ts | 1,1 | initData.restore для отрисовки |
| components/pauseQueue.ts | 11,1 | 401/403 → ждать resumeAuth |
| components/pauseQueueStore.ts | 9,9 | слот без токенов, :45 TTL 24 ч |
| components/pauseSend.ts | 2,3 | владелец = tg_user_id из initData |
| components/pauseRuntime.ts | 4,3 | фасад resumeAuth |
| components/drafts.ts | 21,5 | БД course-bot, привязка к tgUserId |
| components/OnboardingFlow.tsx | 16,5 | submit → postFirstLaunch; по необходимости, п.5 |
| components/dayScreen.ts | 6,2 | обработки отчёта нет; по необходимости, п.6 |
| mockEnv.ts | 2,5 | dev-мок, правка не нужна; по необходимости, п.9 |
