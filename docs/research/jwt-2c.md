# jwt-2c — api и normative для session_jwt (PLAN §5 п.24)
Hash main: 67a515d. ПРОЕКТИРОВЩИК, ИССЛЕДОВАНИЕ, окно 3 из 4 (jwt-2a #322, jwt-2b #324 смержены; jwt-2d — Mini App).
Правило К — docs/process/CANON-CHECK.md. Порядок: DECISIONS.md → R-2026-11-29.md (дальше R-29) → канон. Ш-1…Ш-17 — из старта ШТАБа (хвост jwt-2b §8 по hash пришёл с обрывом).
(GB) — строка из вывода Git Bash Автора @67a515d; без пометки — моё чтение файла @67a515d.

## 1. Маршруты → вид токена
Факт (GB): маршрутов /miniapp/v1 — 22; Depends(require_init_data) в сигнатурах — 20.
Без него: texts.py:82 GET /texts/{key}, texts.py:102 POST /texts/bulk. texts.py, docstring: «401 — из общего роутера /miniapp/v1 (main.py, require_init_data).» get_text и get_texts_bulk берут только session — tg_user_id не нужен. Остальные 20 повторяют зависимость ради ctx.tg_user_id (FastAPI кэширует — rate_limit.py, docstring). health.py:9, security.py:18 — вне роутера (GB).
| код (GB) | маршрут | jwt-2b № | токен |
|---|---|---|---|
| onboarding.py:316, :356 | first-launch, status | 3, 4 | оба |
| onboarding_form.py:337, :353, :386 | form/config, GET и POST form | 5, 6, 7 | config — оба, form — participant (строки по маршрутам не сверены) |
| consents.py:138 | GET consents | 8 | оба: «нет участника → 200 []» |
| texts.py:82, :102 | texts | 30, 31 | оба (только роутер) |
| day.py:821, :856, :905, :942 | current, report/submit, marks, test-enter | 10–13 | participant |
| pause.py:684, :695, :730, :754 | pause, request, cancel, resume | 14–17 | participant |
| checkup.py:300, :315, :348 | config, status, submit | 18–20 | participant |
| me.py:264, :272 | card, change-map | 21, 22 | participant |
| support.py:242 | POST support/question | нет | participant |
Вывод: в коде до pid — №3, 4, 5, 8, 30, 31 (+ новый №2) — итог jwt-2b совпал. Есть в jwt-2b, нет в коде: №9 POST /consents (в consents.py только GET), №23–25.
support.py, docstring: «2) … active_pid_locked — нет → 404 PARTICIPANT_NOT_FOUND; 3) C0 и C1 действуют … 409 RECONSENT_REQUIRED»; Р-19: «Помощь» после 18+ и согласий. Черновик: таблица jwt-2b §3 · добавить «support/question | participant | Р-19». В контракте пути нет (Ш-24).

## 2. Вход сейчас и переходный период
Факты: require_init_data (:220, GB) берёт X-Telegram-Init-Data, срок — settings.init_data_max_age_seconds (:246, GB); validate_init_data получает max_age_seconds параметром (:166), проверка «if current - auth_date > max_age_seconds» (:201). config.py:76 = 86400, :78 = 3600 («сейчас не используется»).
Вывод: 60 мин для POST /auth — тот же validate_init_data с другим max_age; проверка не меняется.
Точки правки (R-29 §3 п.9):
- новый app/session_auth.py: require_auth → AuthContext {kind: participant | pre_participant | init_data, pid, tg_user_id}. Есть Bearer → JWT (только HS256, kid, exp с допуском, typ, потолок). Нет Bearer и включён переходный режим → require_init_data как сейчас (24 ч). require_participant: pre_participant → 403 до БД (jwt-2b Ш-2);
- main.py: зависимость роутера → require_auth (main.py не читал, Ш-18);
- 20 сигнатур → require_auth или require_participant по таблице §1;
- POST /auth: validate_init_data(max_age = auth_init_data_max_age_seconds); только find_active_participant (§7).
config.py — блок «# --- session_jwt (R-2026-11-29) ---» после init_data_future_skew_seconds: session_jwt_secret: SecretStr (пусто → 503 SERVICE_MISCONFIGURED); session_jwt_kid; session_jwt_secret_prev, session_jwt_kid_prev (смена ключа, §3 п.6); session_jwt_ttl_seconds=3600; session_max_age_seconds=86400; session_jwt_leeway_seconds=30 (§3 п.2); auth_init_data_max_age_seconds=3600; auth_rate_limit_per_minute=10; auth_refresh_rate_limit_per_minute=60; init_data_fallback_enabled=True (выключение — переменной, откат без пересборки). init_data_max_age_seconds остаётся на переходный период.

## 3. Rate-limit
Факт rate_limit.py, docstring: «ключ rl:miniapp:{tg_user_id}:{unix_minute}, INCR; результат 1 → EXPIRE 120»; «ключ — tg_user_id из ПРОВЕРЕННОЙ initData (в R328 — pid …) — D-7»; rate_limit(ctx = Depends(require_init_data)), window_key(tg_user_id, now); лимит 60. Предположение R-29 §3 п.10 подтверждено.
Вывод (§3 п.10, п.15): rate_limit — от require_auth; participant → rl:miniapp:p:{pid}:{min}; pre_participant и init_data → rl:miniapp:t:{tg_user_id}:{min}. /auth: rl:auth:{tg_user_id}:{min}, 10/мин, после проверки initData (401 раньше 429). /auth/refresh: rl:refresh:{p|t}:{id}:{min}, 60/мин. Окна отдельные (Ш-21). На выкате счётчик обнулится один раз — безвредно.

## 4. Dedup и очередь
Факты: day_keys.py:69 TTL_DAY_REPORT="1 hour", остальные "3650 days"; :43–44 «Срок ttl в логике не проверяется, кроме day_report: submit отвечает 409 на повтор после created_at + ttl (api-3).»; day_done:{pid}:{dsa} — 3650 days.
Канон 15-04 §4.2: «двухэшелонная идемпотентность (tier-1 короткий ключ против дребезга + tier-2 durable … против долгого повтора после истечения TTL; у каждого эффекта обязан быть tier-2)»; YAML parked_to_step_5: dedup_key_ttl.
Вывод:
- пауза (pause_request, pause_op — 3650 days): повтор в любой срок — как повтор; правки нет;
- отчёт: дошёл, ответ потерян, повтор позже 1 ч → 409; дубля нет (tier-2 day_done). Не дошёл → ключа нет, примет, если день открыт (правило дня). Код 409 — не проверен (надо дочитать);
- правки TTL нет [ШТАБ-тех, 15-04 §4.2].
Для jwt-2d: client_op_id живёт с записью и не перевыпускается; PAUSE_SLOT_TTL_MS = 24 ч (pauseQueueStore.ts:45, GB); 409 отчёта после 1 ч — «уже принято» (после дочитки кода).

## 5. api_version (Ш-6)
Факт (GB): api_version, X-Server-API-Version, X-MiniApp-Client-Version в apps — 0. Строку канона с заголовками не читал — надо дочитать.
Канон: R346 (14-data:279) перекрыт R-29 §2: «переход на session_jwt — внутри /miniapp/v1, не major».
Предложение: SessionToken.api_version = "v1" (константа API_VERSION = префикс пути); заголовки — не в этой пачке (Ш-22).

## 6. day/marks, day/test-enter (Ш-10)
Факты: day.py:905 PUT marks, :942 POST test-enter (GB). config.py: «Выключен → POST /miniapp/v1/day/test-enter отдаёт 404 до любых запросов к БД». STATE «Мелочи»: 404 «Участник не найден» на PUT marks. Тело, коды, X-Client-Op-Id — не проверено.
Черновик (контракт · после пути day/report/submit; security — глобальная):
    /miniapp/v1/day/marks:
      put:
        summary: "Отметки дня (day.py:905); только typ=participant"
        responses:
          "401": { $ref: "#/components/responses/Unauthorized" }
          "403": { $ref: "#/components/responses/Forbidden" }
          "404": { description: "PARTICIPANT_NOT_FOUND" }
    /miniapp/v1/day/test-enter:
      post:
        summary: "Тестовый вход (day.py:942), только DAY_TEST_ENTRY_ENABLED=true; typ=participant"
        responses:
          "401": { $ref: "#/components/responses/Unauthorized" }
          "403": { $ref: "#/components/responses/Forbidden" }
          "404": { description: "флаг выключен (до БД) или PARTICIPANT_NOT_FOUND" }
Тело и остальные коды — после дочитки (Ш-24).

## 7. Normative (Ш-17)
I4-wave-d (GB):
| строка | канон | R-29 | тип |
|---|---|---|---|
| :625 | periodic: every 45min | §2: R370 «каждые 45м» перекрыт | П |
| :626 | pre_expiry: 5min before token exp | §1 «за 5 мин до конца» | С |
| :627 | pre_action: before finalize/upload/export | §1: «до конца < 60 с → сначала продление (как R371)», перед отчётом, рефлексией, паузой | П |
| :628–631 | on_401: «войдите заново через Telegram», never_silent_fail | §3 п.8: сначала POST /auth (initData ≤ 60 мин) и один повтор, иначе экран | С, шаг добавлен |
| :988 | RISK-L-18 CLOSED via on_401_from_reauth | ветка остаётся | С |
| CSP | connect_src 'self'; unsafe-eval запрещён | /auth — тот же origin | С |
Врезка (DOCS architecture/normative/I4-wave-d.md · после шапки):
    > **Перекрыто R-2026-11-29 (AD-05).** R370_R371_silent_reauth: periodic every 45min не применяется; продление — за 5 мин до exp (по expires_in) и при возврате в приложение; pre_action — только при остатке < 60 с, перед отчётом, рефлексией, паузой. on_401: сначала POST /miniapp/v1/auth (initData ≤ 60 мин) и один повтор, иначе экран «Откройте приложение заново». never_silent_fail и RISK-L-18 — как есть. Тело ниже не переписано.
OVERRIDES (формат сверить с AD-04):
    - id: AD-05
      path: I4.mini_app_client.R370_R371_silent_reauth
      source: docs/decisions/R-2026-11-29.md §1, §2
      override: "45 мин → за 5 мин до exp и при возврате; pre_action при < 60 с; on_401 → POST /auth и один повтор, иначе экран"
      keeps: [never_silent_fail, RISK-L-18]
seam-patch-1 (целиком): о входе, initData, auth_date, токенах — ничего. Есть только канал pid: «любой путь создания строки tg_user_registry с реальным pid вне обработчика первого запуска Mini App блокирует релиз». Вывод: врезка не нужна; в карточку api — запрет и тест (Ш-26).

## 8. R344
Факт: CSP в I4 «covers: [R372, R344]» (старт); R-29 §1, §3 п.14 — R344 в задачу. Текст R344 не читал.
Вывод (предположение): R344 касается CSP. Токен в памяти (§3 п.7) защищён, только пока нет XSS, поэтому в задачу JWT — сверить, что CSP по I4 отдаётся и /security/csp-report жив. Где CSP задаётся — не проверено.

## Вопросы Автору
Нет: всё — техника (К-5) или решено R-29.

## Для ШТАБА (К-5)
- Ш-18. /auth и /auth/refresh — отдельный роутер без общих зависимостей: иначе /auth/refresh без initData получит 401 от require_init_data. Нужен main.py.
- Ш-19. В токене participant только pid (R-29 §2): require_auth ищет активную строку tg_user_registry по pid; нет (tombstoned) → 401 AUTH_TOKEN_INVALID. Роутеры меняют только зависимость. Мнение: так — меньше задетых тестов.
- Ш-20. Переходный режим: есть Bearer — проверяется только он; нет обоих → TG_INIT_MISSING при init_data_fallback_enabled, потом AUTH_TOKEN_MISSING.
- Ш-21. Ключи и окна rate-limit — §3; INCR+EXPIRE одной командой (мелочь STATE) — в ту же карточку.
- Ш-22. api_version = "v1".
- Ш-23. TTL day_report не менять; 409 после 1 ч — в jwt-2d.
- Ш-24. day/marks, day/test-enter, support/question — в контракт после дочитки.
- Ш-25. Врезка I4 + AD-05 — в маленький PR DOCS с правками контракта.
- Ш-26. Тест: /auth и /auth/refresh не создают строку tg_user_registry (SEAM-1).

## Надо дочитать
- apps/api/main.py — роутер miniapp_v1 и зависимости (Ш-18).
- day.py :821–:980 — marks, test-enter, ветка 409 report/submit.
- onboarding_form.py :337, :353, :386 — какой из них form/config.
- 14-data-durability.md: строка R344; строки X-Server-API-Version.
- OVERRIDES.yaml — запись AD-04; конфиг nginx Mini App — CSP.
- apps/api/tests — вызовы rate_limit, window_key, require_init_data (правило Т).

## Прочитано
| путь | КБ | главный факт |
|---|---|---|
| DESIGNER.md, PACK.md | 21,5; 12,4 | правила; метка конца есть |
| docs/STATE.md, AGENT-BRIEF.md | 18,5; 16,7 | роутер miniapp_v1: initData → rate_limit |
| DECISIONS.md, R-2026-11-29.md | 7,9; 9,8 | Р-12; §1–§3 |
| docs/research/jwt-2b.md | 41,9 | таблица §3; хвост §8 оборван |
| telegram_init_data.py | 9,8 | max_age — параметр |
| rate_limit.py | 6,5 | ключ tg_user_id |
| config.py | 6,1 | 86400 / 3600 |
| day_keys.py | 8,8 | day_report 1 h |
| 15-04-atomicity-idempotency.md | 16,2 | tier-1 + tier-2 |
| seam-patch-1-onboarding.md | 13,4 | входа нет, только канал pid |
| texts.py (по необх.) | 4,4 | без ctx |
| consents.py (по необх.) | 5,9 | только GET, без участника [] |
| support.py (по необх.) | 10,9 | нужен участник и C0/C1 |
