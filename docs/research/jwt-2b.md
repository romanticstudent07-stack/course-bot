# jwt-2b — контракт и build-файлы для JWT (PLAN §5 п.24)
Hash main: e54a017. Окно ПРОЕКТИРОВЩИК, тип ИССЛЕДОВАНИЕ, окно 2 из 4 (jwt-2a смержено #322; jwt-2c, jwt-2d — их файлы не читал).
Правило К — docs/process/CANON-CHECK.md. Порядок: DECISIONS.md → R-2026-11-29.md → канон. Техника — jwt-2a §6 «решил ШТАБ» и врезка W1 (§3); черновики jwt-2a к 14-data:72 (claims) и :246 (R326) отстали — исправленные в разделе 7 (Ш-14).
Источник контракта: строки 1–553 — jsdelivr @e54a017 (обычный режим, обрыв на :553 «summary: "Report-URI»); строки 200–568 — вывод Git Bash Автора @e54a017 (HEAD e54a017, метка «=== КОНЕЦ БЛОКА ===» есть). Перекрытие 200–553 совпадает. Строки 1–199 посчитаны вручную; якоря ШТАБа :25–33, :96, :118, :129, :184 сошлись; :370, :402, :555, :568 — по Git Bash.
Пути DOCS для правок: architecture/build/miniapp-api-contract.yaml (дальше «контракт»), architecture/build/miniapp-security-checklist.md («checklist»), architecture/build/miniapp-frontend-stack.md («stack»), architecture/build/miniapp-screens.md («screens»).
Тип: П§n = перекрыто R-2026-11-29 §n; С = совпадает; М = канон молчит; Пр = противоречие.

## 1. Места контракта (задача 1)
| строка | цитата дословно | тип | черновик «файл · найди · замени» |
|---|---|---|---|
| :25–26 | «securitySchemes:» / «TelegramInitData:» | П§2 (п.5) | контракт · вставить после :33 схему BearerJWT (раздел 2.1) |
| :27–29 | «type: apiKey» / «in: header» / «name: X-Telegram-Init-Data» | С (заголовок остаётся для входа POST /auth) | нет |
| :31–32 | «Raw initData из Telegram Web App SDK.» / «Валидация: HMAC-SHA256, secret_key = HMAC-SHA256("WebAppData", bot_token).» | С | нет |
| :33 | «TTL auth_date: 24 ч (стандарт), 1 ч (для чувствительных: /erasure, /refund).» | П§1 (60 мин на входе), §3 п.9 (переходный период) | контракт · найди эту цитату · замени «Только POST /miniapp/v1/auth: auth_date не старше 60 мин (R-2026-11-29 §1). Переходный период (R-2026-11-29 §3 п.9): принимается и на остальных маршрутах, TTL 24 ч (Р-12); убрать при выключении входа по initData. 1 ч для /erasure, /refund — при появлении маршрутов (Р-12).» |
| :45 | «code: { type: string, example: "TG_INIT_INVALID" }» | С (код остаётся у POST /auth) | нет |
| :75 | «Пустые поля не отдаются. pid не отдаётся никогда.» | С (W1: pid не отдаётся) | нет |
| :77 | «status: { type: string, enum: [returning, reconsent, new] }» | Пр (контракт против DECISIONS Р-2: «GET /onboarding/status → 200 {"status":"no_access"}»; не JWT, найдено сверх) | контракт · найди эту цитату · замени «status: { type: string, enum: [returning, reconsent, new, no_access] }» — решит ШТАБ (Ш-11) |
| :92 (после PauseOut) | конец схемы PauseOut «planned_end_at: { type: string, format: date-time }» | М | контракт · вставить после :92 схему SessionToken (раздел 2.2) |
| :96 | «description: "initData невалидна / истекла"» | П§3 п.8 | контракт · найди эту цитату · замени описанием Unauthorized из раздела 2.4 |
| :99 (после Unauthorized) | — (ответа 403 в components нет) | М; нужен по §3 п.3, п.8, п.15 | контракт · вставить после :99 ответ Forbidden (раздел 2.4) |
| :105–106 | «RateLimited:» / «description: "Слишком много запросов"» | М (без формата Error и Retry-After; по AGENT-BRIEF §6 код отдаёт 429 RATE_LIMITED + Retry-After) | по желанию: «description: "RATE_LIMITED, заголовок Retry-After (R328)"» — решит ШТАБ |
| :111–112 | «неизвестный SERVER_TIMEZONE, нет текста согласия в text_registry).» | М (ключ подписи — §3 п.6) | контракт · найди эту цитату · замени «неизвестный SERVER_TIMEZONE, нет текста согласия в text_registry, нет ключа подписи session_jwt).» |
| :118 | «- TelegramInitData: []» | П§2 (п.5), §3 п.9 | контракт · найди «security:» + «  - TelegramInitData: []» (:117–118) · замени на три строки: «security:» / «  - BearerJWT: []» / «  - TelegramInitData: []   # переходный период R-2026-11-29 §3 п.9; убрать при выключении» (Ш-7) |
| :121–123 | «paths:» … «# ---------------- Онбординг (SEAM-1) ----------------» | М | контракт · вставить между :121 и :123 раздел «# ---------------- Вход (R-2026-11-29) ----------------» с путями 2.3 |
| :129 | «Порядок на сервере: initData → тело запроса → возраст (без БД; < 18 → 403)» | П§1 | контракт · найди эту цитату · замени «Порядок на сервере: вход (session_jwt typ pre_participant или participant; в переходный период — initData) → тело запроса → возраст (без БД; < 18 → 403)» |
| :136, :138 | «Неизвестный tg_user_id не даёт 403: first-launch — единственная точка» / «Идемпотентность через tg_user_id: повторный вызов → 201 с тем же телом» | С (§3 п.15: повтор не создаёт второго участника; tg_user_id — из входа) | нет |
| :160 | «"201": { description: "Создан или уже существует (тот же pid и short_no)", … PidCreated» | М (как клиент «сразу» получает токен с pid — Ш-1) | по Ш-1: (а) добавить в 201 session_jwt и expires_in; (б) нет правки |
| :162–163 | «"403":» / «description: "Возрастной гейт: < 18 (AGE_GATE_UNDERAGE). pid не создаётся."» | Пр (нет ACCESS_NOT_GRANTED из DECISIONS Р-2; не JWT, найдено сверх; задевает раздельный 403 §3 п.8) | контракт · найди «description: "Возрастной гейт: < 18 (AGE_GATE_UNDERAGE). pid не создаётся."» · замени «description: "AGE_GATE_UNDERAGE — возрастной гейт < 18; ACCESS_NOT_GRANTED — доступ не выдан (Р-2). pid не создаётся."» — решит ШТАБ (Ш-11) |
| :184 | «Параметров и тела нет; tg_user_id — только из проверенной initData. Только чтение.» | П§1 | контракт · найди эту цитату · замени «Параметров и тела нет; tg_user_id — только из проверенного входа: sub токена typ=pre_participant или tg_user_registry по pid токена typ=participant (R-2026-11-29 §1); в переходный период — из проверенной initData. Только чтение.» |
| :188 | «Неизвестный tg_user_id не даёт 403: ответ 200 {status: new} (SEAM-PATCH-1).» | С (основание: токен pre_participant) | нет |
| :202 | «Без БД; участник не обязателен. Тексты — заглушки до юр-ревью.» | С (основание: оба вида токена) | нет |
| :238 | «Нужны действующие C0 и C1.» | С | нет |
| :324, :328 | «Под замком participant:pid, одна транзакция.» / «Идемпотентность: ключ pause_request:{pid}:{op} со сверкой хэша параметров (days, start_date).» | С (pid из токена) | нет |
| :370 | «событие pause_cancel {pause_id}. Пауза ищется по pid из initData, pause_id и kind user;» | П§1 | контракт · найди «Пауза ищется по pid из initData, pause_id и kind user;» (2 вхождения: :370, :402) · замени оба на «Пауза ищется по pid из session_jwt (typ=participant), pause_id и kind user;» |
| :402 | «pause_ended {pause_id, reason: by_participant}. Пауза ищется по pid из initData, pause_id и kind user;» | П§1 | та же правка (второе вхождение) |
| «401» маршрутов участника: :229, :255, :289, :315, :347, :379, :411, :436, :450, :466, :480 | «"401": { $ref: "#/components/responses/Unauthorized" }» | П§3 п.8, п.15 (403 нет) | контракт · в путях onboarding/form (get, post), consents (post), pause, pause/request, pause/cancel, pause/resume, checkup/status, checkup/submit, me/card, me/change-map после строки «"401": …» вставить «"403": { $ref: "#/components/responses/Forbidden" }» |
| :293–301 | «/miniapp/v1/day/current:» … «# TODO: request body, П-31 (day_counting: on_confirmed_db_write)» | М (ответов нет совсем: ни 401, ни 403) | в этой пачке нет; jwt-2c |
| :433, :462 | «Согласия не проверяются (как GET /miniapp/v1/onboarding/form).» / «согласия не проверяются» | С | нет |
| :555 | «security: []          # без initData» | П§2 (глобальная схема меняется; смысл — без входа) | контракт · найди «# без initData» · замени «# без входа: ни session_jwt, ни initData» |
| :556 | «# TODO: body» | М (checklist :86: «TODO на security-эндпоинтах — блокер»; не JWT) | в этой пачке нет (Ш-12) |
| :10 | «version: "0.2.0-skeleton"» | М | по желанию «0.3.0-skeleton» — решит ШТАБ |
| нет в контракте | PUT /miniapp/v1/day/marks, POST /miniapp/v1/day/test-enter (есть в коде по AGENT-BRIEF §6) | М (расхождение контракта с кодом) | Ш-10 |

## 2. Черновик новых частей контракта (задача 2)
Отступы — как в контракте (components — 2 пробела, paths — 2). Имена кодов ошибок — предложение, решит ШТАБ.

2.1 Схема BearerJWT (после :33):
    BearerJWT:
      type: http
      scheme: bearer
      bearerFormat: JWT
      description: |
        session_jwt (R-2026-11-29; техника — research jwt-2a §6, врезка W1). Заголовок Authorization: Bearer <session_jwt>.
        Подпись только HS256; другие alg, в том числе none, не принимаются. kid — в заголовке JWT; на время смены ключа действуют два ключа.
        Claims: sub, typ, auth_time, exp, iat. typ=participant: sub = pid. typ=pre_participant: sub = tg_user_id из проверенной initData (до first-launch).
        Живёт 60 мин; exp не позже auth_time + 24 ч (потолок сессии). Роль, права, доступ (Р-2) и пауза — из БД на каждом запросе.
        Токен не пишется ни в какие логи; на клиенте — только в памяти.

2.2 Схема SessionToken (после :92):
    SessionToken:
      type: object
      required: [session_jwt, expires_in, api_version]
      description: "Ответ POST /miniapp/v1/auth и /auth/refresh (jwt-2a §6, W1). pid не отдаётся."
      properties:
        session_jwt: { type: string }
        expires_in: { type: integer, minimum: 1, description: "Секунд до exp по часам сервера; клиент считает от него, а не от своих часов (R-2026-11-29 §3 п.2)" }
        api_version: { type: string, example: "v1", description: "Значение — Ш-6" }

2.3 Пути (между :121 и :123):
    # ---------------- Вход (R-2026-11-29; jwt-2a §6, W1) ----------------
    /miniapp/v1/auth:
      post:
        summary: "Вход: initData → session_jwt (R-2026-11-29 §1)"
        security: [{ TelegramInitData: [] }]
        description: |
          Тела нет; initData — в заголовке X-Telegram-Init-Data (Ш-5), auth_date не старше 60 мин.
          Есть активный участник с tg_user_id из initData → typ=participant, sub=pid; нет → typ=pre_participant, sub=tg_user_id.
          auth_time — время этого входа (новая сессия, потолок 24 ч). pid в ответе не отдаётся.
          Доступ (Р-2) здесь не проверяется — как сейчас, на маршрутах: first-launch → 403 ACCESS_NOT_GRANTED, status → no_access.
          Rate-limit 10/мин (R328) — отдельное окно, ключ — tg_user_id из проверенной initData; 401 раньше 429 (Ш-9).
          Ответ с Cache-Control: no-store; токен и initData в логи не пишутся.
        responses:
          "200": { description: "Токен выдан", content: { application/json: { schema: { $ref: "#/components/schemas/SessionToken" } } } }
          "401": { $ref: "#/components/responses/Unauthorized" }
          "429": { $ref: "#/components/responses/RateLimited" }
          "503": { $ref: "#/components/responses/ServiceUnavailable" }
    /miniapp/v1/auth/refresh:
      post:
        summary: "Продление по живому session_jwt (R-2026-11-29 §1)"
        security: [{ BearerJWT: [] }]
        description: |
          Тела нет; initData не принимается. Только живой токен; истёкший → 401 AUTH_TOKEN_EXPIRED (новый вход — POST /miniapp/v1/auth).
          Новый токен: auth_time переносится из старого; exp = min(сейчас + 3600, auth_time + 86400).
          Потолок достигнут (новый exp не позже exp старого) → 401 AUTH_SESSION_EXPIRED.
          Старый токен действует до своего exp и новым не отменяется (§3 п.1).
          typ и sub нового токена — по Ш-1 (переход pre_participant → participant после first-launch).
          Rate-limit 60/мин (R328; jwt-2a §6): typ=participant — по pid, typ=pre_participant — по tg_user_id.
          Ответ с Cache-Control: no-store.
        responses:
          "200": { description: "Новый токен", content: { application/json: { schema: { $ref: "#/components/schemas/SessionToken" } } } }
          "401": { $ref: "#/components/responses/Unauthorized" }
          "429": { $ref: "#/components/responses/RateLimited" }
          "503": { $ref: "#/components/responses/ServiceUnavailable" }

2.4 Ответы 401 и 403 раздельно (R-2026-11-29 §3 п.8):
    Unauthorized:
      description: |
        Вход не пройден (формат Error). Коды:
        AUTH_TOKEN_MISSING — нет Authorization: Bearer;
        AUTH_TOKEN_INVALID — подпись, alg, kid, typ или формат не годятся;
        AUTH_TOKEN_EXPIRED — session_jwt истёк; продлить нельзя, нужен новый вход POST /miniapp/v1/auth;
        AUTH_SESSION_EXPIRED — потолок 24 ч от входа (только /auth/refresh);
        TG_INIT_MISSING / TG_INIT_INVALID — POST /miniapp/v1/auth и переходный период: initData нет, невалидна или старше срока (коды прежние — STATE «Решения Автора»).
        Клиент повторяет запрос один раз после нового токена, без цикла; записи остаются в очереди, повтор — с тем же X-Client-Op-Id.
      content:
        application/json:
          schema: { $ref: "#/components/schemas/Error" }
    Forbidden:
      description: |
        Вход пройден, доступа нет (R-2026-11-29 §3 п.3, п.8, п.15), формат Error; без продления токена:
        AUTH_PARTICIPANT_REQUIRED — токен typ=pre_participant на маршруте участника (Ш-2);
        ACCESS_REVOKED — доступ участника отозван (условие — Ш-3).
      content:
        application/json:
          schema: { $ref: "#/components/schemas/Error" }

## 3. Таблица путей → вид токена (задача 3)
«Оба» = pre_participant или participant. Список маршрутов до pid для варианта В; код сверяет jwt-2c.
| № | метод и путь | строка | токен | основание |
|---|---|---|---|---|
| 1 | POST /miniapp/v1/auth | новый | без токена, только initData | R-2026-11-29 §1; раздел 2.3 |
| 2 | POST /miniapp/v1/auth/refresh | новый | оба | R-2026-11-29 §1, §3 п.15 |
| 3 | POST /miniapp/v1/onboarding/first-launch | :124 | оба (participant — как сейчас: 201 тот же pid) | :136–138; R-2026-11-29 §3 п.15 |
| 4 | GET /miniapp/v1/onboarding/status | :180 | оба | :184, :188 «Неизвестный tg_user_id … 200 {status: new}» |
| 5 | GET /miniapp/v1/onboarding/form/config | :198 | оба | :202 «участник не обязателен» |
| 6 | GET /miniapp/v1/onboarding/form | :224 | participant | :230 404 PARTICIPANT_NOT_FOUND |
| 7 | POST /miniapp/v1/onboarding/form | :233 | participant | :238, :256 404 |
| 8 | GET /miniapp/v1/consents | :263 | оба (предложение) | контракт молчит (:263–273); по AGENT-BRIEF §6 «нет участника → []» |
| 9 | POST /miniapp/v1/consents | :274 | participant (предложение) | контракт молчит; отзыв — у существующего участника; реализация не проверена |
| 10 | GET /miniapp/v1/day/current | :293 | participant | контракт молчит; STATE «день/*: pid только из initData через tg_user_registry» |
| 11 | POST /miniapp/v1/day/report/submit | :297 | participant | как №10 |
| 12 | PUT /miniapp/v1/day/marks | нет в контракте | participant | AGENT-BRIEF §6 (код); Ш-10 |
| 13 | POST /miniapp/v1/day/test-enter | нет в контракте | participant | AGENT-BRIEF §6 (код, DAY_TEST_ENTRY_ENABLED); Ш-10 |
| 14 | GET /miniapp/v1/pause | :304 | participant | :316 404 |
| 15 | POST /miniapp/v1/pause/request | :320 | participant | :324, :348 404 |
| 16 | POST /miniapp/v1/pause/cancel | :354 | participant | :370, :380 404 |
| 17 | POST /miniapp/v1/pause/resume | :386 | participant | :402, :412 404 |
| 18 | GET /miniapp/v1/checkup/config | :420 | participant (предложение) | контракт молчит (:420–423); экран onb.checkup идёт после first-launch (screens :22) |
| 19 | GET /miniapp/v1/checkup/status | :425 | participant | :437 404 |
| 20 | POST /miniapp/v1/checkup/submit | :441 | participant | :451 404 |
| 21 | GET /miniapp/v1/me/card | :458 | participant | :467 404 |
| 22 | GET /miniapp/v1/me/change-map | :471 | participant | :481 404 |
| 23 | GET /miniapp/v1/me/legal-data | :485 | participant | :487 «Мои юр.данные»; не реализован (не проверено) |
| 24 | POST /miniapp/v1/export/request | :490 | participant | :492 «данных (152-ФЗ)» субъекта |
| 25 | GET /miniapp/v1/export/{export_id}/download | :497 | participant | :499 |
| 26 | POST /miniapp/v1/photo/submit | :503 | не строится (Р-3) | DECISIONS Р-3 |
| 27 | POST /miniapp/v1/payment/initiate | :518 | не строится (Р-1) | DECISIONS Р-1 |
| 28 | GET /miniapp/v1/payment/status/{payment_id} | :523 | не строится (Р-1) | DECISIONS Р-1 |
| 29 | POST /miniapp/v1/refund/request | :527 | не строится (Р-1, Р-4); при появлении — TTL 1 ч (Р-12) | DECISIONS Р-4; R-2026-11-29 §1 |
| 30 | GET /miniapp/v1/texts/{key} | :533 | оба | контракт молчит; экраны до pid читают тексты (screens :17–19); AGENT-BRIEF §6 — text_registry без участника |
| 31 | POST /miniapp/v1/texts/bulk | :538 | оба | как №30 |
| 32 | GET, PUT /miniapp/v1/notifications/settings | :544 | не строится (Р-6) | DECISIONS Р-6 |
| 33 | POST /security/csp-report | :551 | без входа | :555 «security: []» |
| 34 | GET /healthz | нет в контракте | без входа | AGENT-BRIEF §6 |
Итог: маршруты до pid (оба вида токена) — №2–5, 8, 30, 31; остальные действующие — только participant.

## 4. Build-файлы (задача 4)
Номера строк — ручной подсчёт по jsdelivr (обычный режим); screens :66 совпал с якорем ШТАБа.

checklist:
| строка | цитата | тип | черновик |
|---|---|---|---|
| :16 | «- На backend передавать **исходную строку `initData` целиком**.» | С (на входе POST /auth) | нет |
| :17 | «- Валидация — только на сервере, до создания сессии/PID/любых прав.» | С (сессия = session_jwt после проверки) | нет |
| :27 | «- окно задавать конфигом (`miniapp.init_data.max_age_seconds`, ориентир — 3600);» | С с §1 (60 мин на входе); сейчас 24 ч — Р-12, переходный период | нет |
| :28 | «- при просрочке — требовать повторного запуска Mini App.» | С (§1 экран «Откройте приложение заново») | нет |
| после :30 | — (раздела о session_jwt нет) | М (§3 п.6, п.7, п.15) | checklist · вставить после :30 раздел «## 2а. session_jwt (R-2026-11-29)» с пунктами: «- initData принимается только на входе `POST /miniapp/v1/auth`; остальные запросы — `Authorization: Bearer <session_jwt>`.» «- Подпись только HS256; `alg: none` и другие alg отклоняются; `kid` в заголовке JWT; секрет — в `.env` сервера; на время смены — два ключа.» «- Claims: `sub`, `typ`, `auth_time`, `exp`, `iat`; роль, права, доступ и пауза — из БД на каждом запросе.» «- Срок 60 мин; продление только по живому токену; потолок сессии 24 ч от входа.» «- `typ=pre_participant` не открывает маршруты участника — проверка на каждом маршруте.» «- Токены и initData не пишутся ни в какие логи; на клиенте токен только в памяти, не в localStorage и не в очереди IndexedDB.» |
| :83–84 | «- `initData` не валидируется на сервере — блокер.» / «- Не проверяется свежесть `auth_date` — блокер.» | С | checklist · вставить после :84: «- `session_jwt`: alg не закреплён HS256 (принимается `none` или другой alg) — блокер.» «- Токен или initData в логах; токен вне памяти клиента (localStorage, IndexedDB) — блокер.» «- Вид токена не проверяется на маршрутах участника — блокер.» |
| :86 | «- В `miniapp-api-contract.yaml` есть `TODO` на security-эндпоинтах — блокер.» | С (новые пути без TODO); старый TODO :556 — Ш-12 | нет |
| :36–39 | «3. `payment`;» в порядке first-launch | Пр с Р-1 (не JWT, вне пачки) | нет |

stack:
| строка | цитата | тип | черновик |
|---|---|---|---|
| :25 | «(заголовок `X-Telegram-Init-Data`), не `initDataUnsafe`.» | П§1 | stack · найди «(заголовок `X-Telegram-Init-Data`)» · замени «(заголовок `X-Telegram-Init-Data`, только в `POST /miniapp/v1/auth`)» |
| :29 | «- `WebApp.close()` — закрыть Mini App (после успешной оплаты / завершения онбординга).» | С по JWT (при закрытии чистится кэш, очередь сохраняется — R-2026-11-29 §2); «оплаты» — Р-1, вне пачки | нет |
| :35 | «Каждый запрос к `/miniapp/v1/**` идёт с заголовком `X-Telegram-Init-Data: <raw initData string>`. Сервер:» | П§1 | stack · найди эту цитату · замени «Вход: `POST /miniapp/v1/auth` с заголовком `X-Telegram-Init-Data: <raw initData string>` → `session_jwt`; остальные запросы к `/miniapp/v1/**` — с заголовком `Authorization: Bearer <session_jwt>` (R-2026-11-29). На входе сервер:» |
| :41 | «5. Проверяет `auth_date` (TTL 24 часа стандарт, но можно ужесточить до 1 часа для чувствительных операций» | П§1 | stack · найди «(TTL 24 часа стандарт, но можно ужесточить до 1 часа для чувствительных операций» · замени «(не старше 60 мин — R-2026-11-29 §1; 1 час для чувствительных операций — Р-12, при появлении маршрутов» |
| :42 | «6. Разбирает `user` (JSON) → `tg_user_id`, ищет в `tg_user_registry` → `pid`. Если нет — first-launch, идёт в SEAM-1.» | П§1 (вариант В) | stack · найди эту цитату · замени «6. Разбирает `user` (JSON) → `tg_user_id`, ищет в `tg_user_registry` → `pid`. Есть активный участник — `session_jwt` с `typ=participant` (`sub`=pid); нет — `typ=pre_participant` (`sub`=tg_user_id), клиент идёт в SEAM-1; после first-launch — токен с pid (R-2026-11-29 §1). 7. Ответ `{session_jwt, expires_in, api_version}`; токен — только в памяти; продление `POST /miniapp/v1/auth/refresh` за 5 мин до конца (по `expires_in`, не по часам телефона) и при возврате в приложение; одно продление за раз, остальные запросы ждут.» |
| :64 | «- IndexedDB через **dexie** — кэш конфига текстов, черновиков рефлексий и очереди записи.» | С (токенов в очереди нет — §3 п.7, AD-02) | по желанию дописать «; токенов в IndexedDB нет (R-2026-11-29 §3 п.7)» |
| :65 | «хранится 24 часа в IndexedDB» (client_op_id) | М (очередь может ждать нового входа дольше 24 ч; jwt-2a §6 — открыто → jwt-2c) | нет |
| :66 | «- Тихая переавторизация: при `401` — вызов `Telegram.WebApp.close()` + всплывающая инструкция «переоткрыть кнопкой меню».» | П§1, §3 п.8 | stack · найди эту цитату · замени «- При `401` (R-2026-11-29 §3 п.8): токен истёк — вход `POST /miniapp/v1/auth`, если initData не старше 60 мин, и один повтор; иначе экран «Откройте приложение заново» (`error.401`). Без цикла; очередь записей не выбрасывается, повтор — с тем же `X-Client-Op-Id`. `403` — отдельно, без продления (кроме `AUTH_PARTICIPANT_REQUIRED` — Ш-2).» (толкование «продлить» — Ш-8) |

screens:
| строка | цитата | тип | черновик |
|---|---|---|---|
| :66 | «initData невалидна или устарела → просьба переоткрыть Mini App» (error.401, /error/401) | П§1 | screens · найди эту цитату · замени «Вход не удался: `session_jwt` истёк или достигнут потолок 24 ч, а initData старше 60 мин или невалидна → экран «Откройте приложение заново» (R-2026-11-29 §1); очередь записей сохраняется; текст — заглушка до 0-Б» |
| :67 | «Whitelist-only route открыт не-владельцем» (error.403) | М (403 «нет доступа» участника — §3 п.8 — экрана нет) | решит ШТАБ (Ш-3): по желанию дописать «; 403 участника (ACCESS_REVOKED) — экран решит ШТАБ» |
| :17–19 | onb.welcome, onb.age-gate, onb.consent-152fz — тексты до first-launch | С (основание: texts — оба вида токена) | нет |
| :21–22 | onb.form, onb.checkup — после согласий | С (после first-launch — токен participant) | нет |
| :20, :44, :50 | onb.offer (оферта C2), me.settings-notifications, lifecycle.start | вне пачки (Р-1, Р-6, Р-2 «Устарело: lifecycle.start»; не JWT) | нет |

## 5. OVERRIDES (задача 5)
- :190 «- "initData"» — элемент AD-02.canonical.user_pause_metadata.forbidden_categories (path I4.mini_app_client.R339_indexeddb_cache.write_queue); рядом :189 «- "токены"». Это запрет хранить токены и initData в очереди пауз. Тип: С с R-2026-11-29 §3 п.7 («в очереди IndexedDB (T5-B) токенов нет»). Правки нет.
- Новая запись AD-05 в этой пачке не нужна: задетые места — блок 14-data (врезка W1 и точечные правки) и build (контракт, checklist, stack, screens — точечные правки). OVERRIDES — только для normative.
- Условие: если в normative (I4-wave-d, seam-patch-1) есть ключи входа (session_jwt, refresh, auth_date TTL, R325, R326, R370, R371) — нужна врезка + AD-05 (следующий свободный номер после AD-04). В этом окне не читал — Ш-17.
- Найдено: DECISIONS Р-12 «Устарело: R327 (→ OVERRIDES)», jwt-2a §2 «R327 → OVERRIDES SEAM-1»; в OVERRIDES @e54a017 записи про R327 или SEAM-1 нет. R327 стоит в 14-data (блок), OVERRIDES для блока не применяется — Ш-13.

## 6. Сверка R-2026-11-29 §2 п.5 (задача 6)
Цитата §2: «Контракт miniapp-api-contract.yaml: сейчас только схема TelegramInitData (:25–26, :118)».
Факт @e54a017: :25 «securitySchemes:», :26 «TelegramInitData:» — единственная схема в securitySchemes (:25–33); :118 «- TelegramInitData: []» — глобальный security. Совпадает.
Дополнение: задеты также :27–33 (описание, TTL :33) и :555 «security: []» (исключение для CSP-репорта; комментарий). Схемы Bearer, путей /auth и /auth/refresh в контракте нет — подтверждено.

## 7. Вопросы Автору
Нет. Все найденное — техника (К-5), вынесено в «Для ШТАБА». Ш-3 может оказаться продуктовым — для него строка К-4 подготовлена.

## 8. Для ШТАБА (техника, К-5)
- Ш-1. Как клиент «сразу» получает токен с pid после first-launch (R-2026-11-29 §1). (а) 201 first-launch добавляет session_jwt и expires_in; (б) клиент вызывает POST /auth/refresh, сервер заново ищет участника по tg_user_id и выдаёт typ=participant, auth_time переносится; (в) повторный POST /auth (initData может быть старше 60 мин — онбординг долгий). Мнение: (б) — токены выдают только /auth и /auth/refresh, контракт first-launch не меняется, потеря ответа first-launch лечится тем же refresh.
- Ш-2. Токен pre_participant на маршруте участника (§3 п.15 «отказ»): 403 AUTH_PARTICIPANT_REQUIRED или 404 PARTICIPANT_NOT_FOUND (как сейчас у неизвестного tg_user_id). Мнение: 403 отдельным кодом — клиент делает один refresh (Ш-1 б) и повтор; 404 вводил бы в заблуждение сразу после first-launch.
- Ш-3. 403 «доступ отозван» для существующего участника (§3 п.3 «Доступ отозван → 403 сразу»). Какое состояние это значит — не определено; в контракте у маршрутов участника 403 нет. Если ШТАБ сочтёт вопрос продуктовым — строка для Автора: «Канон: проверено DECISIONS Р-2; R-2026-11-29 §3 п.3; контракт :159–166, :315–318 — противоречит: «Существующих участников гейт не трогает» (Р-2) против «Доступ отозван → 403 сразу» (§3 п.3)».
- Ш-4. Токен participant, а pid удалён (tombstone): сейчас 404 PARTICIPANT_NOT_FOUND. Мнение: на маршрутах оставить 404; refresh по Ш-1 (б) выдаст pre_participant.
- Ш-5. Как передаётся initData в POST /auth: заголовок X-Telegram-Init-Data (тот же валидатор) или тело {initData, client_op_id} (14-data:294 «payload: {initData (raw), client_op_id}»). Мнение: заголовок, без client_op_id — вход и так идемпотентен; правку 14-data:294 добавить в карточку.
- Ш-6. Значение api_version («v1» или info.version) и связь с X-Server-API-Version (R346). Решить в карточке.
- Ш-7. Показывать ли в контракте переходный период (§3 п.9: обе схемы через ИЛИ) или только цель. Мнение: обе схемы с комментарием; при выключении — маленький PR в DOCS убирает TelegramInitData из :118 и абзац «переходный период» из :33.
- Ш-8. §3 п.8 «401 «токен истёк» → продлить и повторить» против §1 «Истёкший session_jwt не продлевается». Толкование в черновиках: AUTH_TOKEN_EXPIRED → новый вход POST /auth (если initData не старше 60 мин) и один повтор; иначе экран. Допуск часов 30–60 с (§3 п.2) — на проверке exp. Клиент продлевает за 5 мин, поэтому в обычной работе истечение редко.
- Ш-9. Ключ rate-limit для /auth — tg_user_id из проверенной initData (401 раньше 429, как сейчас); невалидная initData лимит не тратит. Отдельное окно 10/мин, не общее 60/мин. Подтвердить.
- Ш-10. Пути в коде без контракта: PUT /miniapp/v1/day/marks, POST /miniapp/v1/day/test-enter (AGENT-BRIEF §6). Кандидат в DEFECTS-FOUND или дописать в контракт тем же PR в DOCS; в таблице путей — participant.
- Ш-11. Сверх JWT: контракт против DECISIONS Р-2 — нет no_access в enum (:77) и ACCESS_NOT_GRANTED в 403 first-launch (:162–163). Черновики — раздел 1; править тем же PR в DOCS или записать в DEFECTS — решить.
- Ш-12. :556 «# TODO: body» у /security/csp-report — по checklist :86 это блокер прода. Не JWT; в очередь мелочей.
- Ш-13. Формулировка DECISIONS Р-12 «R327 (→ OVERRIDES)» не подтверждается OVERRIDES @e54a017 (раздел 5).
- Ш-14. Исправленные черновики к jwt-2a (по W1), для карточки:
  14-data:72 — найди «выдаёт `session_jwt` HS256 TTL 60м с `sub=pid`, `role`, `photo_consent`, `helper_perms`.» · замени «выдаёт `session_jwt` HS256 TTL 60м: в заголовке `kid`; claims `sub`, `typ` (participant: `sub`=pid; pre_participant: `sub`=tg_user_id), `auth_time`, `exp`, `iat`; роль, права, доступ и пауза — из БД на каждом запросе; продление — `POST /miniapp/v1/auth/refresh` по живому `session_jwt`, потолок 24 ч от входа (R-2026-11-29).»
  14-data:246 — найди «R326: "session_jwt HS256 TTL 60м; sub=pid, role, photo_consent, helper_perms"» · замени «R326: "session_jwt HS256 TTL 60м; header kid; claims sub, typ, auth_time, exp, iat (typ=participant: sub=pid; pre_participant: sub=tg_user_id); роль и права — из БД (R-2026-11-29)"»
- Ш-15. Строки STATE и AGENT-BRIEF устарели после R-2026-11-29: STATE «Открытые решения Автора» — «D-9 к проду — продление session_jwt (Р-12);» → убрать, в «Закрыто» добавить «продление session_jwt (R-2026-11-29)»; STATE «Решения Автора» — «session_jwt — к проду (Р-12, D-9)» → «session_jwt — R-2026-11-29 (PLAN §5 п.24)»; AGENT-BRIEF §9 «механизм продления `session_jwt` (D-9, Р-12)» — то же. Строка STATE «first-launch: … tg_user_id только из initData» — по смыслу верна (sub токена берётся из проверенной initData); уточнить после выката.
- Ш-16. Выдача exp = min(iat + 3600, auth_time + 86400): потолок соблюдается без отдельной проверки на маршрутах. Подтвердить в карточке.
- Ш-17. До карточек проверить normative I4-wave-d (в т.ч. :678 «covers: [R372, R344]») и seam-patch-1 на ключи входа — нужна ли врезка и AD-05. Файлы в список этого окна не входили.

## 9. Не проверено
- Номера строк контракта 1–199 — ручной подсчёт (якоря ШТАБа сошлись); 200–568 — по Git Bash; совпадение 200–553 — сверка глазами.
- Номера строк checklist, stack, OVERRIDES — ручной подсчёт по jsdelivr (обычный режим), Git Bash не сверял; у screens якорь :66 сошёлся.
- Код (маршруты, ключ rate-limit, GET /consents без участника, тексты без участника, реализованы ли checkup/config, POST /consents, me/legal-data) — только по AGENT-BRIEF §6 (сводка main 4995a06), не по коду; область jwt-2c.
- normative I4-wave-d, seam-patch-1, 14-data — в этом окне не читал (14-data — цитаты из jwt-2a).
- Открытый PR chore/sync-architecture (DESIGNER «DOCS-репо») — не проверял.

## 10. Прочитано
- docs/process/DESIGNER.md — 21 971 Б: ИССЛЕДОВАНИЕ — файл docs/research/<пачка>.md; normative — врезка + OVERRIDES.
- docs/process/PACK.md — 12 747 Б: формат пакета, шаги, ИТОГ; метка конца есть.
- docs/STATE.md — 18 980 Б: initData TTL 24 ч, 401 TG_INIT_MISSING / TG_INIT_INVALID; D-9 ещё в «Открыто».
- AGENT-BRIEF.md — 17 110 Б: require_init_data → rate_limit (401 раньше 429); PUT /day/marks, POST /day/test-enter есть в коде.
- docs/decisions/DECISIONS.md — 8 091 Б: Р-2 (403 ACCESS_NOT_GRANTED, status no_access), Р-12 «R327 (→ OVERRIDES)».
- docs/process/CANON-CHECK.md — 4 856 Б: К-2, К-4, К-5.
- docs/decisions/R-2026-11-29.md — 9 476 Б: вариант Б, потолок 24 ч, вариант В; §2 п.5 — контракт :25–26, :118.
- docs/research/jwt-2a.md — 31 274 Б: W1 и §6 — ответ {session_jwt, expires_in, api_version}, kid в заголовке, claims sub, typ, auth_time, exp, iat.
- docs/architecture/build/miniapp-api-contract.yaml — 38 735 Б: 1–553 jsdelivr + 200–568 Git Bash = целиком; одна схема TelegramInitData.
- docs/architecture/build/miniapp-security-checklist.md — 5 020 Б: окно initData ориентир 3600; раздела о JWT нет.
- docs/architecture/build/miniapp-frontend-stack.md — 6 192 Б: initData на каждом запросе; при 401 — close().
- docs/architecture/build/miniapp-screens.md — 5 470 Б: error.401 :66 — «переоткрыть Mini App».
- docs/architecture/normative/OVERRIDES.yaml — 14 638 Б: :190 «initData» в AD-02 forbidden_categories; записей R327 и SEAM нет.
- Сверх списка: нет.

КОНЕЦ jwt-2b.md
