# docs-cycle-3 - правки DOCS по DEFECTS (ИССЛЕДОВАНИЕ)
Hash 951a36e. Правило К - docs/process/CANON-CHECK.md; К-2: DECISIONS -> build/.
Правки - в DOCS-course-bot, пути architecture/... (зеркало docs/architecture/...@951a36e).
Код не открывался: «как сейчас» - по тексту docs/DEFECTS-FOUND.md (К-2 п.5).
Normative не задет (все правки в build/) -> врезок и OVERRIDES нет; AD-12 - под R327 (Н1).
Формат: найди -> замени, найди дословно; «+» - новая строка после найденной; отступ - как у найденной.
D-41, D-42 не делались (указание ШТАБа). Н1-Н5 - раздел «Надо дочитать».

## D-5 · build/build-order.md, Итерация 0-А
Факт D-5 (Автор, 24.09): Cloudflare Tunnel из РФ нестабилен; cloudflared на сервере - чужой проект, не трогать; dev-вход Tailscale serve; прод позже - VPS в РФ, туннель autossh или WireGuard.
Метка: [Автор, канон проверен build-order §0-А].
5.1 найди: публичный HTTPS через Cloudflare Tunnel.
замени: вход — Tailscale serve (только tailnet, только Автор); Cloudflare Tunnel неприменим (course-bot D-5).
5.2 найди: `infra/docker-compose.dev.yml`, `infra/CLOUDFLARE-TUNNEL.md`. -> замени: `infra/docker-compose.dev.yml`, `infra/README.md`.
5.3 найди: Docker Compose v2 + `cloudflared` — установлены на сервере (уже готово).
замени: Docker Compose v2 — установлены на сервере (уже готово); `cloudflared` — служба чужого проекта, не трогать (course-bot D-5).
5.4 найди (2 строки): «3. Cloudflare Tunnel — именованный туннель на свой домен» + «(см. `infra/CLOUDFLARE-TUNNEL.md` в репо реализации).»
замени (1 строка): «3. Вход: dev — Tailscale serve (только tailnet, только Автор); прод и внешние тестировщики — позже: VPS в РФ как вход, туннель дом→VPS через autossh или WireGuard, не Tailscale (course-bot D-5).»
5.5 найди: через HTTPS туннеля. -> замени: через HTTPS входа (шаг 3).

## D-9 (остаток) · контракт, checklist, build-order, Б14, R327
Контракт (выдержка r5): модель initData -> session_jwt есть (BearerJWT, /auth, /auth/refresh, переходный период) - правок нет; R327 в выдержке нет.
9.1 checklist §2 [Автор против канона -> Р-12; R-2026-11-29 §1].
найди: - окно задавать конфигом (`miniapp.init_data.max_age_seconds`, ориентир — 3600);
замени: - окно: на `POST /miniapp/v1/auth` — 60 мин (R-2026-11-29 §1); в переходный период на остальных маршрутах — 24 ч (Р-12), убрать при выключении входа по initData; задаётся конфигом;
9.2 checklist §3, сопутствующая [Автор против канона -> Р-1, Р-2; C0, C1 - канон, контракт first-launch].
найди (3 строки): «2. `legal_consents` (C1–C6, разрешённые);» «3. `payment`;» «4. `pid_creation` (участник материализуется в БД).»
замени (3 строки): «2. `legal_consents` — обязательны C0 и C1; C2–C6 на first-launch не принимаются (контракт first-launch);» «3. `pid_creation` (участник материализуется в БД).» «Оплаты в Mini App нет (Р-1). Доступ (Р-2): без access_grants.status = granted — 403 ACCESS_NOT_GRANTED, pid не создаётся.»
9.3 build-order, Итерация 1 [Автор, канон проверен контракт /auth; R-2026-11-29 §1]. найди: - Валидация `initData` на сервере (эндпоинт `/miniapp/v1/onboarding/first-launch`).
замени: - Вход: initData проверяется на сервере только в `POST /miniapp/v1/auth` → `session_jwt` (R-2026-11-29 §1); `first-launch` и остальные маршруты — по `session_jwt` (переходный период — контракт, TelegramInitData).
9.4 Б14 - не проверено: Н2.
9.5 R327 «отменён SEAM-1» - не проверено: Н1; normative -> врезка + OVERRIDES AD-12 (Р-12: «R327 -> OVERRIDES»).

## D-26, D-33 · контракт day/*
В выдержке уже есть PUT /day/marks и POST /day/test-enter (схемы «по коду (day.py)»); /day/current - только summary; тело report/submit - TODO.
26.1 [канон §; по коду - текст D-26] найди: summary: "Отправить отчёт дня" + description: "Повтор с тем же X-Client-Op-Id → тот же 200 (course-bot D-26)."
33.1 Поля /day/current, статусы queued и closed, коды 409, тело report/submit - не проверено: Н3.

## D-34 · шаблон ключа текста [Автор против канона -> Р-8]
Р-8: ключ - раздел B2…B16/legal с большой буквы + имя маленькими; схема - перечень B; контракт - только маленькие буквы.
34.1 контракт /texts/{key}, фрагмент: pattern: "^[a-z0-9_]+\\.[a-z0-9_]+$" -> pattern: "^(B2|B4|B5|B7|B9|B10|B14|B15|B16|legal)\\.[a-z][a-z0-9_]*$"
34.2 найди: «по ключу {домен}.{имя}"» -> замени: «по ключу {Раздел}.{имя} (Р-8; шаблон — config-schemas/text_registry.schema.json)"»
34.3 text_registry.schema.json, сопутствующая (Р-8 «Устарело: схема без dry»): "enum": ["soft", "neutral", "strict"] -> "enum": ["soft", "neutral", "dry", "strict"]
34.4 там же: «Тональность одна из трёх (soft/neutral/strict).» -> «Тональность одна из четырёх (soft/neutral/dry/strict; Р-8).»
Пробелы JSON сверить в Codespace (файл прочитан в markdown-виде). Диапазон или перечень «B2…B16» - не проверено: Н5.

## D-38 · контракт onboarding/status, first-launch [Автор против канона -> Р-2]
В выдержке: 403 ACCESS_NOT_GRANTED у first-launch есть (:232), no_access в enum есть (:87); описания противоречат Р-2.
38.1 найди: «ровно одна из трёх форм:» -> «ровно одна из четырёх форм:»
38.2 найди: «{status: new} — участника нет или он удалён (erased): тело одинаковое.» -> «{status: new} — участника нет или он удалён (erased), доступ выдан (Р-2): тело одинаковое.» + «{status: no_access} — участника нет и access_grants.status ≠ granted (Р-2); существующих участников гейт не трогает.»
38.3 найди: «returning / reconsent / new (course-bot D-22)"» -> «returning / reconsent / new / no_access (course-bot D-22, Р-2)"»
38.4 найди: «Одна из трёх форм OnboardingStatus» -> «Одна из четырёх форм OnboardingStatus»
38.5 найди: «ответ 200 {status: new} (SEAM-PATCH-1).» -> «ответ 200 {status: new}, без доступа — {status: no_access} (Р-2; SEAM-PATCH-1).»
38.6 first-launch, найди: «Неизвестный tg_user_id не даёт 403: first-launch» -> «Неизвестный tg_user_id с выданным доступом не даёт 403: first-launch»; найди: «создания участника (SEAM-PATCH-1).» -> «создания участника (SEAM-PATCH-1). Без доступа (Р-2) — 403 ACCESS_NOT_GRANTED, pid не создаётся.»

## D-35 · build/db-tables-index.md
Факт D-35: access_grants (миграция 0010) в реестре нет. Владелец - канон молчит; Б4 рядом с tg_user_registry - [ШТАБ-тех], подтверждает ШТАБ (К-5).
35.1 найди: | `tg_user_registry` | Б4 (SEAM-1) | + | `access_grants` | Б4 (SEAM-1, Р-2) / Б14 | Доступ по промокоду (Р-2): заявка в боте → админ-тема [Выдать доступ]/[Запретить] → флажок по tg_user_id; granted — гейт first-launch |
35.2 найди: 32 таблицы + 2 роли -> 33 таблицы + 2 роли; `## Таблицы (32)` -> `## Таблицы (33)`; `Остальные 24 таблицы наполняются` -> `Остальные 25 таблиц наполняются`; `для 24 таблиц вне` -> `для 25 таблиц вне`.
35.3 Команды /access_grant, /access_deny (bot-commands-registry.yaml, 17/17-01) - не проверено: нужен RG (Н4).

## D-39 · build/miniapp-screens.md, «Служебные экраны» [Автор против канона -> Р-2]
Факт D-39: экран «доступ не открыт» (Р-2 п.8) в коде - startup.ts NO_ACCESS_TEXT, NO_ACCESS_BUTTON; App.tsx, фаза no-access; в инвентаре нет.
39.1 найди: | `error.403` | `/error/403` | Whitelist-only route открыт не-владельцем | + | `access.none` | — | «Доступ не открыт» (Р-2 п.8): участника нет, доступ не выдан — status → no_access или first-launch → 403 ACCESS_NOT_GRANTED; текст и кнопка — заглушки в коде (startup.ts); ключ text_registry (формат Р-8) — с настоящими текстами до 0-Б (course-bot D-39) |
D-39 в Р-2 «Устарело» - вероятно нумерация канона (appendix/D-source-defects.md), не course-bot; не проверено.

## Итог
| D-N | Файл DOCS | Статус | В ARCHIVE после sync |
|---|---|---|---|
| D-5 | build-order | готова | да |
| D-9 | checklist §2, §3; build-order Ит.1 | готова | нет: Б14, R327 (Н1, Н2) |
| D-26 | контракт report/submit | готова: повтор = 200 | нет: тела (Н3) |
| D-33 | контракт day/current, report/submit | не проверено (Н3) | нет |
| D-34 | контракт /texts; schema.json | готова | да |
| D-38 | контракт status, first-launch | готова | да |
| D-35 | db-tables-index | готова: таблица | нет: команды (Н4) |
| D-39 | miniapp-screens | готова: экран | нет: ключ до 0-Б (по D-39) |

Вне пачки (не делалось, решает ШТАБ): build-order Ит. 0-Б - Yandex Cloud против Р-9; Ит. 3 - me.settings-notifications против Р-6; checklist §8 «35 admin-команд» против 34 (Р-3); miniapp-screens - ключи onb.* против Р-8; db-tables-index - таблицы кода не сверены.
Вопросы Автору: нет (К-4: закрыто Р-1, Р-2, Р-8, Р-12 и К-5).

## Надо дочитать
Н1. Файл канона с R327 (RG) + architecture/OVERRIDES.yaml - D-9, врезка + AD-12.
Н2. architecture/14-data-durability.md, строки initData (> 30 КБ, кусками) - D-9 Б14.
Н3. apps/api/app/routers/day.py - модели current, report/submit, коды 409 - D-26, D-33.
Н4. RG /access_grant, /access_deny: apps/bot, build/bot-commands-registry.yaml, 17/17-01 - D-35.
Н5. docs/decisions/R-2026-10-1.md, Р-8 - разделы ключа - D-34.

## Прочитано (@951a36e; build/ = docs/architecture/build/; байты - из старта, DESIGNER.md - со слов Автора; итог ≈170 КБ из 200)
- DESIGNER.md 17 425 - до «КОНЕЦ DESIGNER.md»; исследование до 15 КБ.
- PACK.md 12 885 - формат пакета, лимиты.
- docs/STATE.md 16 807 - канон правится по частям.
- AGENT-BRIEF.md 17 464 - architecture только чтение.
- docs/decisions/DECISIONS.md 8 077 - Р-1, Р-2, Р-8, Р-12 перекрывают места правок.
- docs/process/CANON-CHECK.md 4 856 - К-2, К-4, К-6.
- docs/DEFECTS-FOUND.md 24 450 - D-5, D-9 (шапка), D-26, D-33…D-35, D-38, D-39.
- build/build-order.md 15 949 - 0-А Cloudflare Tunnel; Ит. 1 - initData на first-launch.
- build/miniapp-screens.md 7 001 - экрана «доступ не открыт» нет.
- build/db-tables-index.md 5 942 - 32 таблицы, access_grants нет.
- build/miniapp-security-checklist.md 6 432 - §2а есть; §2 - 3600; §3 - payment.
- build/config-schemas/text_registry.schema.json 3 581 - тоны без dry.
- .tmp/r5.txt (выдержка контракта) 28 891 - JWT есть; no_access в enum; «три формы»; R327 нет.
