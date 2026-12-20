# docs-cycle-3 — правки DOCS по DEFECTS (ИССЛЕДОВАНИЕ)
Hash main: 951a36e. Правило К — docs/process/CANON-CHECK.md. Порядок К-2: DECISIONS → build/.
Правки — в репо DOCS-course-bot, пути architecture/… (зеркало: docs/architecture/…@951a36e).
Код этим окном не открывался: «как сейчас» — только по тексту docs/DEFECTS-FOUND.md@951a36e (К-2 п.5).
Normative не задет: все правки в build/ (не I1–I4, не errata, не seam) → врезок и записей OVERRIDES нет.
AD-12 свободен; оставить под R327 (D-9), когда прочитаем файл с R327.
Формат: «найди» и «замени» — блоки с отступом 4 пробела; отступ после этих 4 — как в файле.
D-41, D-42 — не делались (указание ШТАБа).

## D-5 · architecture/build/build-order.md (Итерация 0-А)
Факт: D-5 — Cloudflare Tunnel из РФ нестабилен; на сервере cloudflared чужого проекта, не трогать;
dev-вход Tailscale serve; прод позже — VPS в РФ, туннель через autossh или WireGuard.
Метка: [Автор, канон проверен build-order §0-А] (факты Автора 24.09 записаны в D-5).
5.1 найди:
      в контейнерах на сервере Автора, публичный HTTPS через Cloudflare Tunnel.
замени:
      в контейнерах на сервере Автора; вход — Tailscale serve (только tailnet, только Автор); Cloudflare Tunnel неприменим (course-bot D-5).
5.2 найди:
    `infra/SERVER-IRONCLAD.md`, `infra/docker-compose.dev.yml`, `infra/CLOUDFLARE-TUNNEL.md`.
замени:
    `infra/SERVER-IRONCLAD.md`, `infra/docker-compose.dev.yml`, `infra/README.md`.
5.3 найди:
    1. Docker + Docker Compose v2 + `cloudflared` — установлены на сервере (уже готово).
замени:
    1. Docker + Docker Compose v2 — установлены на сервере (уже готово). `cloudflared` на сервере — служба чужого проекта, не трогать (course-bot D-5).
5.4 найди (2 строки):
    3. Cloudflare Tunnel — именованный туннель на свой домен
       (см. `infra/CLOUDFLARE-TUNNEL.md` в репо реализации).
замени:
    3. Вход: dev — Tailscale serve (только tailnet, только Автор); прод и внешние тестировщики — позже: VPS в РФ как вход, туннель дом→VPS через autossh или WireGuard, не Tailscale (course-bot D-5).
5.5 найди:
       по Menu Button через HTTPS туннеля.
замени:
       по Menu Button через HTTPS входа (шаг 3).

## D-9 (остаток) · контракт, checklist, build-order, Б14, R327
Контракт (выдержка .tmp/r5.txt): модель initData → session_jwt уже есть — BearerJWT, POST /auth,
POST /auth/refresh, переходный период в TelegramInitData и в security. Правок контракта по D-9 нет.
Строк с R327 в выдержке нет.
9.1 · architecture/build/miniapp-security-checklist.md §2. Метка: [Автор против канона → DECISIONS Р-12] + R-2026-11-29 §1.
найди:
    - окно задавать конфигом (`miniapp.init_data.max_age_seconds`, ориентир — 3600);
замени:
    - окно: на входе `POST /miniapp/v1/auth` — 60 мин (R-2026-11-29 §1); в переходный период на остальных маршрутах — 24 ч (Р-12), убрать при выключении входа по initData; окно задаётся конфигом;
9.2 · тот же файл §3, сопутствующая правка. Метка: [Автор против канона → DECISIONS Р-1, Р-2]; C0 и C1 — [канон контракт first-launch].
найди (4 строки):
    1. `age_gate` (hard check — ввод даты рождения);
    2. `legal_consents` (C1–C6, разрешённые);
    3. `payment`;
    4. `pid_creation` (участник материализуется в БД).
замени (4 строки):
    1. `age_gate` (hard check — ввод даты рождения);
    2. `legal_consents` — обязательны C0 и C1; C2–C6 на first-launch не принимаются (контракт first-launch);
    3. `pid_creation` (участник материализуется в БД).
    Оплаты в Mini App нет (Р-1). Доступ (Р-2): без access_grants.status = granted — 403 ACCESS_NOT_GRANTED, pid не создаётся.
9.3 · architecture/build/build-order.md, Итерация 1. Метка: [Автор, канон проверен контракт /auth] (R-2026-11-29 §1).
найди:
    - Валидация `initData` на сервере (эндпоинт `/miniapp/v1/onboarding/first-launch`).
замени:
    - Вход: initData проверяется на сервере только в `POST /miniapp/v1/auth` → `session_jwt` (R-2026-11-29 §1); `first-launch` и остальные маршруты — по `session_jwt` (переходный период — контракт, TelegramInitData).
9.4 Б14: не проверено — нужен architecture/14-data-durability.md, строки initData и сессии.
9.5 R327 → «отменён SEAM-1»: не проверено — нужны файл канона со строкой R327 (RG) и architecture/OVERRIDES.yaml
(формат записи; есть ли уже R327 — Р-12 пишет «R327 → OVERRIDES»). Будет normative → врезка + AD-12.

## D-26, D-33 · architecture/build/miniapp-api-contract.yaml, day/*
По выдержке: PUT /day/marks и POST /day/test-enter уже есть (схемы — «по коду (day.py)»).
Остаётся: /day/current — только summary; тело report/submit — TODO.
26.1 «повтор = тот же 200» (D-26). Метка: [канон §] + по коду: текст D-26.
найди:
          summary: "Отправить отчёт дня"
замени (2 строки):
          summary: "Отправить отчёт дня"
          description: "Повтор с тем же X-Client-Op-Id → тот же 200 (course-bot D-26)."
33.1 Поля /day/current, статусы queued и closed, коды 409, тело report/submit:
не проверено — нужен apps/api/app/routers/day.py (модели ответа current, тело и ответ report/submit, декораторы и коды 409).

## D-34 · шаблон ключа текста
Р-8: ключ — раздел B2…B16/legal с большой буквы + имя маленькими. Схема — B-перечень; контракт — только маленькие буквы.
Метка: [Автор против канона → DECISIONS Р-8].
34.1 · miniapp-api-contract.yaml, /texts/{key}. Найди фрагмент строки parameters:
    pattern: "^[a-z0-9_]+\\.[a-z0-9_]+$"
замени:
    pattern: "^(B2|B4|B5|B7|B9|B10|B14|B15|B16|legal)\\.[a-z][a-z0-9_]*$"
34.2 · тот же файл:
найди:
          summary: "Чтение текста из text_registry по ключу {домен}.{имя}"
замени:
          summary: "Чтение текста из text_registry по ключу {Раздел}.{имя} (Р-8; шаблон — config-schemas/text_registry.schema.json)"
34.3 · architecture/build/config-schemas/text_registry.schema.json, сопутствующая (Р-8: «Устарело: схема без dry»):
найди:
    "enum": ["soft", "neutral", "strict"]
замени:
    "enum": ["soft", "neutral", "dry", "strict"]
34.4 · там же:
найди:
    Тональность одна из трёх (soft/neutral/strict).
замени:
    Тональность одна из четырёх (soft/neutral/dry/strict; Р-8).
Пробелы в JSON сверить в Codespace: файл прочитан через markdown-вид.
Не проверено: Р-8 «B2…B16» — это диапазон или перечень схемы? Нужен R-2026-10-1.md, Р-8.

## D-38 · miniapp-api-contract.yaml, no_access и 403
По выдержке: 403 ACCESS_NOT_GRANTED у first-launch есть (:232); no_access в enum есть (:87).
Описание и first-launch противоречат Р-2. Метка: [Автор против канона → DECISIONS Р-2].
38.1 найди:
            Ответ GET /miniapp/v1/onboarding/status — ровно одна из трёх форм:
замени:
            Ответ GET /miniapp/v1/onboarding/status — ровно одна из четырёх форм:
38.2 найди:
            {status: new} — участника нет или он удалён (erased): тело одинаковое.
замени (2 строки):
            {status: new} — участника нет или он удалён (erased), доступ выдан (Р-2): тело одинаковое.
            {status: no_access} — участника нет и access_grants.status ≠ granted (Р-2); существующих участников гейт не трогает.
38.3 найди:
          summary: "Кто открыл Mini App: returning / reconsent / new (course-bot D-22)"
замени:
          summary: "Кто открыл Mini App: returning / reconsent / new / no_access (course-bot D-22, Р-2)"
38.4 найди фрагмент:
    "Одна из трёх форм OnboardingStatus"
замени:
    "Одна из четырёх форм OnboardingStatus"
38.5 найди:
            Неизвестный tg_user_id не даёт 403: ответ 200 {status: new} (SEAM-PATCH-1).
замени:
            Неизвестный tg_user_id не даёт 403: ответ 200 {status: new}, без доступа — {status: no_access} (Р-2; SEAM-PATCH-1).
38.6 найди (2 строки, first-launch):
            Неизвестный tg_user_id не даёт 403: first-launch — единственная точка
            создания участника (SEAM-PATCH-1).
замени (2 строки):
            Неизвестный tg_user_id с выданным доступом не даёт 403: first-launch — единственная точка
            создания участника (SEAM-PATCH-1). Без доступа (Р-2) — 403 ACCESS_NOT_GRANTED, pid не создаётся.

## D-35 · architecture/build/db-tables-index.md
Факт: D-35 — таблица access_grants (course-bot миграция 0010) в реестре отсутствует.
Владелец: канон молчит; предложение Б4 (рядом с tg_user_registry, SEAM-1) — [ШТАБ-тех], ШТАБ подтверждает (К-5).
35.1 найди:
    | `tg_user_registry` | Б4 (SEAM-1) | Регистрация Telegram-пользователей, первый вход через Mini App |
замени (2 строки):
    | `tg_user_registry` | Б4 (SEAM-1) | Регистрация Telegram-пользователей, первый вход через Mini App |
    | `access_grants` | Б4 (SEAM-1, Р-2) / Б14 | Доступ по промокоду (Р-2): заявка в боте → админ-тема [Выдать доступ]/[Запретить] → флажок по tg_user_id; granted — гейт first-launch |
35.2 найди: `contains: [32 таблицы + 2 роли БД, ссылка на db-schema.sql]` → замени: `contains: [33 таблицы + 2 роли БД, ссылка на db-schema.sql]`
35.3 найди: `## Таблицы (32)` → замени: `## Таблицы (33)`
35.4 найди: `Остальные 24 таблицы наполняются` → замени: `Остальные 25 таблиц наполняются`
35.5 найди: `Столбцы, типы, ключи, индексы для 24 таблиц вне` → замени: `Столбцы, типы, ключи, индексы для 25 таблиц вне`
35.6 Команды /access_grant, /access_deny в bot-commands-registry.yaml и 17/17-01: не проверено: нужен RG
(есть ли команды в коде бота или только кнопки админ-темы по Р-2; файлы не в списке).

## D-39 · architecture/build/miniapp-screens.md, «Служебные экраны»
Факт: D-39 — экран «доступ не открыт» (Р-2 п.8) есть в коде: startup.ts NO_ACCESS_TEXT, NO_ACCESS_BUTTON; App.tsx — фаза no-access.
Метка: [Автор против канона → DECISIONS Р-2].
39.1 найди:
    | `error.403` | `/error/403` | Whitelist-only route открыт не-владельцем |
замени (2 строки):
    | `error.403` | `/error/403` | Whitelist-only route открыт не-владельцем |
    | `access.none` | — | «Доступ не открыт» (Р-2 п.8): участника нет, доступ не выдан — GET /onboarding/status → no_access или first-launch → 403 ACCESS_NOT_GRANTED; текст и кнопка — заглушки в коде (startup.ts); ключ text_registry (формат Р-8) — с настоящими текстами до 0-Б (course-bot D-39) |
Примечание: «Устарело: D-39» в DECISIONS Р-2 — вероятно нумерация канона (appendix/D-source-defects.md), не course-bot; не проверено.

## Итог
| D-N | Файл DOCS | Статус | В ARCHIVE после sync |
|---|---|---|---|
| D-5 | build/build-order.md | готова | да |
| D-9 | checklist §2, §3; build-order, Итерация 1 | готова | нет: Б14 и R327 не проверены |
| D-9 | 14-data-durability.md; R327 + OVERRIDES | не проверено | — |
| D-26 | контракт report/submit | готова (повтор = 200) | нет: тела, D-33 |
| D-33 | контракт day/current, report/submit | не проверено: нужен day.py | нет |
| D-34 | контракт /texts; schema.json | готова | да |
| D-38 | контракт onboarding/status, first-launch | готова | да |
| D-35 | db-tables-index.md | готова | нет: команды — нужен RG |
| D-39 | miniapp-screens.md | готова (экран) | нет: ключ до 0-Б по самой D-39 |

Замечено вне пачки (не делалось, решает ШТАБ): build-order, Итерация 0-Б — Yandex Cloud против Р-9;
build-order, Итерация 3 — me.settings-notifications против Р-6; checklist §8 «35 admin-команд» против 34 (Р-3);
miniapp-screens — ключи onb.* против формата Р-8; db-tables-index отстаёт от таблиц кода (не сверено).

Вопросы Автору: нет (К-4: всё закрыто DECISIONS Р-1, Р-2, Р-8, Р-12 или техникой К-5).

## Надо дочитать
1. Файл канона со строкой R327 (RG) и architecture/OVERRIDES.yaml — D-9, врезка + AD-12.
2. architecture/14-data-durability.md, строки initData (> 30 КБ — кусками) — D-9 Б14.
3. apps/api/app/routers/day.py — модели current и report/submit, коды 409 — D-26, D-33.
4. RG: /access_grant, /access_deny в apps/bot и build/bot-commands-registry.yaml, 17/17-01 — D-35.
5. docs/decisions/R-2026-10-1.md, Р-8 — диапазон разделов ключа — D-34.

## Прочитано (@951a36e)
- docs/process/DESIGNER.md 21 971 — файл исследования до 15 КБ, normative → врезка + OVERRIDES.
- docs/process/PACK.md 12 885 — формат пакета, END, шаги.
- docs/STATE.md 16 807 — сервер 6695d0c; правки канона по частям.
- AGENT-BRIEF.md 17 464 — docs/architecture только чтение.
- docs/decisions/DECISIONS.md 8 077 — Р-1, Р-2, Р-8, Р-12 перекрывают места правок.
- docs/process/CANON-CHECK.md 4 856 — К-2, К-4, К-6.
- docs/DEFECTS-FOUND.md 24 450 — тексты D-5, D-9 (шапка), D-26, D-33…D-35, D-38, D-39.
- docs/architecture/build/build-order.md 15 949 — 0-А на Cloudflare Tunnel; Итерация 1 — initData на first-launch.
- docs/architecture/build/miniapp-screens.md 7 001 — экрана «доступ не открыт» нет.
- docs/architecture/build/db-tables-index.md 5 942 — 32 таблицы, access_grants нет.
- docs/architecture/build/miniapp-security-checklist.md 6 432 — §2а session_jwt есть; §2 — 3600; §3 — payment.
- docs/architecture/build/config-schemas/text_registry.schema.json 3 581 — ключ B-перечень; тона без dry.
- .tmp/r5.txt (выдержка контракта) 28 891 — модель JWT есть; no_access в enum; описание — «три формы»; R327 нет.
