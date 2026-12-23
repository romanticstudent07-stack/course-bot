# g5b-data-states — 14-data, 10-01, 10-02, DIVISION, остаток D-9 (ИССЛЕДОВАНИЕ, З1)
Hash main 551f85f. 14-data — docs/split/14-data-durability.md.0–3.txt@303d72c (разрез без правок); прочее — docs/architecture/…@551f85f.
Правило К — docs/process/CANON-CHECK.md (К-2: DECISIONS → normative → блоки → build → код). Код не открывался (указание ШТАБа 3): факт кода — блок Git Bash Автора, метки K1–K15 (§7); вывода ещё нет.
Обозначения: «?» — не проверено, ждёт метку из столбца «код»; «→ п.N» — если в коде нет: PLAN §5 п.N; «кД» — кандидат DEFECTS без номера; «ок» — совпадает.
Фото (§14.5–14.6, фото-часть §14.17) не разбиралось: Р-3, Р-5, врезка в 14 есть.

## 1. 14-data-durability.md
| § | требование | код | исход |
|---|---|---|---|
| врезка R-2026-11-29; §14.13 | `POST /miniapp/v1/auth`: initData в заголовке, auth_date ≤60 мин → JWT 60 мин | K1 K3 | ? (PLAN п.24: ✅ #333 #339 #344 #394) |
| врезка | JWT: `kid`; `sub`, `typ` participant/pre_participant, `auth_time`, `exp`, `iat` | K2 | ? |
| врезка | `/auth/refresh` по живому JWT, потолок 24 ч | K1 K2 | ?; факт — §6 |
| врезка; Р-2 | без доступа 403 `ACCESS_NOT_GRANTED`, pid не создаётся | K4 | ? |
| §14.13; R327 | нет tg_user_id → 403, участник — только через бота | — | против Р-2, Р-12, SEAM-1 → правка §5 |
| §14.13; R328 | rate-limit 60/мин на pid, 10/мин на `/auth` | K5 | ?; если ключ tg_user_id (STATE) → кД |
| §14.1; §14.13 | `client_op_id` у записей Mini App | K7 | ? |
| §14.13; R339 | IndexedDB-кэш 24 ч, очередь записей с retry | K6 | ?; пункта PLAN нет → ШТАБу |
| §14.17; R380 | IndexedDB чистится при закрытии | K6 | против врезки (очередь хранится), тело не правлено → кД |
| §14.1–14.3 | 6 append-only журналов (measurements_log, tz_change_log …) | K8 | ? → Р-16, п.22, п.23, п.33 |
| §14.7; R345 | экспорт: `/export`, `POST …/export/request` | K12 | ? → п.23 |
| §14.8–14.10 | publish_epoch, stage_survey, dynamics_alert | K8 | ?; пункта PLAN нет → ШТАБу |
| §14.11 | ТЗ IANA, история, «со следующего дня» | K8 | ? → п.33 |
| §14.13; R372 | CSP `default-src 'self'`, без unsafe-eval | K14 | ? (+ AD-07) |
| §14.14 | S3 SSE-KMS, cross-region, снимок у другого провайдера | — | против Р-10, Р-11 → кД |

## 2. 10/10-01-state-catalogue.md
| § | требование | код | исход |
|---|---|---|---|
| §1.2 | одна ось lifecycle_phase: pre_road, active, pending_erasure, erased | K9 | ?; DIVISION Б10 «FSM 6 состояний», STATE «D-11 (FSM И2, 6А)» — канон ≠ канон → Н3 |
| §1.2; §1.6 | дорога — с первой оплаты; оплата атомарно меняет флаг, видимость, фазу | — | против Р-1, Р-2 → кД |
| §1.3 | модификаторы — множество; effective — чистый resolver по лестнице | K10 | ? |
| §1.3 pause_user | флаг на старте паузы, заявки — Б2 | K10 | ? (паузы ✅ п.20) |
| §1.3 pause_shadow | теневая пауза 7.7: фаза C, нет вердикта, догнал контент | K10 | ? → п.6, п.21 |
| §1.3 ban_mod | бан с reason, снимает только Автор | K10 | ? → п.16, п.18 |
| §1.3–1.4 freeze_unpaid | неоплата; «спящий» 4–10 дн, «архив» 10+; в in_scope — только оплатой | K9 K10 | ?; неоплаты в продукте нет (Р-1, Р-4) → кД; sleeping в Р-20 — состояние → Н3 |
| §1.5 | content_frontier_reached → pause_shadow; graduate_flag | K10 | ?; пункта PLAN нет → ШТАБу |

## 3. 10/10-02-transition-matrix.md
| § | требование | код | исход |
|---|---|---|---|
| pre_road (Р46) | в active: 18+ → legal → оплата | K4 | против Р-1, Р-2 (first-launch: 18+ → C0, C1 → pid; доступ вместо оплаты) → кД |
| Р48, Р42, Р45 | возврат оплаты; отмена удаления оплатой | — | неприменимо: Р-1, Р-4 → кД |
| pending_erasure | cooling-off 7 дн по умолчанию (editable), юр. срок, снимок флагов | K12 | ? → п.22 (там 14 дн) → вопрос 1 |
| priority; resolver | ban_mod > block_lives > freeze_unpaid > pause_shadow > pause_user > normal; запрещённая пара → явная ошибка | K10 | ? |
| legality_matrix | запрет [pause_user, freeze_unpaid], [pause_user, block_lives] | K10 K11 | ? |
| block_lives.exit | restart_paid или revive_by_author «с откатом позиции» | K11 | ?; Р-20: revive — min(3, 1 + возврат §2.6), об откате молчит |
| restart_paid | одна транзакция: −block_lives, начало текущего Этапа, 3 жизни, сброс квоты пауз | K11 | ?; текст ок с Р-20 |
| events | at-least-once, dedup по event_id, порядок в рамках pid | K9 | ? |

## 4. build/DIVISION.md
| § | требование | код | исход |
|---|---|---|---|
| Bot | меню-кнопка: setChatMenuButton из WEBAPP_URL | K13 | ? |
| Backend | «Обработчик Telegram Webhook» | K13 | против решения Автора (STATE: long polling; AGENT-BRIEF §2) → кД |
| Б3 Bot | «Утренний старт-пуш» | — | против НП2 (STATE 24.10: пуша в 04:00 нет) → кД |
| Б9 Mini App | экран «Настройки уведомлений» | — | против Р-6 → кД |
| Б2 Bot | reply `/life +N`, `/pause_grant` | — | Р-20: `/pause_grant`, `/revert` — Панель → п.18 |
| Б4; бот «приоритетно» п.5 | заглушка вне Mini App | K13 | ? (В1=А, #433) |
| Б10 | «FSM 6 состояний»; reply-кнопка «Открыть Mini App» | K9 K13 | 6 ≠ 4 фазы 10-01 → Н3; кнопка ? |
| Б14 Mini App | IndexedDB, очередь, client_op_id, тихая переавторизация | K6 K7 | ? |
| Б15, Б16; Backend | «Открыть материал»; `/refund`; export-worker | K12 | по PLAN не сделано → п.15, п.14; ? → п.23 |
| навигация (SHTAB-DEBTS §3, окно 26.11) | «Главная / Меню / Помощь» — DIVISION молчит | K15 | ?; R-2026-11-26 вне списка → Н2 (Р-19: «Помощь» только в «Меню»; t5n-1c: запуск — «Главная») |

## 5. D-9 остаток — правки DOCS architecture/14-data-durability.md
Основание: DECISIONS Р-2, Р-12; R-2026-11-29 — по врезке 14-data (файл решения не читал, Н5). 14 — блок, не normative → правка тела. Код — PLAN п.24; сам код ? (K1–K4).
Найди дословно; отступ — как у найденного. Метка К-6: [Автор против канона → DECISIONS Р-2, Р-12; R-2026-11-29].
9.1 §14.13 · найди: «Auth: `POST /miniapp/auth` валидирует Telegram `initData`» · замени на: «Auth: `POST /miniapp/v1/auth` валидирует Telegram `initData` (только заголовок `X-Telegram-Init-Data`)»
9.2 §14.13 · найди: «проверяет `auth_date` TTL 5м (write) / 60м (read) — анти-replay;» · замени на: «проверяет `auth_date` TTL 60 мин — анти-replay (R-2026-11-29);»
9.3 §14.13 · найди: «несуществующий `tg_user_id` → 403 (участник создаётся только через bot-онбординг).» · замени на: «участник создаётся только в Mini App, `POST /miniapp/v1/onboarding/first-launch` (SEAM-1); без доступа — 403 `ACCESS_NOT_GRANTED`, pid не создаётся (Р-2); до first-launch — `session_jwt` с `typ=pre_participant` (R-2026-11-29).»
9.4 invariants · найди: «INV-B14-INITDATA-TTL: "auth_date ≤5м на write, ≤60м на read"» · замени на: «INV-B14-INITDATA-TTL: "auth_date ≤60м на POST /miniapp/v1/auth (R-2026-11-29)"»
9.5 decisions · найди: «R325: "auth_date TTL: 5м (write), 60м (read); авто-refresh через Telegram.WebApp.ready()"» · замени на: «R325: "auth_date TTL 60м на POST /miniapp/v1/auth; продление — врезка R-2026-11-29"»
9.6 decisions · найди: «R327: "tg_user_id→pid маппинг в Б1; несуществующий → 403; авто-создание участника через Mini App запрещено"» · замени на: «R327: "отменён (course-bot Р-2, Р-12; SEAM-1): участник создаётся в Mini App first-launch; без доступа — 403 ACCESS_NOT_GRANTED; до first-launch — session_jwt typ=pre_participant (R-2026-11-29)"». Есть ли AD-12 в OVERRIDES.yaml — не проверено (Н1).
9.7 contracts_in.miniapp_auth · найди: «payload: {initData (raw), client_op_id}» · замени на: «payload: {}  # initData — только заголовок X-Telegram-Init-Data (R-2026-11-29)»
9.8 там же · найди: «returns: {session_jwt, pid, role, photo_consent, helper_perms, api_version}» · замени на: «returns: {session_jwt, expires_in, api_version}  # pid не отдаётся»
9.9 security · найди: «auth_date_ttl: {write: 300, read: 3600}» · замени на: «auth_date_ttl: {auth: 3600}  # R-2026-11-29»
9.10 security · найди: «session_jwt: {alg: HS256, ttl: 3600, claims: [sub, role, photo_consent, helper_perms, exp, iat]}» · замени на: «session_jwt: {alg: HS256, ttl: 3600, header: [kid], claims: [sub, typ, auth_time, exp, iat]}  # R-2026-11-29»
Врезку R-2026-11-29 в шапке не трогать: в теле остаются продление (§6) и R380.

## 6. Продление session_jwt — только факт (PLAN §5 п.24; вопрос не задаётся)
- Врезка 14: `POST /miniapp/v1/auth/refresh` по живому JWT, без initData; за 5 мин до конца, при возврате, перед важной записью при остатке < 60 с; потолок 24 ч от первого входа.
- Тело ≈:104 (§14.17 «Silent re-auth JWT»): refresh каждые 45 мин и за 5 мин до `exp`; R370, R371.
- Тело ≈:473 (contracts `auth_refresh`): payload {initData} «свежая», returns {session_jwt, exp}.
- DECISIONS: «R-2026-11-29.md (JWT: продление session_jwt, потолок 24 ч; уточняет Р-12)». STATE «Открытые решения» и AGENT-BRIEF §9 ведут продление как открытое → расхождение процессных файлов, ШТАБу.
- Код продления — ? (K1, K6).

## 7. Метки блока Git Bash (git grep -n, main)
K1 `"/auth|auth/refresh` — apps · K2 `-w pre_participant|auth_time|kid` — apps/api/app · K3 `MAX_AGE|TTL|_SECONDS|JWT` — apps/api/app/config.py · K4 `ACCESS_NOT_GRANTED|AGE_GATE_UNDERAGE` — apps/api/app · K5 `tg_user_id|pid|LIMIT|per_min` — apps/api/app/rate_limit.py · K6 `-i session_jwt|auth/refresh|indexeddb` — apps/miniapp · K7 `X-Client-Op-Id|client_op_id` — apps/miniapp · K8 весь apps/api/tests/expected_tables.txt · K9 `lifecycle_phase|pre_road|pending_erasure|sleeping` — apps/api/app · K10 `ban_mod|freeze_unpaid|pause_shadow|block_lives|in_scope|content_frontier|graduate` — apps · K11 `restart_paid|revive` — apps/api/app, apps/bot · K12 `cooling_off|pending_erasure|export_request|/export` — apps · K13 `set_chat_menu_button|MenuButtonWebApp|start_polling|set_webhook|delete_webhook` — apps/bot · K14 `default-src` — apps/miniapp, infra · K15 `Помощь|Меню|Главная` — apps/miniapp.

## 8. Вопросы Автору
1. Окно отмены удаления данных (cooling-off): 7 или 14 дней?
Канон: проверено 10-02 pending_erasure.timers — противоречит: «cooling_off_window: {editable: true, default_days: 7}»; PLAN §5 п.22: «cooling-off 14 дней (решение Автора 07.11)»; в DECISIONS записи нет (К-7).
А — 14 дней, ШТАБ сразу пишет Р-решение в DECISIONS. Плюс: решено до п.22. Минус: файл DECISIONS почти полон (8,0 КБ из 8 192 Б).
Б — решить в исследовании п.22: канон разрешает менять значение (editable). Плюс: DECISIONS не трогаем. Минус: вопрос откладывается.
Мнение: Б.

## 9. Надо дочитать (решает ШТАБ)
Н1 architecture/OVERRIDES.yaml — есть ли AD-12 под R327 (п.9.6).
Н2 docs/decisions/R-2026-11-26.md — навигация против DIVISION.
Н3 normative/I2-wave-b.md — 6 состояний FSM (DIVISION, D-11) против 4 фаз 10-01; sleeping (Р-20).
Н4 docs/DEFECTS-FOUND.md, абзац D-9 «Целиком в ARCHIVE» — остаток взят из старта ШТАБа.
Н5 docs/decisions/R-2026-11-29.md — дословная сверка §5 (сейчас — по врезке 14).

## 10. Прочитано (КБ — из старта; сверх списка — нет)
- DESIGNER.md 21,5 — исследование ≤15 КБ. PACK.md 12,6 — метка конца есть. STATE.md 18,3 — бот long polling; НП2; продление «открыто». AGENT-BRIEF.md 17,1 — §2 webhook не ставится.
- DECISIONS.md 8,0 — Р-1, Р-2, Р-6, Р-10, Р-12, Р-20; R-2026-11-29. CANON-CHECK.md 5,0 — К-4, К-6.
- 14-data .0 17,1 — врезки Р-3/Р-5 и R-2026-11-29; .1 19,5 — §14.13 TTL 5м/60м, 403 «через бота»; §14.17 refresh 45 мин; .2 19,5 — R325, R327, INV-B14-INITDATA-TTL, miniapp_auth, security; .3 0,6 — auth_refresh {initData}.
- 10-01 19,6 — 4 фазы, 6 флагов, вход в active — оплатой. 10-02 15,1 — 18+/legal/оплата; cooling-off 7 дн; restart_paid. DIVISION 12,2 — Webhook, утренний пуш, настройки уведомлений, FSM 6.
- По необходимости: PLAN.md 13,6 — п.24 session_jwt ✅, п.22 cooling-off 14 дн; docs-cycle-3.md 13,0 — Б14 и R327 там не проверены.
