# jwt-1 — факты session_jwt
Hash f7bb8c8. Окно: Super Agent Standard (27.11); проверено и дополнено ШТАБом 27.11. Только факты, без выводов. Правила окна — docs/process/SUPER-AGENT.md.
«сверено»: ✅ — ШТАБ сверил по файлу @f7bb8c8 целиком или по выводу Git Bash Автора @f7bb8c8; «—» — не сверял. «добавил ШТАБ» — строки, пропущенные окном.

## 1. Решения Автора
| № | цитата | путь:строка | сверено |
|---|---|---|---|
| 1 | «Р-12 (19.10) — initData TTL 24 ч до прода; к проду session_jwt 60 мин (Б14). Устарело: R327 (→ OVERRIDES), D-9, AGENTS /refund.» | docs/decisions/DECISIONS.md:22 | ✅ |
| 2 | «СЕЙЧАС: модель входа не менять — пропуск Telegram (initData) на каждом запросе, TTL 24 ч (как работает и как в контракте API). Проверка подписи и rate-limit уже живые (PR 1a / B-1).» | docs/decisions/R-2026-10-2.md:55–57 | ✅ |
| 3 | «К ПРОДУ (0-Б / Итерация 4 — деньги, возвраты): сознательный пересмотр модели Б14 — обмен initData на собственный session_jwt на 60 минут (короткое окно кражи, встроенный анти-replay).» | docs/decisions/R-2026-10-2.md:58–60 | ✅ |
| 4 | «При внедрении решить механизм продления сессии (в Б14 не расписан). Чувствительный TTL 1 ч включить при появлении маршрутов /refund, /erasure_* (config уже готов).» | docs/decisions/R-2026-10-2.md:60–62 | ✅ |
| 5 | «В любом варианте (в список правок ШТАБу): R327 пометить отменённым SEAM-1 (OVERRIDES); R344 (сверка user.id vs query_id) — в задачу реализации.» | docs/decisions/R-2026-10-2.md:63–64 | ✅ добавил ШТАБ |
| 6 | «Правки для ШТАБа: D-9 → «частично решено (Р-12): TTL 24 ч до прода, пересмотр Б14 к проду»; контракт/checklist/Б14 свести в одну модель — при пересмотре.» | docs/decisions/R-2026-10-2.md:65–66 | ✅ добавил ШТАБ |
| 7 | «Факт Telegram (официальная документация core.telegram.org/bots/webapps): Telegram сам срок жизни initData не контролирует — проверка auth_date на стороне бота; отозвать/обновить initData внутри открытого приложения нельзя.» | docs/decisions/R-2026-10-2.md:67–69 | ✅ |
| 8 | «Р-12 (R327 отменён SEAM-1 → OVERRIDES; D-9 частично; AGENTS TTL 1 ч /refund)» (фрагмент строки) | docs/decisions/DOCS-CANON.md:6 | ✅ |

## 2. Канон
| № | что | цитата | путь:строка | сверено |
|---|---|---|---|---|
| 1 | выдача | «Auth: `POST /miniapp/auth` валидирует Telegram `initData` (HMAC-SHA256 с `secret_key = HMAC("WebAppData", bot_token)`), проверяет `auth_date` TTL 5м (write) / 60м (read) — анти-replay; выдаёт `session_jwt` HS256 TTL 60м с `sub=pid`, `role`, `photo_consent`, `helper_perms`.» (фрагмент строки) | docs/architecture/14-data-durability.md:72 | — |
| 2 | R325–R327 | «R325: "auth_date TTL: 5м (write), 60м (read); авто-refresh через Telegram.WebApp.ready()"»; «R326: "session_jwt HS256 TTL 60м; sub=pid, role, photo_consent, helper_perms"»; «R327: "tg_user_id→pid маппинг в Б1; несуществующий → 403; авто-создание участника через Mini App запрещено"» | docs/architecture/14-data-durability.md:245–247 | — |
| 3 | R344 | «R344: "utility-проверка initData.user.id vs query_id origin; логирование несоответствий в security-audit"» | docs/architecture/14-data-durability.md:273 | ✅ добавил ШТАБ |
| 4 | R344 в И4 | «covers: [R372, R344]» | docs/architecture/normative/I4-wave-d.md:678 | ✅ добавил ШТАБ |
| 5 | параметры | «session_jwt: {alg: HS256, ttl: 3600, claims: [sub, role, photo_consent, helper_perms, exp, iat]}» | docs/architecture/14-data-durability.md:341 | ✅ |
| 6 | схема auth | «auth: POST /auth (initData → session_jwt)»; «returns: {session_jwt, pid, role, photo_consent, helper_perms, api_version}»; «payload: {session_jwt, ...endpoint-specific}» | docs/architecture/14-data-durability.md:315, 297, 300 | ✅ |
| 7 | хранение | «miniapp_session (session_jwt state, короткоживущее)» | docs/architecture/14-data-durability.md:180 | ✅ |
| 8 | обновление | «**Silent re-auth JWT.** Refresh каждые 45 минут в фоне и за 5 минут до `exp`; перед критичной write-операцией (finalize survey, upload photo, export) — форс-проверка `exp-now > 60с`. При неудаче refresh — не разлогинивание, а накопление write-очереди в IndexedDB до следующего успешного auth.» | docs/architecture/14-data-durability.md:104 | ✅ |
| 9 | refresh-эндпоинт | «endpoint: POST /miniapp/v1/auth/refresh»; «payload: {initData}  # свежая»; «returns: {session_jwt, exp}» | docs/architecture/14-data-durability.md:473–475 | ✅ |
| 10 | инвариант | «INV-B14-JWT-NO-DATALOSS:      "истечение JWT не приводит к потере write; локальная очередь до успешного refresh"» | docs/architecture/14-data-durability.md:386 | ✅ |
| 11 | TTL в контракте | «TTL auth_date: 24 ч (стандарт), 1 ч (для чувствительных: /erasure, /refund).» | docs/architecture/build/miniapp-api-contract.yaml:33 | ✅ добавил ШТАБ |
| 12 | TTL в checklist | «- окно задавать конфигом (`miniapp.init_data.max_age_seconds`, ориентир — 3600);» | docs/architecture/build/miniapp-security-checklist.md:27 | ✅ добавил ШТАБ |
| 13 | охват | git grep -c "session_jwt" -- docs/architecture @f7bb8c8: только 14-data-durability.md — 8 совпадений | вывод Автора | ✅ |

## 3. Рабочие файлы (не канон)
| № | цитата | путь:строка | сверено |
|---|---|---|---|
| 1 | «- **Статус:** частично решено (Р-12): TTL 24 ч до прода, session_jwt 60 мин — к проду.» | docs/DEFECTS-FOUND.md:73 | ✅ |
| 2 | «`session_jwt`, которого в контракте `miniapp-api-contract.yaml` нет (там initData на каждом запросе). Без `session_jwt` TTL 300 с сломает Mini App через 5 минут.» | docs/DEFECTS-FOUND.md:88–89 | ✅ |
| 3 | «1. **TTL:** три разных значения (24 ч / 3600 / 300+3600). Модель Б14 опирается на» | docs/DEFECTS-FOUND.md, строка перед 88 | — |
| 4 | «- **Ждём решения Автора:** да — механизм продления `session_jwt` к проду (Р-12); правки зеркала — в DOCS-course-bot.» | docs/DEFECTS-FOUND.md:102 | ✅ |
| 5 | «- R344 (сверка `user.id` vs `query_id`, security-audit) — не реализовано.» | docs/DEFECTS-FOUND.md:68 | ✅ добавил ШТАБ |
| 6 | «24. session_jwt (Р-12) + TTL 1 ч при /refund, /erasure_*. А 1, Р 1.» | docs/process/PLAN.md:81 | ✅ |

## 4. Код как сейчас
| № | что найдено | путь:строка | цитата строки | сверено |
|---|---|---|---|---|
| 1 | TTL 24 ч | apps/api/app/config.py:76 | «init_data_max_age_seconds: int = Field(default=86400, ge=1)» | ✅ текст; номер строки со слов окна |
| 2 | TTL 1 ч, не используется | apps/api/app/config.py:77–78 | «# Для /refund, /erasure_* — будущие итерации (сейчас не используется).»; «init_data_sensitive_max_age_seconds: int = Field(default=3600, ge=1)» | ✅ текст; номер строки со слов окна |
| 3 | комментарий об источниках TTL | apps/api/app/config.py:70–75 | «#   - 14-data-durability.md §14.13 / INV-B14-INITDATA-TTL / R325: 300 (write) / 3600 (read)»; «#     при наличии session_jwt.»; «# Противоречие источников — docs/DEFECTS-FOUND.md, D-9 (решение Автора к проду).» | ✅ текст; номер строки со слов окна |
| 4 | проверка initData | apps/api/app/telegram_init_data.py:162–163 | «def validate_init_data(»; «    raw: str,» | — |
| 5 | зависимость FastAPI | apps/api/app/telegram_init_data.py:220–221 | «async def require_init_data(»; «    x_telegram_init_data: str \| None = Header(default=None, alias=INIT_DATA_HEADER),» | — |
| 6 | TTL в проверку | apps/api/app/telegram_init_data.py:246 | «            max_age_seconds=settings.init_data_max_age_seconds,» | — |
| 7 | слово refund | apps/api/app/pause_rules.py:125 | «def refund_days(planned_end_at: datetime, day_start, tz: str \| None) -> int:» | — |
| 8 | слово erasure | apps/api/tests/expected_tables.txt:12 | «erasure_blacklist» | — |
| 9 | session_jwt в apps/** | apps/api/app/config.py | только комментарий (строка 3 этой таблицы) | — (со слов окна) |

## 5. Расхождения
- TTL auth_date: А «TTL auth_date: 24 ч (стандарт), 1 ч (для чувствительных: /erasure, /refund).» miniapp-api-contract.yaml:33 — Б «ориентир — 3600» miniapp-security-checklist.md:27 — В «TTL 5м (write) / 60м (read)» 14-data-durability.md:72.
- Продление сессии (добавил ШТАБ): А «При внедрении решить механизм продления сессии (в Б14 не расписан).» R-2026-10-2.md:60–61 — Б «Refresh каждые 45 минут в фоне и за 5 минут до `exp`» 14-data-durability.md:104 и «endpoint: POST /miniapp/v1/auth/refresh» 14-data-durability.md:473.

## 6. Не нашёл (со слов окна, ШТАБом не сверено)
- session_jwt, jwt, initData в normative/I2, I3, B17, errata-unified; 17/17-01, 17-07, 17-08, 17-09; 99/99-03; appendix/C, D; build/build-order (есть «Валидация `initData` на сервере», :126), commands-mapping, db-schema.sql, db-tables-index.
- Код выдачи, проверки и продления session_jwt в apps/**.
- Маршруты /refund, /erasure_* в apps/**.

## 7. Прочитано
- Окном: DECISIONS.md целиком; R-2026-10-2.md строки 50–80; DOCS-CANON.md целиком; DEFECTS-FOUND.md 71–103; 14-data-durability.md 60–125, 245–248, 465–485 и по grep; config.py 55–90; telegram_init_data.py, pause_rules.py, expected_tables.txt — по grep.
- ШТАБом 27.11: R-2026-10-2.md и config.py — целиком @f7bb8c8; Git Bash Автора @f7bb8c8 — git grep session_jwt, R344, контракт и checklist; sed строк 14-data-durability (104, 180, 297, 300, 315, 341, 386, 473–475) и DEFECTS-FOUND (73, 88–89, 102).

КОНЕЦ jwt-1.md
