# jwt-mini-1 — Mini App: session_jwt в api/client.ts и смена токена после first-launch

## 1. Паспорт
- id: jwt-mini-1 · заголовок PR: «feat(miniapp): session_jwt — вход, продление, 401/403 (jwt-mini-1)»
- Ветка кода: feat/jwt-mini-1 · режим: Р0+ (КОДЕР, 0 кредитов) · зависит от: jwt-api-1 #333 (в main).
- Источник: docs/research/jwt-2d.md (Ш-27…Ш-33), окно КАРТОЧКИ @847b629. Бывшая jwt-mini-2 слита сюда (решил ШТАБ, К-5).

## 2. Цель
Mini App входит один раз по initData (POST /auth), дальше шлёт Authorization: Bearer. Продлевает токен за 5 мин до конца,
при возврате в приложение и перед запросом при остатке < 60 с. На 401/403 по токену — один вход или продление и один повтор.
После 201 first-launch сразу меняет токен на токен с pid. /auth ответил 404 (откат api) — старый заголовок initData до перезапуска.

## 3. Решения Автора (дословно, docs/decisions/R-2026-11-29.md)
- §1: «Продление — только по живому (не истёкшему) session_jwt → новый session_jwt. Клиент продлевает за 5 мин до конца и при возврате в приложение. Перед важной записью (отчёт, рефлексия, пауза): до конца < 60 с → сначала продление (как R371).»
- §1: «Истёкший session_jwt не продлевается. JWT истёк и initData старше 60 мин → экран «Откройте приложение заново»; записи ждут в очереди (INV-B14-JWT-NO-DATALOSS, 14-data:386), повтор — с тем же X-Client-Op-Id.»
- §1: «После создания участника (first-launch) клиент сразу получает session_jwt с pid.»
- §3 п.1: «в клиенте одно продление за раз, остальные запросы ждут его.» п.2: «клиент считает от выданного сервером «живёт N секунд», а не от своих часов».
- §3 п.6: «токены не писать ни в какие логи.» п.7: «JWT только в памяти, не в localStorage; в очереди IndexedDB (T5-B) токенов нет.»
- §3 п.8: «401 «токен истёк» → новый вход POST /auth (если initData не старше 60 мин) и один повтор, без цикла» … «Очередь записей при 401 запись не выбрасывает; повтор с тем же X-Client-Op-Id — без дублей.»
- §3 п.9: «На каждом шаге — откат.» п.15: «после first-launch клиент сразу меняет токен, и повтор first-launch не создаёт второго участника».
Решения ШТАБа (К-5) — Д1–Д10 в разделе 7, метка [ШТАБ] у каждого; Ф4 (visibilitychange, не activated), Ф5 (404 → legacy), Ф7 (коды).

## 4. Выдержки архитектуры
Не нужны: канон для клиента перекрыт R-29 §2 — «R370 (14-data:436) «refresh каждые 45м + за 5м до exp» → за 5 мин до конца и при
возврате в приложение; «не разлогинивать при неудаче — очередь» — сохраняется.» Контракт POST /auth и /auth/refresh — в main (sync #332).

## Канон и решения
(а) R-29 §1; §2 (R370 14-data:436, 14-data:100, R380 14-data:454); §3 п.1, 2, 6, 7, 8, 9, 15; miniapp-api-contract.yaml — /auth, /auth/refresh (sync #332).
(б) Противоречия канона перекрыты R-29 §2 (DECISIONS.md, «JWT 29.11»); новых нет.
(г) Правок канона нет.

## 5. ЧТО ПРОЧИТАТЬ (КБ = байты/1024)
| файл | КБ | зачем |
|---|---|---|
| docs/process/CODER.md | 6,0 | база |
| docs/process/PACK.md | 12,4 | база, формат пакета |
| AGENT-BRIEF.md | 16,7 | база, запреты §3 |
| docs/decisions/DECISIONS.md | 7,9 | база |
| docs/tasks/jwt-mini-1.md | 13,0 | эта карточка |
| docs/decisions/R-2026-11-29.md | 10,8 | §1, §3 |
| apps/miniapp/src/api/client.ts | 22,1 | правка |
| apps/miniapp/src/components/OnboardingFlow.tsx | 16,5 | правка submit |
| apps/miniapp/src/api/client.test.ts | 0,9 | образец теста, не меняется |
Чтение КОДЕРА ≈ 106 КБ (база 43,0 + карточка 13,0 + файлы 50,3).

## 6. Файлы
- Изменить: apps/miniapp/src/api/client.ts; apps/miniapp/src/components/OnboardingFlow.tsx.
- Создать: apps/miniapp/src/api/session.test.ts.
- Не трогать: pauseQueue*, pauseRuntime.ts, pause.ts, pauseSend*, drafts.ts, DayPage.tsx, App.tsx, mockEnv.ts, startup.ts, apps/api/**, docs/architecture/**.

## 7. Контракт и поведение
7.1 api @847b629 (факты ШТАБа Ф1; auth.py:16, :63–65, :96, :100, :122):
- POST /miniapp/v1/auth, заголовок X-Telegram-Init-Data → 200 SessionOut {session_jwt: str, expires_in: int, api_version: "v1"}; 401 TG_INIT_MISSING / TG_INIT_INVALID; 503; до выката jwt-api-1 — 404.
- POST /miniapp/v1/auth/refresh, Authorization: Bearer → 200 тот же SessionOut; 401 AUTH_TOKEN_MISSING / AUTH_TOKEN_INVALID / AUTH_TOKEN_EXPIRED / AUTH_SESSION_EXPIRED (потолок 24 ч).
- Обычные маршруты: 401 AUTH_TOKEN_EXPIRED / AUTH_TOKEN_INVALID; 403 AUTH_PARTICIPANT_REQUIRED (токен «до участника»). Переходный режим: api принимает и initData, и Bearer.
7.2 client.ts — состояние модуля (только переменные модуля, ничего при загрузке модуля не выполнять):
    mode: 'unknown' | 'bearer' | 'legacy' = 'unknown'; token: string | null; expiresAt (мс по now());
    timer: setTimeout-хэндл | null; pending: Promise<void> | null; visibilityBound = false;
    now: () => number = () => performance.now()  — Date.now() для сессии не использовать.
Константы: AUTH_PATH '/miniapp/v1/auth', REFRESH_PATH '/miniapp/v1/auth/refresh', REFRESH_BEFORE_MS 300 000, MIN_LEFT_MS 60 000.
Экспорт новых функций: ensureSession(), refreshSession(), sessionOnVisible(), resetSessionForTests(opts?: { now?: () => number }).
Помощники: tokenAlive() = token !== null и expiresAt − now() > 0; clearToken(sent?) — сбрасывает токен и таймер, только если sent не задан или token === sent;
toApiError(response, payload) — вынести из apiRequest текущую сборку ApiError (коды, Retry-After, details) без изменений.
7.3 Вход authWithInitData() [Д1, Д2, Д3 — ШТАБ]:
- readInitData() пусто → запроса нет, mode не меняется (Д1).
- fetch POST AUTH_PATH: только Accept и X-Telegram-Init-Data, без тела, без X-Client-Op-Id, без signal, credentials 'same-origin'.
- 404 → mode = 'legacy' до перезапуска, без ошибки (Ф5). Любой другой ответ → mode = 'bearer'.
- !ok → throw toApiError (401 и 503 уходят наверх, к initData не откатываемся). 200 → parseSession → setToken.
- parseSession: session_jwt — непустая строка, expires_in — конечное число > 0; иначе throw new Error('session: bad response'). Токен в тексте ошибок — нигде.
7.4 setToken(s): token, expiresAt = now() + expires_in·1000; таймер пересоздать: при expires_in > 300 — setTimeout на (expires_in − 300)·1000 мс → refreshSession().catch(() => undefined) (Д4).
7.5 ensureSession() [Д5, Д6]:
- Первый вызов: typeof document !== 'undefined' и !visibilityBound → document.addEventListener('visibilitychange', …visible → sessionOnVisible()); visibilityBound = true.
- mode 'legacy' → return. pending есть → дождаться: ошибка пробрасывается, только если !tokenAlive() (R370: не разлогинивать); return.
- tokenAlive() и остаток > MIN_LEFT_MS → return. tokenAlive() и остаток ≤ MIN_LEFT_MS → refreshSession(), ошибку глотать при tokenAlive().
- Иначе clearToken(); pending = authWithInitData(), в finally pending = null; await pending.
7.6 refreshSession() [Д8]:
- mode 'legacy' или token null → return. pending есть → дождаться (правило 7.5). Токен истёк → clearToken(); return ensureSession().
- Иначе pending = doRefresh(token), в finally pending = null. doRefresh(sent): fetch POST REFRESH_PATH, Accept и Authorization: Bearer sent, без тела.
- 200 → parseSession → setToken. 401 AUTH_TOKEN_EXPIRED / AUTH_SESSION_EXPIRED / AUTH_TOKEN_INVALID или 404 → clearToken(sent) и один authWithInitData() в том же pending.
- Сеть, 429, 503, прочее → throw, токен не трогать.
7.7 sessionOnVisible() [Д5]: mode ≠ 'bearer' или token null → ничего. Истёк → clearToken() без запроса. Остаток < REFRESH_BEFORE_MS → refreshSession().catch(() => undefined).
7.8 apiRequest(path, options) — сигнатура и все экспорты как сейчас; внутри request(path, options, retried = false) [Д7, Ф7]:
- await ensureSession(). Заголовки: mode 'legacy' → X-Telegram-Init-Data как сейчас; иначе token есть → Authorization: Bearer token, X-Telegram-Init-Data не ставить (Ш-20).
- sent = token до fetch. Ошибка, mode 'bearer', sent !== null, !retried:
  401 AUTH_TOKEN_EXPIRED / AUTH_TOKEN_INVALID → clearToken(sent) → ensureSession() → request(path, options, true);
  403 AUTH_PARTICIPANT_REQUIRED → refreshSession() → request(path, options, true). Повтор — тот же clientOpId, body, signal.
- Прочее — throw toApiError, как сейчас. Второй отказ после повтора → ApiError наверх, третьего запроса нет.
- Шапку файла поправить: initData уходит только в POST /auth и в режиме legacy; токен — только память модуля.
7.9 resetSessionForTests(opts): mode 'unknown', token null, timer снять, pending null, now = opts?.now ?? performance.now (обёрткой).
7.10 OnboardingFlow.tsx, submit [Д9]: в .then после 201 — await refreshSession().catch(() => undefined), затем setShortNo и setStep('done').
Импорт refreshSession из '../api/client.ts'; строка в шапке файла. resumeAuth не добавлять: уже pause.ts:185 после успешного GET (тест pause.test.ts:186), фасад pauseRuntime.ts:85–86.

## 8. БД
Нет.

## 9. Тесты
apps/miniapp/src/api/session.test.ts — vitest, environment node (vite.config.ts:37). fetch — vi.stubGlobal('fetch', vi.fn()) с ответами new Response(JSON.stringify(тело), { status });
SDK — vi.mock('@telegram-apps/sdk-react', () => ({ retrieveRawInitData: vi.fn(() => 'query_id=test&hash=test') })); время — resetSessionForTests({ now: () => clock }) с изменяемой переменной clock.
Таймер — vi.useFakeTimers только для setTimeout; на подмену performance.now фейковыми таймерами не полагаться. beforeEach — resetSessionForTests, vi.clearAllMocks.
1. Первый запрос → POST /auth, затем запрос с Authorization: Bearer и без X-Telegram-Init-Data.
2. Два параллельных запроса → один POST /auth.
3. Остаток < 60 с → POST /auth/refresh перед запросом; запрос с новым токеном.
4. 401 AUTH_TOKEN_EXPIRED → /auth → один повтор с тем же X-Client-Op-Id; второй 401 → ApiError, всего 4 вызова fetch.
5. 403 AUTH_PARTICIPANT_REQUIRED → /auth/refresh → повтор с новым токеном.
6. /auth 404 → следующие запросы с X-Telegram-Init-Data, без Authorization; /auth больше не зовётся.
7. /auth 401 → ApiError(401) наверх; один вызов fetch, без цикла.
8. Нет initData (мок → undefined) → /auth не зовётся, запрос уходит без заголовков авторизации.
9. refresh → 401 AUTH_SESSION_EXPIRED → ровно один /auth, затем запрос.
10. /auth 200 без session_jwt → Error; message не содержит initData.
11. Токен не попадает в message ApiError и Error (проверка по строке токена из мока).
12. sessionOnVisible: истёк → сброс без fetch (следующий запрос идёт через /auth); остаток < 300 с → один /auth/refresh.
13. Таймер: после /auth с expires_in 3600 vi.advanceTimersByTime(3300 000) → один /auth/refresh.
Цели: bash tools/check.sh miniapp (tsc, vitest, build). CI — то же плюс docker miniapp.
Задетые тесты: не ожидается, после поиска @847b629 (Init-Data|INIT_DATA_HEADER|retrieveRawInitData|sdk-react|fetch|stubGlobal|vi.mock).
Все «fetch» — строка TypeError('Failed to fetch') в тестах чистых функций; pauseQueue.test.ts:128 — подменный send.
pauseSend.test.ts:13 — vi.mock('../api/client.ts', importOriginal): трогает только postPause* и readTgUserId (:38–40, :63–65); правок не ожидается при условии 7.2 (ничего при загрузке модуля).
Упал тест вне списка — не чинить, «тест X вне списка» в ИТОГ.

## 10. Живые проверки (только после выката api с SESSION_JWT_SECRET — очередь выката п.10, jwt-api-1 #333 — и miniapp)
1. Mini App закрыть и открыть заново (кэш Telegram).
2. А2: старт → GET /onboarding/status 200, день открывается.
3. Логи api за время проверки: нет строки токена и initData.
Аккаунты — только метки А1–А4. Бэкап не нужен (БД не меняется).

## 11. Запреты
- AGENT-BRIEF §3: не логировать initData, hash, auth_date; не доверять initDataUnsafe; новых зависимостей нет.
- Токен — только переменная модуля client.ts: не в IndexedDB, localStorage, sessionStorage, store, React state, лог, текст ошибок, адрес (R-29 §3 п.6, п.7).
- Время сессии — только expires_in и now() (performance.now); Date.now() для сессии — нет (§3 п.2).
- Одно продление или вход за раз (общий pending, §3 п.1). Повтор — не больше одного на исходный запрос.
- Не использовать событие Telegram activated (Ф4). Новых текстов экранов нет; нужен текст — вопрос Автору по К-4.
- Код при загрузке модуля client.ts не выполнять (подписки, таймеры, запросы).

## 12. Критерии готовности
- Все запросы, кроме POST /auth и режима legacy, идут с Authorization: Bearer и без X-Telegram-Init-Data.
- Тесты 1–13 зелёные; tsc и build зелёные; существующие тесты не менялись.
- В diff нет записи токена куда-либо, кроме переменной модуля; нет console.* с токеном или initData.
- В описании PR — список отличий от карточки (или «нет»).

## 13. Оценка
Часы Автора ≈ 0,5–1 (раскладка, check, PR). Кредиты — 0 (Р0+).

## 14. РЕВЬЮЕР: да (трогает initData).
