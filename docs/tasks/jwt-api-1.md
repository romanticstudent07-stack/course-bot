# jwt-api-1 — session_jwt в api (PLAN §5 п.24, Р-12, R-2026-11-29)
id: jwt-api-1 · заголовок PR: «jwt-api-1: session_jwt в api — POST /auth, /auth/refresh, переходный режим» · ветка: feat/jwt-api-1 · режим: Р1 (Агент Opus 5.5, КОД) · миграций нет.
Зависит от: DOCS-PR по разделу 15 и sync в course-bot (до промпта); раздел 16 закрыт ШТАБом до промпта. Mini App — отдельная карточка, не трогать.
Правило К — docs/process/CANON-CHECK.md. Сначала прочитай docs/decisions/DECISIONS.md целиком, затем docs/decisions/R-2026-11-29.md (дальше R-29). Метки К-6 — у каждого решения.

## 1. Цель
api выдаёт session_jwt: POST /miniapp/v1/auth (initData не старше 60 мин → токен) и POST /miniapp/v1/auth/refresh (живой токен → новый, потолок 24 ч). Все маршруты /miniapp/v1 принимают Authorization: Bearer, на переходный период — и initData (флаг). Токен pre_participant не открывает маршруты участника. Rate-limit по pid или tg_user_id, отдельные окна для /auth и /auth/refresh.

## 2. Решения Автора и ШТАБа
- Р-12 (DECISIONS): «initData TTL 24 ч до прода; к проду session_jwt 60 мин (Б14).» [Автор против канона → DECISIONS Р-12]
- R-29 §1: «Вход: POST /auth — initData (raw) → session_jwt. initData на входе принимается 60 мин от auth_date»; «session_jwt: HS256, живёт 60 мин»; «Продление — только по живому (не истёкшему) session_jwt → новый session_jwt.»; «Потолок сессии — 24 ч от первого входа; время входа переносится в каждый новый session_jwt»; «Истёкший session_jwt не продлевается.» [Автор, канон проверен 14-data:236, :341]
- R-29 §1 (вариант В): «POST /auth выдаёт session_jwt «до участника» — вместо pid в нём tg_user_id из проверенной initData и признак вида токена.»; «Проверки доступа (Р-2) — как сейчас, на каждом запросе.» [Автор, канон молчит]
- R-29 §3: п.3 «JWT не отзывается и новой проверки доступа не вводит»; п.6 «kid и два ключа на время смены; алгоритм жёстко HS256 (не принимать «alg: none» и другие); токены не писать ни в какие логи»; п.9 «сначала api принимает и initData, и JWT»; п.10 «/auth — 10/мин (R328)»; п.12 «PyJWT с закреплённой версией; пересборка образа api»; п.14 «R344 — в ту же задачу»; п.15 «вид токена проверяется на каждом маршруте». [Автор, канон проверен 14-data]
- Р-2: «Существующих участников гейт не трогает.» [Автор против канона → DECISIONS Р-2]
- [ШТАБ-тех] Ш-1 (б): токен с pid после first-launch — через /auth/refresh (сервер ищет участника по tg_user_id, auth_time переносится). Ш-2: pre_participant на маршруте участника → 403 AUTH_PARTICIPANT_REQUIRED. Ш-4: tombstone → 404 PARTICIPANT_NOT_FOUND как сейчас, refresh выдаёт pre_participant. Ш-5: initData в /auth — заголовок X-Telegram-Init-Data, тот же валидатор, без тела и client_op_id.
- [ШТАБ-тех] Ш-9: ключ /auth — tg_user_id из проверенной initData, 401 раньше 429, окно 10/мин. Ш-16: exp = min(iat + 3600, auth_time + 86400). Ш-18: /auth и /auth/refresh — отдельный роутер без общих зависимостей. Ш-20: есть Bearer — проверяется только он; нет обоих → TG_INIT_MISSING при включённом флаге, иначе AUTH_TOKEN_MISSING.
- [ШТАБ-тех] Ш-21: ключи и окна — 6.7, INCR+EXPIRE одной командой. Ш-22: api_version = "v1", заголовков версий нет. Ш-23: TTL day_report не менять. Ш-26: /auth и /auth/refresh не создают строку tg_user_registry. Ш-31: переходный режим обязателен.

## 3. Выдержки архитектуры (Агент канон не читает)
- 14-data-durability.md:273 «R344: "utility-проверка initData.user.id vs query_id origin; логирование несоответствий в security-audit"».
- 14-data-durability.md:279 R346 «X-MiniApp-Client-Version + X-Server-API-Version» — перекрыт R-29 §2 для этого перехода; заголовки версий не в задаче (Ш-22).
- seam-patch-1 (по jwt-2c §7): «любой путь создания строки tg_user_registry с реальным pid вне обработчика первого запуска Mini App блокирует релиз».
- miniapp-api-contract.yaml:33 «TTL auth_date: 24 ч (стандарт), 1 ч (для чувствительных: /erasure, /refund).»; :118 «- TelegramInitData: []» (по jwt-2b §1). Новые схемы и пути — jwt-2b §2 с заменами раздела 15.
- I4-wave-d.md:623–632 R370_R371_silent_reauth — клиент, в api не реализуется; правка — раздел 15 В5.

## 4. ЧТО ПРОЧИТАТЬ (КБ; «нк» — размер не проверен)
apps/api/main.py 6,5 · app/telegram_init_data.py 9,8 · app/rate_limit.py 6,5 · app/config.py 6,1 · app/security_events.py 1,8 · app/participants.py нк · tests/conftest.py 7,9 · requirements.txt 1,3.
Роутеры — только места сигнатур (номера 6.4) и импорт: routers/onboarding.py 22,7 · consents.py 5,9 · support.py 10,9 · checkup.py, day.py, me.py, onboarding_form.py, pause.py — нк. Задетые тесты (раздел 9) ≈ 80 КБ. Чтение Агента ≈ 160 КБ + нк.

## 5. Файлы
Создать: apps/api/app/session_auth.py · apps/api/app/routers/auth.py · apps/api/tests/test_session_auth.py · apps/api/tests/test_auth_routes.py.
Изменить: apps/api/app/config.py · app/telegram_init_data.py · app/rate_limit.py · apps/api/main.py · apps/api/requirements.txt · 9 роутеров (6.4) · tests/conftest.py · задетые тесты (раздел 9) · .env.example и compose api (пути — раздел 16 п.4). Удалить: нет.

## 6. Контракт и поведение
6.1 config.py — блок «# --- session_jwt (R-2026-11-29) ---» после init_data_future_skew_seconds:
    session_jwt_secret: SecretStr = SecretStr("")        # пусто или короче 32 байт → 503 SERVICE_MISCONFIGURED, ERROR в лог
    session_jwt_kid: str = "k1"
    session_jwt_secret_prev: SecretStr = SecretStr("")   # смена ключа: старый ключ, только проверка
    session_jwt_kid_prev: str = ""
    session_jwt_ttl_seconds: int = Field(3600, ge=60)
    session_max_age_seconds: int = Field(86400, ge=3600)
    session_jwt_leeway_seconds: int = Field(30, ge=0)
    auth_init_data_max_age_seconds: int = Field(3600, ge=1)
    auth_rate_limit_per_minute: int = Field(10, ge=1)
    auth_refresh_rate_limit_per_minute: int = Field(60, ge=1)
    init_data_fallback_enabled: bool = True              # выключение входа по initData — переменной, без пересборки
init_data_max_age_seconds (24 ч) остаётся для переходного режима. .env.example: SESSION_JWT_SECRET= (пусто) и SESSION_JWT_KID=k1; compose api — проброс тех же переменных (раздел 16 п.4).
6.2 Токен. Заголовок {alg: HS256, typ: JWT, kid}. Claims: sub (str), typ (participant | pre_participant), auth_time, iat, exp (int, unix). participant: sub = str(pid); pre_participant: sub = str(tg_user_id). exp = min(iat + ttl, auth_time + session_max_age) (Ш-16). Подпись: jwt.encode(payload, secret, algorithm="HS256", headers={"kid": kid}).
Проверка: kid из jwt.get_unverified_header → ключ (kid → secret, kid_prev → secret_prev, иначе 401 AUTH_TOKEN_INVALID); jwt.decode(algorithms=["HS256"], leeway, options require [sub, typ, auth_time, iat, exp]); ExpiredSignatureError → 401 AUTH_TOKEN_EXPIRED; другая ошибка PyJWT, чужой typ, sub не по формату, exp > auth_time + session_max_age + leeway → 401 AUTH_TOKEN_INVALID.
6.3 session_auth.py: AuthContext (frozen dataclass): kind: Literal["participant", "pre_participant", "init_data"], tg_user_id: int, pid: uuid.UUID | None, auth_time: int | None. tg_user_id — как у InitDataContext: обработчики берут ctx.tg_user_id без других правок.
require_auth(Authorization Header, X-Telegram-Init-Data Header, settings, session): (1) есть Authorization → проверяется только он (Ш-20): не «Bearer <token>» → 401 AUTH_TOKEN_INVALID; секрет не годится → 503; проверка 6.2; participant → SELECT tg_user_id FROM tg_user_registry WHERE pid = :pid (любая строка, в том числе tombstoned: дальше роутер как сейчас даёт 404 — Ш-4); строки нет → 401 AUTH_TOKEN_INVALID; БД недоступна → 503 SERVICE_UNAVAILABLE. (2) нет Authorization и init_data_fallback_enabled → await require_init_data(x_telegram_init_data, settings) (24 ч, коды прежние) → kind init_data. (3) иначе → 401 AUTH_TOKEN_MISSING. Ошибки — HTTPException detail {code, message}, как telegram_init_data._error.
require_participant(ctx = Depends(require_auth)): kind pre_participant → 403 AUTH_PARTICIPANT_REQUIRED (до БД); participant и init_data проходят.
6.4 Маршруты (номера — Git Bash Автора @b2695a2). В сигнатуре заменить Depends(require_init_data) и тип InitDataContext; имя параметра не менять:
- require_auth (4): onboarding.py:316 GET status, :356 POST first-launch; onboarding_form.py:337 GET form/config; consents.py:138 GET consents.
- require_participant (16): onboarding_form.py:353 GET form, :386 POST form; day.py:821 GET current, :856 POST test-enter, :905 PUT marks, :942 POST report/submit; pause.py:684, :695, :730, :754; checkup.py:300, :315, :348; me.py:264, :272; support.py:242.
- texts.py:82, :102 — без правки (только роутер). main.py:78 → dependencies=[Depends(require_auth), Depends(rate_limit)]; app.include_router(auth.router) отдельно, без зависимостей miniapp_v1 (Ш-18), рядом с :106. Докстринги main.py и роутеров: «initData» → «вход: session_jwt или initData (переходный период)».
Обработчик берёт из контекста что-то кроме tg_user_id (user, auth_date, query_id) → стоп, вопрос ШТАБу.
6.5 POST /miniapp/v1/auth (routers/auth.py, prefix "/miniapp/v1/auth", путь ""). Тела нет. Порядок: секрет → 503; initData из X-Telegram-Init-Data тем же валидатором с max_age = auth_init_data_max_age_seconds (вынести из require_init_data функцию verify_init_data(raw, settings, *, max_age_seconds) с теми же кодами и логами; require_init_data зовёт её с init_data_max_age_seconds) → 401 TG_INIT_MISSING / TG_INIT_INVALID; rate-limit rl:auth (6.7) → 429; find_active_participant(session, tg_user_id) → participant (sub = pid) или pre_participant; БД → 503. auth_time = iat = now (get_clock). Только чтение, без commit.
Ответ 200 {session_jwt, expires_in = exp − now, api_version: "v1"}, заголовок Cache-Control: no-store. 401 раньше 429 (Ш-9). Доступ (Р-2) здесь не проверяется.
6.6 POST /miniapp/v1/auth/refresh. Тела нет; X-Telegram-Init-Data не читается. Порядок: секрет → 503; нет Authorization → 401 AUTH_TOKEN_MISSING; проверка 6.2 (истёк → AUTH_TOKEN_EXPIRED); tg_user_id: pre — из sub, participant — по pid (6.3, нет строки → AUTH_TOKEN_INVALID); rate-limit rl:refresh → 429; find_active_participant(tg_user_id) → новый typ и sub (Ш-1, Ш-4); auth_time — из старого; new_exp = min(now + ttl, auth_time + max_age); new_exp равен auth_time + max_age и не позже exp старого → 401 AUTH_SESSION_EXPIRED. Ответ как в 6.5. Старый токен не отзывается.
6.7 Rate-limit. rate_limit зависит от require_auth; ключ: participant → rl:miniapp:p:{pid}:{min}; pre_participant и init_data → rl:miniapp:t:{tg_user_id}:{min}; лимит rate_limit_per_minute. /auth → rl:auth:{tg_user_id}:{min}, auth_rate_limit_per_minute; /auth/refresh → rl:refresh:p:{pid}:{min} или rl:refresh:t:{tg_user_id}:{min}, auth_refresh_rate_limit_per_minute. Одна общая функция окна (429 RATE_LIMITED + Retry-After, fail-open — как сейчас).
RedisCounter.incr — одной командой (мелочь STATE): pipeline(transaction=True): INCR key; EXPIRE key ttl NX; execute. Redis 7 и redis-py 5.3.1 поддерживают EXPIRE NX — не проверено, Агент сверяет фейком и selftest. Протокол Counter не меняется.
6.8 R344 — НЕ делать в этом промпте: что сверять с query_id и куда писать (record_security_event требует pid; CHECK event_type в 0022 не проверен) — раздел 16 п.3. Место — POST /auth после проверки initData.
6.9 Логи: токен, заголовок Authorization, initData — никогда; на отказ — только причина (missing, invalid, expired, kid, typ); /auth и /auth/refresh — «auth: typ=<typ>» без pid и sub.
6.10 PyJWT==2.10.1 в requirements.txt (не проверено, Агент сверяет установкой; есть новее без известных уязвимостей — берёт её и пишет в PR). Согласие Автора — R-29 §3 п.12.

## 7. БД
Миграции нет. Только чтение tg_user_registry (pid → tg_user_id; find_active_participant). /auth и /auth/refresh ничего не пишут (Ш-26). expected_tables.txt не меняется.

## 8. Тесты (новые; БД — только CI)
test_session_auth.py: T1 alg none, HS512, чужой ключ, неизвестный kid, испорченная подпись → 401 AUTH_TOKEN_INVALID; T2 ключ kid_prev принимается; T3 истёкший (фейк-часы, за leeway) → AUTH_TOKEN_EXPIRED; T4 Bearer + битая initData → проверяется только Bearer; нет обоих: флаг вкл → TG_INIT_MISSING, выкл → AUTH_TOKEN_MISSING; только initData при выключенном флаге → AUTH_TOKEN_MISSING.
T5 pre_participant на GET /miniapp/v1/me/card → 403 AUTH_PARTICIPANT_REQUIRED (R-29 §3 п.15; без БД); T6 ключи rate-limit p: и t: (фейк Counter); T7 RedisCounter — один execute pipeline (фейк клиента); T8 токена и Authorization нет в caplog; T9 таблица маршрутов: каждый /miniapp/v1 (кроме /auth, /auth/refresh) под require_auth, 16 маршрутов 6.4 — под require_participant; T10 пустой или короткий секрет → 503 на Bearer, путь initData работает.
test_auth_routes.py: T11 /auth: initData 61 мин → 401 TG_INIT_INVALID; нет заголовка → TG_INIT_MISSING; 11-й вызов в минуту → 429; битая initData при исчерпанном счётчике → 401, счётчик не растёт (Ш-9). T12 (БД) /auth без участника → pre_participant, sub = tg_user_id; с участником → participant, sub = pid; expires_in 3600, api_version v1, Cache-Control no-store, alg HS256 и kid.
T13 (БД) refresh: pre → после first-launch → participant, auth_time тот же (Ш-1); exp по Ш-16 у потолка; AUTH_SESSION_EXPIRED; токен с pid на first-launch → 201 тот же pid (§3 п.15). T14 (БД) tombstoned pid: GET /day/current → 404 PARTICIPANT_NOT_FOUND, refresh → pre_participant (Ш-4). T15 (БД) /auth и /auth/refresh не меняют count_registry_rows (Ш-26).
Цели: bash tools/check.sh api (в sandbox — тесты без БД); T12–T15 — только CI.

## 9. Задетые тесты (правило «Т»; флаг по умолчанию вкл. — тесты с initData проходят как есть)
- conftest.py: добавить TEST_JWT_SECRET (тестовая строка не короче 32 байт) и TEST_JWT_KID = "test-k1"; в api_client и db_api_client — Settings(..., session_jwt_secret=TEST_JWT_SECRET, session_jwt_kid=TEST_JWT_KID); помощники make_session_jwt(sub, typ, *, auth_time, iat, exp, kid, secret, alg) и bearer(token) → {"Authorization": f"Bearer {token}"}.
- test_rate_limit.py: формат ключа window_key и зависимость rate_limit (ctx — AuthContext); строки — раздел 16 п.5.
- test_consents.py, test_day_reflection.py, test_day_report_submit.py, test_day_writers.py, test_onboarding_status.py: dependency_overrides[require_init_data] → dependency_overrides[require_auth], возврат AuthContext(kind="init_data", tg_user_id=<тот же>, pid=None, auth_time=None); ключ rl:miniapp:{id} → формат t:. Строки — раздел 16 п.5.
- Общий список: тесты, сверяющие все маршруты /miniapp/v1 или 401 TG_INIT_MISSING на каждом (новый /auth/refresh даёт AUTH_TOKEN_MISSING) — раздел 16 п.6. Упал тест вне списка → стоп, «тест X вне списка» в ИТОГ.

## 10. Живые проверки (выкат позже, PLAN §4; миграции нет — бэкап не нужен)
До выката: в .env сервера SESSION_JWT_SECRET (openssl rand -hex 32) и SESSION_JWT_KID=k1; пересборка образа api (PyJWT). После выката, ожидание 401 у каждой:
    curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8080/miniapp/v1/auth
    curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8080/miniapp/v1/auth/refresh
    curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8080/miniapp/v1/onboarding/status
Mini App на initData работает как раньше (переходный режим); в логах api нет «Bearer» и «eyJ».

## 11. Запреты
AGENT-BRIEF §3 целиком. Плюс: токен, Authorization, initData — ни в какие логи; только HS256; /auth и /auth/refresh не пишут в БД и не создают участника; логику first-launch, status и гейта Р-2 не менять; новой проверки доступа не вводить (Ш-3); TTL day_report не трогать (Ш-23); заголовки версий не вводить (Ш-22); R344 не делать (6.8); texts.py, apps/miniapp/**, миграции не трогать; тесты вне раздела 9 не чинить.

## 12. Критерии готовности
6.1–6.7, 6.9, 6.10 сделаны; T1–T15 есть; bash tools/check.sh api зелёный в sandbox; 20 сигнатур по 6.4; main.py — require_auth и отдельный роутер auth; токена нет в логах тестов; ИТОГ с таблицей тестов и файлами, прочитанными вне раздела 4.

## 13. Оценка
Часы Автора ≈ 1–1,5 (DOCS-PR, sync, промпт). Кредиты Opus 5.5 ≈ 1 300–1 950. Основание: ядро (модуль, 2 эндпоинта, config, rate_limit, main, 2 файла тестов) — как pause-api-a2 (752) и a4 (851), без идемпотентности: 800–1 100; 20 сигнатур в 9 роутерах (day.py, pause.py большие, размеры нк): +150–250; задетые тесты 6 файлов × 60–100 (DESIGNER «Размеры»): +360–600. Остаток 7 228 (STATE 29.11). Риск ×1,5 (урок c1), если раздел 16 не закрыт до промпта.

## 14. РЕВЬЮЕР: да (initData, rate-limit B-1).

## 15. Канон и решения
(а) Использует: R-29 §1–§3; 14-data :236, :273, :279, :294, :341, :436, :472–475; контракт :25–33, :77, :96–99, :111–112, :117–118, :121–123, :129, :162–163, :184, :370, :402, :555 и «401» маршрутов участника; stack :25, :35, :41, :42, :66; checklist :30, :84; screens :66; I4-wave-d :623–632, :988; OVERRIDES AD-04 (:226–235); seam-patch-1.
(б) Противоречат R-29 и DECISIONS: всё из (а), кроме I4 :988, AD-04, seam-patch-1 (совпадают). Сверх JWT: контракт :77 и :162–163 против Р-2 (Ш-11); путей day/marks, day/test-enter, support/question нет (Ш-10, Ш-24).
(в) Правки DOCS (пути architecture/…; маленький PR и sync до промпта):
В1 контракт — черновики jwt-2b §1 (колонка «черновик»), в том числе :77 и :162–163 (Ш-11) и «403» после «401» маршрутов участника; кроме :10, :105–106, :160 (Ш-1 б — правки нет), :556 (Ш-12). Вставки jwt-2b §2.1–2.4 дословно, с заменами:
З1 §2.2 · найди «description: "Значение — Ш-6"» · замени «description: "Константа v1 (Ш-22)"».
З2 §2.3 · найди «typ и sub нового токена — по Ш-1 (переход pre_participant → participant после first-launch).» · замени «typ и sub нового токена: сервер заново ищет активного участника по tg_user_id (из sub или по pid старого токена); есть — typ=participant, sub=pid; нет, в том числе tombstoned, — typ=pre_participant, sub=tg_user_id (Ш-1, Ш-4).»
З3 §2.3 · найди «Потолок достигнут (новый exp не позже exp старого) → 401 AUTH_SESSION_EXPIRED.» · замени «Потолок: новый exp равен auth_time + 86400 и не позже exp старого → 401 AUTH_SESSION_EXPIRED.»
З4 §2.4 · найди «Вход пройден, доступа нет (R-2026-11-29 §3 п.3, п.8, п.15), формат Error; без продления токена:» · замени «Вход пройден, вид токена не подходит (R-2026-11-29 §3 п.15), формат Error; доступ (Р-2) — как сейчас, отдельного 403 JWT не вводит (Ш-3):»; строку «ACCESS_REVOKED — доступ участника отозван (условие — Ш-3).» удалить.
З5 §2.4 · найди «AUTH_PARTICIPANT_REQUIRED — токен typ=pre_participant на маршруте участника (Ш-2);» · замени «AUTH_PARTICIPANT_REQUIRED — токен typ=pre_participant на маршруте участника; клиент делает один POST /miniapp/v1/auth/refresh и повтор (Ш-2).»
З6 §2.4 · найди «AUTH_TOKEN_INVALID — подпись, alg, kid, typ или формат не годятся;» · замени «AUTH_TOKEN_INVALID — подпись, alg, kid, typ или формат не годятся, или pid токена нет в tg_user_registry;»
В2 контракт · после пути /miniapp/v1/day/report/submit вставить day/marks и day/test-enter — черновик jwt-2c §6; в summary test-enter «(day.py:942)» заменить на «(day.py:856)» (Git Bash); тело и прочие коды — раздел 16 п.7. Перед строкой «/miniapp/v1/texts/{key}:» (:533) вставить:
    /miniapp/v1/support/question:
      post:
        summary: "Вопрос в поддержку (Р-19; support.py:242); только typ=participant; заголовок X-Client-Op-Id"
        responses:
          "401": { $ref: "#/components/responses/Unauthorized" }
          "403": { $ref: "#/components/responses/Forbidden" }
          "404": { description: "PARTICIPANT_NOT_FOUND" }
          "409": { description: "RECONSENT_REQUIRED — C0 или C1 не действуют" }
В3 stack, checklist, screens :66 — черновики jwt-2b §4 дословно; в черновике stack :66 «(кроме `AUTH_PARTICIPANT_REQUIRED` — Ш-2)» → «(кроме `AUTH_PARTICIPANT_REQUIRED`: один `POST /miniapp/v1/auth/refresh` и повтор — Ш-2)»; stack :64 и screens :67 не правятся (Ш-3).
В4 14-data — врезка W1 и правки :72, :246 из jwt-2b (Ш-14); :294 по Ш-5 (initData в POST /auth — только заголовок X-Telegram-Init-Data, тот же валидатор, без client_op_id). Тексты в окне не получены — раздел 16 п.1–2; без них В4 в DOCS-PR не идёт.
В5 normative/I4-wave-d.md · после шапки — врезка jwt-2c §7 дословно. OVERRIDES.yaml (путь как у AD-04) · после последней строки записи AD-04 вставить (формат AD-04, Ш-25):
    # ---------- AD-05 — продление session_jwt в клиенте (R370/R371) ----------
    - id: AD-05
      source: "docs/decisions/R-2026-11-29.md §1, §2; research jwt-2c §7"
      path: I4.mini_app_client.R370_R371_silent_reauth
      old_value: "periodic every 45min; pre_expiry 5min before token exp; pre_action before finalize/upload/export; on_401_from_reauth: reconnect prompt"
      canonical:
        periodic: "нет"
        pre_expiry: "за 5 мин до exp по expires_in и при возврате в приложение"
        pre_action: "остаток < 60 с → сначала продление; перед отчётом, рефлексией, паузой"
        on_401_from_reauth: "POST /miniapp/v1/auth (initData не старше 60 мин) и один повтор; иначе экран «Откройте приложение заново»"
        keeps: "never_silent_fail; RISK-L-18"
(г) R344, R346 — правок канона нет (R346 перекрыт R-29 §2; R344 — раздел 16 п.3).

## 16. Надо дочитать (до промпта; приносит ШТАБ)
1. jwt-2b.md — хвост после §8 «Ш-3» до конца: врезка W1, черновики 14-data :72, :246 (у ПРОЕКТИРОВЩИКА не открылся).
2. 14-data-durability.md :290–:298 — точный текст :294 (Ш-5).
3. R344: 14-data :268–:278 и миграция 0022 security_events (столбцы, NULL у pid, CHECK event_type).
4. Пути .env.example и compose-файла с блоком environment сервиса api.
5. Строки в 6 тест-файлах раздела 9: grep -n "require_init_data\|window_key\|rate_limit\|rl:miniapp".
6. grep -rn "app.routes\|TG_INIT_MISSING" apps/api/tests — тесты общего списка.
7. day.py :856–:960 — тело и коды POST test-enter, PUT marks (для В2).
8. grep -n "init_data\.\|ctx\." apps/api/app/routers/*.py — что ещё берут из InitDataContext (6.4).
9. participants.py — сигнатура find_active_participant (по onboarding.py: (pid, short_no) или None).
