# jwt-2a — канон Б14 и R-2026-11-29 (задача JWT, PLAN §5 п.24)
Hash main: bc289d4; З2 по 13143d2 (R-2026-11-29 изменён в #323). Окно ПРОЕКТИРОВЩИК, тип ИССЛЕДОВАНИЕ, окно 1 из 3 (параллельно jwt-2b, jwt-2c — их файлы не читал).
Правило К — docs/process/CANON-CHECK.md. Порядок: DECISIONS.md → R-2026-11-29.md → канон.
Источник 14-data: строки 1–210 — jsdelivr @bc289d4 (обычный режим), строки 200–486 — вывод Git Bash Автора @bc289d4. Перекрытие 200–210 совпадает.
Номера строк 1–199 посчитаны вручную по тексту jsdelivr и сверены с якорями :72, :104, :180 (jwt-1, сверка ШТАБа) — все сошлись. Строки 200–486 — по выводу Git Bash.
Путь в DOCS для правок: architecture/14-data-durability.md (дальше — «14-data»).

## 1. Места из R-2026-11-29 §2 в 14-data (задача 1)
| § 2 | место | цитата канона дословно | совпадает с §2 |
|---|---|---|---|
| п.1 auth_refresh | 14-data:472–475 | «auth_refresh:» / «endpoint: POST /miniapp/v1/auth/refresh» / «payload: {initData}  # свежая» / «returns: {session_jwt, exp}» | да |
| п.2 R370 | 14-data:436 | «R370: "refresh каждые 45м + за 5м до exp; не разлогинивать при неудаче — очередь"» | да |
| п.3 claims | 14-data:341 | «session_jwt: {alg: HS256, ttl: 3600, claims: [sub, role, photo_consent, helper_perms, exp, iat]}» | да; сам R326 стоит на :246 («R326: "session_jwt HS256 TTL 60м; sub=pid, role, photo_consent, helper_perms"»), в §2 он упомянут без номера строки |
| п.4 INITDATA-TTL | 14-data:236 | «INV-B14-INITDATA-TTL: "auth_date ≤5м на write, ≤60м на read"» | да |
| п.5 контракт | build/miniapp-api-contract.yaml:25–26, :118 | не читал (область jwt-2b) | не проверено |
Ссылки §1 тоже сверены: :236 и :340 «auth_date_ttl: {write: 300, read: 3600}» (read = 3600) — да; :341 — да; :386 INV-B14-JWT-NO-DATALOSS — да.

## 2. Таблица мест канона (задачи 2, 3, 5)
Тип: П§n = «перекрыто R-2026-11-29 §n»; С = «совпадает»; М = «канон молчит»; Пр = «противоречие». В столбце «R-2026-11-29» — что говорит решение.
Черновики правок — для окна КАРТОЧКИ, формат «файл · найди · замени». 14-data — блок, не normative: OVERRIDES не нужен. Основной путь — врезка W1 в шапку (как врезка Р-3 на :14–18). Точечные правки тела ниже — на выбор ШТАБа.

| место | цитата канона | R-2026-11-29 | тип | черновик правки |
|---|---|---|---|---|
| 14-data:18 (шапка) | «Полная правка тела блока — отдельным пакетом после сверки; до неё действует эта врезка.» | весь §1–§2 | С (способ правки) | 14-data · вставить после :18 врезку W1 (текст — раздел 3) |
| 14-data:72 §14.13 (путь) | «Auth: `POST /miniapp/auth` валидирует Telegram `initData`» | §1 «POST /auth»; канон :314–315 «base: /miniapp/v1», «auth: POST /auth» | Пр (канон сам себе: :72 против :314–315; техника, К-5) | 14-data · найди «`POST /miniapp/auth`» · замени «`POST /miniapp/v1/auth`» |
| 14-data:72 (TTL) | «проверяет `auth_date` TTL 5м (write) / 60м (read) — анти-replay» | §1: initData на входе 60 мин; §2 п.4 | П§2 (места :72 в §2 нет) | 14-data · найди «проверяет `auth_date` TTL 5м (write) / 60м (read) — анти-replay» · замени «проверяет `auth_date` TTL 60м — анти-replay (initData только на входе; R-2026-11-29)» |
| 14-data:72 (claims) | «выдаёт `session_jwt` HS256 TTL 60м с `sub=pid`, `role`, `photo_consent`, `helper_perms`.» | §2 п.3; §1 продление и потолок | П§2 | 14-data · найди эту цитату · замени «выдаёт `session_jwt` HS256 TTL 60м: `sub=pid`, время входа, `kid`, `exp`, `iat`; роль и права — из БД на каждом запросе; продление — `POST /miniapp/v1/auth/refresh` по живому `session_jwt`, потолок 24 ч от входа (R-2026-11-29).» |
| 14-data:72 (403) | «несуществующий `tg_user_id` → 403 (участник создаётся только через bot-онбординг)» | молчит | перекрыто DECISIONS Р-2, Р-12 (R327 → OVERRIDES), не этим решением | в этой пачке правки нет; связано с В1 |
| 14-data:72 (rate-limit) | «Rate-limit: 60/мин/pid на API, 10/мин на unauth `/auth`.» | §3 п.10 | С | нет |
| 14-data:76 §14.14, :137, :364 | «новые метрики Mini App (`auth_success_rate`, `api_p95_latency`» (:76) | молчит | С | нет |
| 14-data:100 §14.17 | «IndexedDB очищается на закрытие Mini App и при смене `tg_user_id`.» | §1 очередь ждёт; §2: при закрытии очищается кэш, очередь сохраняется | П§1/§2 (R-2026-11-29, #323) | 14-data · найди эту цитату · замени «Кэш данных в IndexedDB очищается на закрытие Mini App; очередь записей при закрытии сохраняется (R-2026-11-29); при смене `tg_user_id` очищается всё.» |
| 14-data:104 §14.17 | «**Silent re-auth JWT.** Refresh каждые 45 минут в фоне и за 5 минут до `exp`; перед критичной write-операцией (finalize survey, upload photo, export) — форс-проверка `exp-now > 60с`. При неудаче refresh — не разлогинивание, а накопление write-очереди в IndexedDB до следующего успешного auth.» | §1; §2 п.2 (там назван только R370 :436) | П§1, §2 (места :104 в §2 нет) | 14-data · найди эту цитату · замени «**Продление session_jwt (R-2026-11-29).** Продление по живому `session_jwt` за 5 минут до `exp` и при возврате в приложение; перед важной записью (отчёт, рефлексия, пауза) — продление, если `exp-now < 60с`. Потолок сессии — 24 ч от первого входа, затем новый вход по initData. При неудаче продления — не разлогинивание, а накопление write-очереди в IndexedDB до успешного продления или нового входа.» |
| 14-data:118 Fail-safe | «Истечение JWT не приводит к потере записи — write-операции накапливаются в локальной очереди до успешного refresh» | §1 | С | по желанию: «до успешного refresh» → «до успешного продления или нового входа» |
| 14-data:140, :188–189, :208, :355 (Б1) | «Реестр `tg_user_id ↔ pid`; feature flag `miniapp_enabled` (pid → cohort → global)» (:140) | молчит | С | нет |
| 14-data:163 X4 | «X4: "Mini App — дополнительный канал; bot-fallback работает всегда; ни одна фича не требует Mini App эксклюзивно"» | молчит | С | нет |
| 14-data:180 | «miniapp_session (session_jwt state, короткоживущее)» | §3 п.3 «JWT не отзывается» | М (что хранить на сервере; техника, К-5) | нет; решает ШТАБ |
| 14-data:181, :429 R367 | «miniapp_client_op_dedup (client_op_id TTL 24ч)»; «R367: "dedup client_op_id 24ч; rejected retention 30 дней"» | §1, §3 п.8: повтор с тем же X-Client-Op-Id | М (очередь может ждать дольше 24 ч; техника, К-5) | нет; решает ШТАБ |
| 14-data:236 | «INV-B14-INITDATA-TTL: "auth_date ≤5м на write, ≤60м на read"» | §2 п.4 | П§2 | 14-data · найди эту цитату · замени «INV-B14-INITDATA-TTL: "auth_date ≤60м на входе (POST /auth); записи идут по session_jwt (R-2026-11-29)"» |
| 14-data:245 R325 | «R325: "auth_date TTL: 5м (write), 60м (read); авто-refresh через Telegram.WebApp.ready()"» | §1: продление только по живому session_jwt; §2 п.4 | П§1, §2 (R325 в §2 нет) | 14-data · найди эту цитату · замени «R325: "auth_date TTL 60м, только на входе; продление — по живому session_jwt (R-2026-11-29)"» |
| 14-data:246 R326 | «R326: "session_jwt HS256 TTL 60м; sub=pid, role, photo_consent, helper_perms"» | §2 п.3 | П§2 | 14-data · найди эту цитату · замени «R326: "session_jwt HS256 TTL 60м; sub=pid, время входа, kid, exp, iat; роль и права — из БД (R-2026-11-29)"» |
| 14-data:247 R327 | «R327: "tg_user_id→pid маппинг в Б1; несуществующий → 403; авто-создание участника через Mini App запрещено"» | молчит | перекрыто DECISIONS Р-12 (→ OVERRIDES SEAM-1), не этим решением | в этой пачке нет |
| 14-data:248 R328 | «R328: "rate-limit: 60/мин/pid на API, 10/мин на unauth /auth; 429 при превышении"» | §3 п.10 | С | нет |
| 14-data:251 R329 | «R329: "API v1 endpoints: /map/summary, /map/layer/{layer}» (список без /auth) | молчит | С | нет |
| 14-data:273 R344 | раздел 4 | §1 «R344 — в задачу реализации»; §3 п.14 | М (смысл неясен; техника, К-5) | нет; раздел 4 |
| 14-data:279 R346 | «R346: "API префикс /miniapp/v{N}/; breaking change = major; v1 ≥6мес после v2; X-MiniApp-Client-Version + X-Server-API-Version"» | §2: переход на session_jwt — внутри /miniapp/v1, не major; §3 п.9 | П§1/§2 (R-2026-11-29, #323) | дописать в W1 строку «Переход на `session_jwt` — внутри `/miniapp/v1`, не major (R-2026-11-29 §2, §3 п.9).» (в W1 раздела 3 уже внесено); тело R346 не трогать |
| 14-data:280 R347 | «R347: "feature_flag miniapp_enabled per pid → cohort → global (Б1); мгновенное выключение; bot-fallback всегда работает"» | молчит | С | нет |
| 14-data:294–297 miniapp_auth | «payload: {initData (raw), client_op_id}»; «returns: {session_jwt, pid, role, photo_consent, helper_perms, api_version}» | §1 (в т.ч. токен «до участника»); §2 п.3; §3 п.2, п.15 | П§1, §2, §3 (места нет в §2) | 14-data · найди «returns: {session_jwt, pid, role, photo_consent, helper_perms, api_version}» · замени «returns: {session_jwt, expires_in, api_version}  # R-2026-11-29; pid не отдаётся; вид токена — claim typ (participant / pre_participant); роль и права — из БД» (решил ШТАБ, К-5) |
| 14-data:298–301 miniapp_api_call | «payload: {session_jwt, ...endpoint-specific}»; «guard: [jwt_valid, rate_limit, feature_flag, visibility_resolver]» | §3 п.3 (БД: участник, доступ, пауза), п.5 (потолок 24 ч) | П§3 (места нет в §2) | 14-data · найди «guard: [jwt_valid, rate_limit, feature_flag, visibility_resolver]» · замени «guard: [jwt_valid, session_cap_24h, participant_access, rate_limit, feature_flag, visibility_resolver]  # R-2026-11-29 §3 п.3, п.5» |
| 14-data:314–315 api_surface | «base: /miniapp/v1»; «auth: POST /auth (initData → session_jwt)» | §1; §2 п.1 (refresh в списке нет) | П§2 (места нет в §2) | 14-data · найди «auth: POST /auth (initData → session_jwt)» · замени «auth: POST /auth (initData → session_jwt); refresh: POST /auth/refresh (Bearer session_jwt → session_jwt)» |
| 14-data:328–330 rate_limits | «/auth: 10 rpm unauth»; «default: 60 rpm per pid» | §3 п.10 | С; про /auth/refresh — М (по умолчанию 60 rpm per pid; ШТАБ-тех) | нет |
| 14-data:339 | «initData_validation: "HMAC-SHA256 с secret_key = HMAC('WebAppData', bot_token)"» | молчит | С | нет |
| 14-data:340 | «auth_date_ttl: {write: 300, read: 3600}» | §1 «:340 read»; §2 п.4 | П§2 (:340 в §2 нет) | 14-data · найди эту цитату · замени «auth_date_ttl: {auth: 3600}  # R-2026-11-29: initData только на входе» |
| 14-data:341 | «session_jwt: {alg: HS256, ttl: 3600, claims: [sub, role, photo_consent, helper_perms, exp, iat]}» | §1 (потолок, токен «до участника»); §2 п.3 | П§1, §2 | 14-data · найди эту цитату · замени «session_jwt: {alg: HS256, header: [kid], ttl: 3600, claims: [sub, typ, auth_time, exp, iat], session_cap: 86400}  # R-2026-11-29; typ=participant: sub=pid; typ=pre_participant: sub=tg_user_id» (kid в заголовке по RFC 7515, auth_time, typ — решил ШТАБ, К-5) |
| 14-data:349 boundaries | «Mini App клиент (auth, API calls)» | молчит | С | нет |
| 14-data:386 | «INV-B14-JWT-NO-DATALOSS:      "истечение JWT не приводит к потере write; локальная очередь до успешного refresh"» | §1 (ссылается на этот инвариант) | П§1 (формулировка: после истечения продления нет, только новый вход) | 14-data · найди «"истечение JWT не приводит к потере write; локальная очередь до успешного refresh"» · замени «"истечение JWT не приводит к потере write; локальная очередь до успешного продления или нового входа по initData"» |
| 14-data:436 R370 | §1 этого файла | §2 п.2 | П§2 | 14-data · найди «R370: "refresh каждые 45м + за 5м до exp; не разлогинивать при неудаче — очередь"» · замени «R370: "продление за 5м до exp и при возврате в приложение; не разлогинивать при неудаче — очередь (R-2026-11-29)"» |
| 14-data:437 R371 | «R371: "перед finalize/upload/export — форс-проверка exp-now>60с"» | §1 «перед важной записью (отчёт, рефлексия, пауза): до конца < 60 с → сначала продление (как R371)» | П§1 (R371 в §2 нет) | 14-data · найди эту цитату · замени «R371: "перед важной записью (отчёт, рефлексия, пауза) — продление, если exp-now<60с (R-2026-11-29)"» |
| 14-data:454 R380 | «R380: "IndexedDB: sensitive ≤24ч; очистка при Telegram.WebApp.close(); очистка при смене tg_user_id"» | §2: при закрытии очищается кэш, очередь сохраняется; при смене tg_user_id — всё | П§1/§2 (R-2026-11-29, #323) | 14-data · найди эту цитату · замени «R380: "IndexedDB: sensitive ≤24ч; при close() очищается кэш, очередь записей сохраняется (R-2026-11-29); при смене tg_user_id очищается всё"» |
| 14-data:472–475 auth_refresh | §1 этого файла | §2 п.1; §1 | П§2 | 14-data · найди «payload: {initData}  # свежая» · замени «payload: {}  # Authorization: Bearer <живой session_jwt>, без initData (R-2026-11-29)»; затем найди «returns: {session_jwt, exp}» · замени «returns: {session_jwt, expires_in, api_version}  # как у POST /auth (решил ШТАБ, К-5)» |

Закрытие строк jwt-1 с «—» (задача 3):
- jwt-1 §2 №1, 14-data:72: цитата jwt-1 «Auth: `POST /miniapp/auth` валидирует Telegram `initData` (HMAC-SHA256 с `secret_key = HMAC("WebAppData", bot_token)`), проверяет `auth_date` TTL 5м (write) / 60м (read) — анти-replay; выдаёт `session_jwt` HS256 TTL 60м с `sub=pid`, `role`, `photo_consent`, `helper_perms`.» совпадает с текстом @bc289d4 буква в букву. Номер строки 72 подтверждён подсчётом. Вывод: сверено.
- jwt-1 §2 №2, 14-data:245–247: R325, R326, R327 совпадают дословно с выводом Git Bash @bc289d4, номера строк 245, 246, 247. Вывод: сверено.
(Строку jwt-1 §3 №3 «DEFECTS-FOUND, строка перед 88» не трогал: это не канон.)

## 3. Врезка W1 (черновик для 14-data, вставить после :18)
> **Уточнено решением Автора R-2026-11-29 (29.11.2026, уточняет Р-12; дополнено #323).** Вход: `POST /miniapp/v1/auth` — initData (TTL 60 мин от `auth_date`) → `session_jwt` HS256, 60 мин; ответ `{session_jwt, expires_in, api_version}`, pid не отдаётся. В заголовке JWT — `kid`; claims — `sub`, `typ`, `auth_time`, `exp`, `iat`. `typ=participant`: `sub` = pid. `typ=pre_participant` (онбординг до first-launch): `sub` = tg_user_id из проверенной initData; маршруты участника такой токен не открывают; после first-launch клиент сразу получает токен с pid. Роль, права, доступ (Р-2) и пауза — из БД на каждом запросе.
> Продление: `POST /miniapp/v1/auth/refresh` по живому `session_jwt` (Bearer), без initData; ответ тот же, что у входа; за 5 мин до конца и при возврате в приложение; перед важной записью при остатке < 60 с. Истёкший токен не продлевается. Потолок сессии — 24 ч от первого входа (`auth_time` переносится в каждый новый токен), затем новый вход по initData.
> Переход на `session_jwt` — внутри `/miniapp/v1`, не major (R-2026-11-29 §2, §3 п.9). При закрытии Mini App очищается кэш данных, очередь записей сохраняется; при смене tg_user_id очищается всё.
> Не действуют: TTL 5 мин на write (INV-B14-INITDATA-TTL, Р325, `auth_date_ttl.write`), «авто-refresh через Telegram.WebApp.ready()» (Р325), refresh каждые 45 мин (Р370, §14.17), claims `role`, `photo_consent`, `helper_perms` (Р326, yaml `session_jwt`), `pid`, `role`, `photo_consent`, `helper_perms` в ответе `miniapp_auth`, payload `{initData}` у `auth_refresh`, «breaking change = major» для перехода на `session_jwt` (Р346), очистка очереди записей при закрытии (§14.17, Р380).
> Полная правка тела по этому решению — отдельным пакетом; до неё действует эта врезка.

## 4. R344 (задача 4)
Цитата канона 14-data:273: «R344: "utility-проверка initData.user.id vs query_id origin; логирование несоответствий в security-audit"».
Что неясно для реализации:
1. query_id — необязательное поле initData; по документации Telegram оно нужно для answerWebAppQuery, то есть есть не при каждом способе запуска. Что делать, если поля нет: пропустить проверку или считать это несоответствием?
2. query_id — непрозрачная строка без user.id внутри. Что такое «query_id origin» и с чем сравнивать user.id — в каноне не определено. Подпись HMAC уже связывает user и query_id в одной initData.
3. Где проверять: по R-2026-11-29 initData приходит только в POST /auth, значит, проверка возможна только там. Канон этого не говорит.
4. Что считать «несоответствием» и что делать дальше: только писать в журнал или отказывать (401/403)?
5. «security-audit» — это таблица security_events (миграция 0022, STATE) или отдельный журнал? Не проверено.
6. 14-data не единственное место: normative/I4-wave-d.md:678 «covers: [R372, R344]» (jwt-1 §2 №4). Содержимое I4 в этом окне не читал.
Тип: «канон молчит» (смысл не определён). Это техника (К-5) — решает ШТАБ, Автору вопрос не задаю. Р-12 и R-2026-11-29 §3 п.14: R344 — в эту же задачу.

## 5. Вопросы Автору
В1. Маршруты до появления pid (онбординг) после выключения initData на каждом запросе.
Канон: проверено 14-data:72 §14.13, :247 R327, :294–297 miniapp_auth — противоречит Р-2 / SEAM-1: «несуществующий `tg_user_id` → 403 (участник создаётся только через bot-онбординг)»; у нас участник создаётся в Mini App (first-launch, tg_user_id только из initData — STATE). Для экранов до pid канон молчит.
R-2026-11-29 §1: «вход по initData на каждом запросе … выключается»; токен несёт pid. У нового пользователя pid ещё нет: экраны onboarding/status, first-launch, consents, texts работают до его появления.
Вопрос: эти маршруты онбординга продолжают проверять initData и после выключения, так? Какой срок initData у них: 24 ч (как сейчас) или 60 мин (как у POST /auth)?
Плюсы 24 ч: длинная анкета и Чек-Ап не обрываются. Минус: окно кражи initData длиннее. Плюс 60 мин: один срок initData во всём продукте. Мнение: 60 мин, при истечении — экран «Откройте приложение заново».
Ответ: решение Автора 29.11, вариант В — POST /auth выдаёт токен «до участника» по tg_user_id (typ=pre_participant), после first-launch клиент сразу получает токен с pid; сроки те же (60 мин, продление, потолок 24 ч), initData только на входе (R-2026-11-29 §1, §3 п.15). Список маршрутов онбординга сверяет jwt-2c.

В2. Очередь записей при закрытии Mini App.
Канон: проверено 14-data:100 §14.17, :454 R380, :386 INV-B14-JWT-NO-DATALOSS — противоречит: «IndexedDB очищается на закрытие Mini App» и «очистка при Telegram.WebApp.close()» против R-2026-11-29 §1 «экран "Откройте приложение заново"; записи ждут в очереди».
Если при закрытии чистить всё, записи пропадут ровно в том случае, ради которого очередь и нужна.
Вопрос: при закрытии приложения очередь записей сохраняется, а чистится только кэш данных (всё — при смене tg_user_id), так? Мнение: да. Как устроена очередь в коде T5-B — не проверено (область jwt-2c).
Ответ: закрыт — R-2026-11-29 §1 и §2: при закрытии чистится кэш, очередь сохраняется; при смене tg_user_id очищается всё.

В3. Переход на session_jwt внутри /miniapp/v1.
Канон: проверено 14-data:279 R346, :314 — противоречит: «breaking change = major; v1 ≥6мес после v2».
R-2026-11-29 §3 п.9 переходит поэтапно внутри работающего API: сначала api принимает и initData, и JWT, потом выключает initData. Для старого клиента это breaking change. По К-7 решение против канона нужно записать в DECISIONS с цитатой.
Вопрос: оставляем переход внутри /miniapp/v1 и записываем это как исключение из R346? Мнение: да. /miniapp/v2 только ради входа — это две версии API параллельно ≥6 месяцев.
Ответ: закрыт — R-2026-11-29 §2 и §3 п.9: переход внутри /miniapp/v1, не major.

## 6. Для ШТАБА (техника, К-5 — Автору не задаю)
- Путь входа: 14-data:72 «/miniapp/auth» против :314–315 «/miniapp/v1» + «/auth». Решил ШТАБ: POST /miniapp/v1/auth (база :314–315); :72 правится по таблице §2.
- Ответ POST /auth: отдавать ли pid; имя поля срока (expires_in) для §3 п.2; нужен ли срок в секундах в ответе refresh. Решил ШТАБ: POST /auth и /auth/refresh отвечают {session_jwt, expires_in, api_version}; pid не отдавать.
- kid: по RFC 7515 это заголовок JWT, а R-2026-11-29 перечисляет его среди содержимого токена. Имя claim «время входа». Решил ШТАБ: kid — в заголовке JWT, не среди claims; время входа — claim auth_time; вид токена — claim typ: participant / pre_participant.
- Rate-limit для /auth/refresh: канон молчит, по умолчанию 60 rpm per pid. Решил ШТАБ: default 60 rpm, per pid; для токена «до участника» — per tg_user_id.
- miniapp_session (:180): при неотзываемом JWT серверное состояние, видимо, не нужно — решить. Решил ШТАБ: серверное состояние не нужно (JWT не отзывается, доступ проверяется по БД).
- Dedup client_op_id 24 ч (:181, :429) и очередь, которая ждёт нового входа дольше 24 ч. Открыто → jwt-2c (и карточки).
- R344 — раздел 4. Открыто → jwt-2c (и карточки).
- Ключ rate-limit сейчас: AGENT-BRIEF §6 (сводка на main 4995a06) — «окно 1 мин на tg_user_id из проверенной initData». Это подтверждает предположение R-2026-11-29 §3 п.10, но код не открыт. Открыто → jwt-2c (сверка по коду).

## 7. Не проверено
- build/miniapp-api-contract.yaml :25–26, :118 (§2 п.5) — область jwt-2b.
- normative/I4-wave-d.md:678 (R344 в И4) — не в списке чтения.
- Код: ключ rate-limit, срок idempotency-ключей, очередь IndexedDB T5-B, заголовки X-MiniApp-Client-Version / X-Server-API-Version — область jwt-2c.
- docs/DEFECTS-FOUND.md, «строка перед 88» (jwt-1 §3 №3) — не открывал: не канон.
- Номера строк 14-data 1–199 посчитаны вручную; сверены по якорям :12–18, :72, :104, :180.
- Наличие query_id при разных способах запуска — только по сниппету документации Telegram (core.telegram.org/bots/webapps), без полного текста.
- Открытый PR chore/sync-architecture (DESIGNER «DOCS-репо») — не проверял, список PR не читал.

## 8. Прочитано
- docs/process/DESIGNER.md — 21 971 Б: ИССЛЕДОВАНИЕ — файл docs/research/<пачка>.md, «Канон и решения»: normative — врезка + OVERRIDES.
- docs/process/PACK.md — 12 747 Б: формат пакета, шаги, ИТОГ; метка конца есть.
- docs/STATE.md — 18 980 Б: initData TTL 24 ч; session_jwt — к проду; миграции до 0022 (security_events).
- AGENT-BRIEF.md — 17 110 Б: rate-limit по tg_user_id; порядок require_init_data → rate_limit (401 раньше 429).
- docs/decisions/DECISIONS.md — 8 091 Б: Р-2 (first-launch, 403 ACCESS_NOT_GRANTED), Р-3, Р-12; ссылка на R-2026-11-29.
- docs/process/CANON-CHECK.md — 4 856 Б: К-2 порядок источников, К-4 фильтр вопросов, К-7 запись в DECISIONS.
- docs/decisions/R-2026-11-29.md — 6 960 Б: вариант Б, потолок 24 ч, §2 — 5 мест канона.
- docs/decisions/R-2026-10-2.md — 12 831 Б: Р-12 — продление решить при внедрении; R344 — в задачу реализации.
- docs/research/jwt-1.md — 11 767 Б: «—» у 14-data:72 и :245–247 — закрыто здесь.
- docs/architecture/14-data-durability.md — 54 930 Б: 1–210 jsdelivr + 200–486 Git Bash = целиком.
- Сверх списка файлов репо: нет. Внешний источник: поиск по core.telegram.org/bots/webapps (query_id — для answerWebAppQuery, необязательное поле).
- З2 @13143d2: docs/process/PACK.md (метка конца есть); docs/decisions/R-2026-11-29.md целиком (#323: вариант В в §1 и §3 п.15; R346, 14-data:100, R380, R327 — в §2).

КОНЕЦ jwt-2a.md
