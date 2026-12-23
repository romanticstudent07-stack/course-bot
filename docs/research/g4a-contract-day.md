# g4a-contract-day — контракт day/* против кода (ИССЛЕДОВАНИЕ; D-26, D-33)
Hash 551f85f. Правило К — docs/process/CANON-CHECK.md; код — «как сейчас» (К-2 п.5).
Контракт — docs/architecture/build/miniapp-api-contract.yaml@551f85f, код — apps/api/app/routers/day.py@551f85f; оба прочитаны частями docs/split/*@303d72c (без изменений). Правка — DOCS: architecture/build/miniapp-api-contract.yaml.
Канон: проверено DECISIONS.md (Р-12, Р-20, НП тел и кодов day/* не задают) и контракт целиком; normative/ и блок 03 — не проверено (вне списка).
Строки day.py: :856 и :905 — из контракта (промежуток 49 строк совпал с кодом), «≈» — счёт от них. Точные строки обоих файлов и факты вне списка — Г1 (блок Git Bash в ответе З1; метки day, contract, require, ttl, errors, sync).

## 1. Эндпоинты (в day.py 4 маршрута)
| путь · метод | контракт | код day.py | исход |
|---|---|---|---|
| /day/current · GET | только summary «Текущий день + чек-лист» | get_day_current ≈:821, DayCurrentOut; 200, 401, 404, 503 | нет в контракте |
| /day/test-enter · POST | summary (day.py:856); 202, 200, 401, 403, 404, 409, 503; схема «по коду» | post_day_test_enter :856, TestEnterOut; коды те же | совпадает; нет схемы и 429 |
| /day/marks · PUT | summary (day.py:905); 200, 401, 403, 404, 409, 422, 503; схемы «по коду» | put_day_marks :905, DayMarkIn/Out, UPSERT; коды те же | совпадает; нет схем, тела и 429 |
| /day/report/submit · POST | summary «повтор → тот же 200, D-26»; X-Client-Op-Id; TODO тела и П-31 | post_day_report_submit ≈:942, DayReportIn/Out; 200, 404, 409, 422, 503 | нет в контракте; повтор после срока ключа — противоречит → В1 |
Общее: вход и rate-limit — роутер miniapp_v1 в main.py (docstring day.py) → 401, 429; require_participant → 403, как у test-enter и marks в контракте (session_auth.py — Г1 require). Ошибки — {code, message} (_error). У GET /day/current 409 нет (D-33 пишет «нет ответов 409»).

## 2. Правки DOCS (исход «нет в контракте»)
К-6: [ШТАБ-тех: D-26, D-33, К-5 22.12]. Normative не задет — врезок и OVERRIDES нет. До правки — Г1 sync. Summary report/submit не тронут (В1). У ошибок — только description, как у test-enter и marks сейчас.

### 2.1 · architecture/build/miniapp-api-contract.yaml · components.schemas
Найди (последняя строка SessionToken):
            api_version: { type: string, example: "v1", description: "Константа v1 (Ш-22)" }
Замени на (та же строка + 5 схем):
            api_version: { type: string, example: "v1", description: "Константа v1 (Ш-22)" }

        DayMark:
          type: object
          required: [block_id, value]
          description: "course-bot day.py: DayMarkIn и DayMarkOut"
          properties:
            block_id: { type: string, pattern: "^[a-z0-9_]{1,32}$" }
            value: { type: string, enum: [done, not_done] }

        DayBlock:
          type: object
          required: [block_id, title_key, help_key, critical, mark]
          properties:
            block_id: { type: string }
            title_key: { type: string }
            help_key: { type: string }
            critical: { type: boolean }
            mark: { enum: [done, not_done, null], description: "нет строки day_marks → null" }

        DayCurrent:
          type: object
          required: [status, lives, test_entry]
          description: |
            Ответ GET /day/current (course-bot day.py, DayCurrentOut); незаданные поля не отдаются. Нет позиции (not_started, entering) — только status, lives, test_entry.
            Статус при позиции: submitted → queued (до queued_until) → closed → open. queued: position, blocks, min_optional — null; reflection_required нет. queued_until не null только в queued.
            buttons_active — окно open и не submitted; can_submit — open, окно open, все блоки отмечены. Время — в поясе участника.
          properties:
            status: { type: string, enum: [not_started, entering, open, submitted, queued, closed] }
            lives: { type: integer }
            test_entry: { type: boolean, description: "флаг DAY_TEST_ENTRY_ENABLED и нет позиции" }
            position: { type: [object, "null"], required: [stage_no, module_no, day_no], properties: { stage_no: { type: integer }, module_no: { type: integer }, day_no: { type: integer } } }
            day_started_at: { type: [string, "null"], format: date-time }
            blocks: { type: [array, "null"], items: { $ref: "#/components/schemas/DayBlock" } }
            min_optional: { type: [integer, "null"] }
            can_submit: { type: [boolean, "null"] }
            active_from: { type: [string, "null"], format: date-time }
            deadline_at: { type: [string, "null"], format: date-time }
            queued_until: { type: [string, "null"], format: date-time }
            buttons_active: { type: [boolean, "null"] }
            reflection_required: { type: boolean }

        DayReportOut:
          type: object
          required: [verdict, queued]
          properties:
            verdict: { type: string, enum: [passed, not_passed, all_not_done] }
            queued: { type: boolean, description: "всегда true" }

        TestEnterOut:
          type: object
          required: [status]
          properties:
            status: { type: string, enum: [already, entering] }

### 2.2 · там же · paths: /day/current и /day/report/submit
Найди (7 строк до пустой строки перед /day/test-enter):
      /miniapp/v1/day/current:
        get:
          summary: "Текущий день + чек-лист"

      /miniapp/v1/day/report/submit:
        post:
          summary: "Отправить отчёт дня (повтор с тем же X-Client-Op-Id → тот же 200, course-bot D-26)"
          parameters: [{ in: header, name: X-Client-Op-Id, required: true, schema: { type: string, format: uuid }}]
          # TODO: request body, П-31 (day_counting: on_confirmed_db_write)
Замени на:
      /miniapp/v1/day/current:
        get:
          summary: "Текущий день + чек-лист (course-bot day.py, get_day_current); только typ=participant; только чтение"
          responses:
            "200": { description: "Состояние дня", content: { application/json: { schema: { $ref: "#/components/schemas/DayCurrent" } } } }
            "401": { $ref: "#/components/responses/Unauthorized" }
            "403": { $ref: "#/components/responses/Forbidden" }
            "404": { description: "PARTICIPANT_NOT_FOUND" }
            "429": { $ref: "#/components/responses/RateLimited" }
            "503": { description: "SERVICE_UNAVAILABLE — ошибка БД; DAY_CONTENT_MISSING" }

      /miniapp/v1/day/report/submit:
        post:
          summary: "Отправить отчёт дня (повтор с тем же X-Client-Op-Id → тот же 200, course-bot D-26)"
          description: |
            Только typ=participant; замок participant:pid, одна транзакция; время — сервера.
            Повтор проверяется до проверок дня: тот же op и то же тело → 200 с прежним verdict без записи; другое тело → 409 IDEMPOTENCY_CONFLICT.
            marks — каждый блок дня ровно один раз, иначе 422 MARKS_INCOMPLETE.
            reflection — без NUL; в день рефлексии обязательна, после strip от 2 символов (иначе 422 REFLECTION_REQUIRED); в другой день не сохраняется.
            Жизни не меняются; passed → следующий день контента, если он есть, иначе та же позиция; следующий день — queued в GET /day/current.
            П-31 (day_counting: on_confirmed_db_write): 200 только после commit; ошибка БД, в том числе на commit → 503.
          parameters:
            - { in: header, name: X-Client-Op-Id, required: true, description: "UUID версии 4; иначе 422 VALIDATION_ERROR", schema: { type: string, format: uuid } }
          requestBody:
            required: true
            content:
              application/json:
                schema:
                  type: object
                  required: [marks]
                  description: "Лишние поля (pid, day_started_at) игнорируются"
                  properties:
                    marks: { type: array, maxItems: 64, items: { $ref: "#/components/schemas/DayMark" } }
                    reflection: { type: [string, "null"], maxLength: 2000 }
          responses:
            "200": { description: "Принят или повтор", content: { application/json: { schema: { $ref: "#/components/schemas/DayReportOut" } } } }
            "401": { $ref: "#/components/responses/Unauthorized" }
            "403": { $ref: "#/components/responses/Forbidden" }
            "404": { description: "PARTICIPANT_NOT_FOUND" }
            "409": { description: "IDEMPOTENCY_CONFLICT / DAY_NOT_STARTED / DAY_NOT_ACTIVE / DAY_CLOSED / DAY_ALREADY_SUBMITTED" }
            "422": { description: "MARKS_INCOMPLETE / REFLECTION_REQUIRED / VALIDATION_ERROR (тело, X-Client-Op-Id)" }
            "429": { $ref: "#/components/responses/RateLimited" }
            "503": { description: "SERVICE_UNAVAILABLE — ошибка БД, в том числе на commit; DAY_CONTENT_MISSING" }

### 2.3 · там же · /day/test-enter (внутри строк summary и responses)
Найди:
    ответ TestEnterOut — схема по коду (day.py)
Замени на:
    ответ — components.schemas.TestEnterOut
Найди:
    "202": { description: "принято" }, "200": { description: "already — позиция уже есть" },
Замени на:
    "202": { description: "entering — вход принят или уже принят", content: { application/json: { schema: { $ref: "#/components/schemas/TestEnterOut" } } } }, "200": { description: "already — позиция уже есть", content: { application/json: { schema: { $ref: "#/components/schemas/TestEnterOut" } } } },
Найди:
    "409": { description: "RECONSENT_REQUIRED / DAY_STATE_SYNCING (Retry-After: 1)" },
Замени на:
    "409": { description: "RECONSENT_REQUIRED / DAY_STATE_SYNCING (Retry-After: 1)" }, "429": { $ref: "#/components/responses/RateLimited" },

### 2.4 · там же · /day/marks
Найди:
    тело DayMarkIn, ответ DayMarkOut — схемы по коду (day.py)
Замени на:
    тело и ответ — components.schemas.DayMark; повтор или смена value — UPSERT, тот же 200, время первой отметки не меняется
Перед строкой responses пути /day/marks (начинается с «      responses: { "401"») вставь строку:
          requestBody: { required: true, content: { application/json: { schema: { $ref: "#/components/schemas/DayMark" } } } }
Найди:
    "200": { description: "отметка сохранена, DayMarkOut" }
Замени на:
    "200": { description: "отметка сохранена или повтор", content: { application/json: { schema: { $ref: "#/components/schemas/DayMark" } } } }
Найди:
    "422": { description: "BLOCK_NOT_IN_DAY / невалидное тело" },
Замени на:
    "422": { description: "BLOCK_NOT_IN_DAY / невалидное тело" }, "429": { $ref: "#/components/responses/RateLimited" },

## 3. D-26: summary против docs-cycle-3
docs/research/docs-cycle-3.md@551f85f, 26.1: summary "Отправить отчёт дня" + description "Повтор с тем же X-Client-Op-Id → тот же 200 (course-bot D-26)."
Контракт сейчас: summary "Отправить отчёт дня (повтор с тем же X-Client-Op-Id → тот же 200, course-bot D-26)", description нет.
Исход: смысл совпадает, форма другая (правило в summary); текста «найди» из 26.1 в файле нет — повторно не вносить. Код: тот же op и тот же params_hash → 200 {прежний verdict, queued: true} без записи (docstring 2.4) — совпадает; повтор после срока ключа — В1.

## 4. Вопросы Автору (К-4)
В1. Повтор отчёта дня после срока ключа: 200 или 409?
Канон: проверено DECISIONS.md — молчит; build/miniapp-api-contract.yaml — противоречит коду. Контракт: «повтор с тем же X-Client-Op-Id → тот же 200» (без условий). Код day.py, submit_day_report, docstring 2.1: «срок истёк → 409 IDEMPOTENCY_CONFLICT»; SQL «(created_at + ttl < :now) AS expired». normative/ и блок 03 не читались. Срок — TTL_BY_KIND (day_keys.py, Г1 ttl).
А — канон по коду: в description report/submit строка «Повтор после срока ключа day_report → 409 IDEMPOTENCY_CONFLICT». Плюс: только DOCS, 0 кредитов. Минус: очень поздний повтор получит 409.
Б — код по канону: тот же op и то же тело → 200 всегда. Минус: задача api с тестами, ключ без срока.
Мнение: А — клиент повторяет сразу, с тем же X-Client-Op-Id (components.responses.Unauthorized).

## 5. Для ШТАБа
- После sync 2.1–2.4: D-26, D-33 → ARCHIVE; остаток — В1. Н3 docs-cycle-3 закрыт.
- components.responses.Conflict «Повтор с тем же client_op_id» (409, только POST /consents) спорит с D-26 — вне пачки, К-5.
- packages/shared (OpenAPI, AGENT-BRIEF §2) не читался — сверка с правкой: не проверено. Задетые тесты: только DOCS — не ожидается.

## Прочитано (КБ из старта)
- DESIGNER.md 21,5; PACK.md 12,6; CANON-CHECK.md 5,0 — исследование ≤ 15 КБ, К-4 (б).
- docs/STATE.md 18,3 — Г4: D-26, D-33 до выката.
- AGENT-BRIEF.md 17,1 — в day.py 4 маршрута.
- docs/decisions/DECISIONS.md 8,0 — тела day/* не задаёт.
- contract .0–.2, 52,1 — у day/current только summary, тело report — TODO.
- day.py .0–.2, 42,8 — схемы и коды 4 маршрутов.
- docs/DEFECTS-FOUND.md 19,5 — D-26, D-33 решения Автора не ждут.
- docs/research/docs-cycle-3.md 13,0 — 26.1, Н3.
