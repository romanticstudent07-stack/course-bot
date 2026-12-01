# jwt-api-1 — session_jwt в api (PLAN §5 п.24, Р-12, R-2026-11-29)
id: jwt-api-1 · PR: «jwt-api-1: session_jwt в api — POST /auth, /auth/refresh, переходный режим» · ветка: feat/jwt-api-1 · режим Р1 (Агент Opus 5.5, КОД) · миграций нет.
До промпта: DOCS-PR раздела 15 (в) смержен и синхронизирован в course-bot. До мержа PR Агента: Р0 Автора (раздел 16). R344 — jwt-api-2 (Ш-34). Mini App — отдельная карточка, не трогать.
Правило К — docs/process/CANON-CHECK.md. Сначала docs/decisions/DECISIONS.md целиком, затем docs/decisions/R-2026-11-29.md (дальше R-29). Метки К-6 — у каждого решения.

## 1. Цель
api выдаёт session_jwt: POST /miniapp/v1/auth (initData не старше 60 мин → токен) и POST /miniapp/v1/auth/refresh (живой токен → новый, потолок 24 ч). Все маршруты /miniapp/v1 принимают Authorization: Bearer, на переходный период — и initData (флаг). Токен pre_participant не открывает маршруты участника. Rate-limit по pid или tg_user_id; у /auth и /auth/refresh свои окна.

## 2. Решения Автора и ШТАБа
- Р-12 (DECISIONS): «initData TTL 24 ч до прода; к проду session_jwt 60 мин (Б14).» [Автор против канона → DECISIONS Р-12]
- R-29 §1: «Вход: POST /auth — initData (raw) → session_jwt. initData на входе принимается 60 мин от auth_date»; «session_jwt: HS256, живёт 60 мин»; «Продление — только по живому (не истёкшему) session_jwt → новый session_jwt.»; «Потолок сессии — 24 ч от первого входа; время входа переносится в каждый новый session_jwt»; «Истёкший session_jwt не продлевается.» [Автор, канон проверен 14-data:236, :341]
- R-29 §1 (вариант В): «POST /auth выдаёт session_jwt «до участника» — вместо pid в нём tg_user_id из проверенной initData и признак вида токена.»; «Проверки доступа (Р-2) — как сейчас, на каждом запросе.» [Автор, канон молчит]
- R-29 §3: п.3 «JWT не отзывается и новой проверки доступа не вводит»; п.6 «kid и два ключа на время смены; алгоритм жёстко HS256 (не принимать «alg: none» и другие); токены не писать ни в какие логи»; п.9 «сначала api принимает и initData, и JWT»; п.10 «/auth — 10/мин (R328)»; п.12 «PyJWT с закреплённой версией; пересборка образа api»; п.15 «вид токена проверяется на каждом маршруте». [Автор, канон проверен 14-data]
- Р-2: «Существующих участников гейт не трогает.» [Автор против канона → DECISIONS Р-2]
- [ШТАБ-тех] Ш-1 (б): токен с pid после first-launch — через /auth/refresh (поиск участника по tg_user_id, auth_time переносится). Ш-2: pre_participant на маршруте участника → 403 AUTH_PARTICIPANT_REQUIRED. Ш-4: tombstone → 404 PARTICIPANT_NOT_FOUND как сейчас, refresh выдаёт pre_participant. Ш-5: initData в /auth — заголовок X-Telegram-Init-Data, тот же валидатор, без тела и client_op_id.
- [ШТАБ-тех] Ш-9: ключ /auth — tg_user_id из проверенной initData, 401 раньше 429, окно 10/мин. Ш-16: exp = min(iat + 3600, auth_time + 86400). Ш-18: /auth и /auth/refresh — отдельный роутер без общих зависимостей. Ш-20: есть Bearer — проверяется только он; нет обоих → TG_INIT_MISSING при включённом флаге, иначе AUTH_TOKEN_MISSING.
- [ШТАБ-тех] Ш-21: ключи и окна — 6.7, INCR+EXPIRE одной командой. Ш-22: api_version = "v1", заголовков версий нет. Ш-23: TTL day_report не менять. Ш-26: /auth и /auth/refresh не создают строку tg_user_registry. Ш-31: переходный режим обязателен. Ш-35: не делить. Ш-37, Ш-40: 6.6, 6.3.

## 3. Выдержки архитектуры (Агент канон не читает)
- 14-data:279 R346 «X-MiniApp-Client-Version + X-Server-API-Version» — перекрыт R-29 §2 для этого перехода (Ш-22). seam-patch-1 (по jwt-2c §7): «любой путь создания строки tg_user_registry с реальным pid вне обработчика первого запуска Mini App блокирует релиз».
- Контракт :33 «TTL auth_date: 24 ч (стандарт), 1 ч (для чувствительных: /erasure, /refund).»; новые схемы и пути — раздел 15 (в). I4-wave-d :623–632 R370_R371_silent_reauth — клиент, в api не реализуется.

## 4. ЧТО ПРОЧИТАТЬ (КБ; «нк» — не мерено)
Целиком: apps/api/main.py 6,5 · app/telegram_init_data.py 9,8 · app/rate_limit.py 6,5 · app/config.py 6,1 · app/participants.py 4,7 · tests/conftest.py 7,9 · requirements.txt 1,3 · tests/test_rate_limit.py 9,1 · tests/test_day_writers.py 9,0 · tests/test_telegram_init_data.py 14,7 (≈ 76 КБ).
Местами — импорт и строки 6.4, не целиком: routers/checkup.py 14,3 · day.py 42,8 · me.py 10,6 · onboarding.py 22,7 · onboarding_form.py 16,1 · pause.py 31,5 · consents.py 5,9 · support.py 10,9.

## 5. Файлы (21)
Создать: apps/api/app/session_auth.py · app/routers/auth.py · tests/test_session_auth.py · tests/test_auth_routes.py.
Изменить: app/config.py · app/telegram_init_data.py · app/rate_limit.py · main.py · requirements.txt · 8 роутеров (6.4) · tests/conftest.py · 3 задетых теста (раздел 9). Удалить: нет. Не трогать: .env.example, infra/** (Р0 Автора, раздел 16), texts.py.

## 6. Контракт и поведение
6.1 config.py — блок «# --- session_jwt (R-2026-11-29) ---» после init_data_future_skew_seconds:
    session_jwt_secret: SecretStr = SecretStr("")        # пусто или короче 32 байт → 503 SERVICE_MISCONFIGURED, ERROR в лог
    session_jwt_kid: str = "k1"
    session_jwt_secret_prev: SecretStr = SecretStr("")   # смена ключа: старый ключ, только проверка
    session_jwt_kid_prev: str = ""
    session_jwt_ttl_seconds: int = Field(default=3600, ge=60)
    session_max_age_seconds: int = Field(default=86400, ge=3600)
    session_jwt_leeway_seconds: int = Field(default=30, ge=0)
    auth_init_data_max_age_seconds: int = Field(default=3600, ge=1)
    auth_rate_limit_per_minute: int = Field(default=10, ge=1)
    auth_refresh_rate_limit_per_minute: int = Field(default=60, ge=1)
    init_data_fallback_enabled: bool = True              # выключение входа по initData — переменной, без пересборки
init_data_max_age_seconds (24 ч) остаётся для переходного режима. В compose — только SESSION_JWT_SECRET и SESSION_JWT_KID (раздел 16); прочие поля — умолчания.
6.2 Токен. Заголовок {alg: HS256, typ: JWT, kid}. Claims: sub (str), typ (participant | pre_participant), auth_time, iat, exp (int, unix). participant: sub = str(pid); pre_participant: sub = str(tg_user_id). exp = min(iat + ttl, auth_time + session_max_age) (Ш-16). Подпись: jwt.encode(payload, secret, algorithm="HS256", headers={"kid": kid}).
Проверка: kid из jwt.get_unverified_header → ключ (kid → secret, kid_prev → secret_prev, иначе 401 AUTH_TOKEN_INVALID); jwt.decode(algorithms=["HS256"], leeway, options require [sub, typ, auth_time, iat, exp]); ExpiredSignatureError → 401 AUTH_TOKEN_EXPIRED; другая ошибка PyJWT, чужой typ, sub не по формату, exp > auth_time + session_max_age + leeway → 401 AUTH_TOKEN_INVALID.
6.3 session_auth.py: AuthContext (frozen dataclass): kind: Literal["participant", "pre_participant", "init_data"], tg_user_id: int, pid: uuid.UUID | None, auth_time: int | None. Поле tg_user_id — как у InitDataContext: обработчики не меняются.
require_auth(Authorization, X-Telegram-Init-Data, settings, сессия БД — та же зависимость, что у роутеров): (1) есть Authorization → проверяется только он (Ш-20): не «Bearer <token>» → 401 AUTH_TOKEN_INVALID; секрет не годится → 503; проверка 6.2; participant → SELECT tg_user_id FROM tg_user_registry WHERE pid = :pid (столбцы — как в participants.py; любая строка, в том числе tombstoned, — дальше роутер даёт 404 как сейчас, Ш-4, Ш-40); строки нет → 401 AUTH_TOKEN_INVALID; БД недоступна → 503 SERVICE_UNAVAILABLE. (2) нет Authorization и init_data_fallback_enabled → await require_init_data(...) (24 ч, коды прежние) → kind init_data. (3) иначе → 401 AUTH_TOKEN_MISSING. К БД — только для typ=participant: тесты без БД на initData и pre не трогают БД. Ошибки — HTTPException detail {code, message}, как telegram_init_data._error.
require_participant(ctx = Depends(require_auth)): pre_participant → 403 AUTH_PARTICIPANT_REQUIRED (до БД); participant и init_data проходят.
6.4 Маршруты (Git Bash @b2695a2, «декоратор/сигнатура»). В сигнатуре Depends(require_init_data) → новая зависимость, аннотация InitDataContext → AuthContext, имя параметра не менять:
- require_auth (4): onboarding.py :316/:327 GET status, :356/:375 POST first-launch (параметр init_data); onboarding_form.py :337/:346 GET form/config; consents.py :138/:147 GET consents.
- require_participant (16): onboarding_form.py :353/:362, :386/:400; day.py :821/:832, :856/:869, :905/:919, :942/:963; pause.py :684/:686, :695/:712, :730/:743, :754/:767; checkup.py :300/:308, :315/:324, :348/:362; me.py :264/:266, :272/:274; support.py :242/:258.
- Импорт «InitDataContext, require_init_data» → «from app.session_auth import AuthContext, require_auth | require_participant»: checkup :68, consents :43, day :151, me :44, onboarding :125, onboarding_form :67, pause :95, support :59.
- texts.py :82, :102 — без правки. main.py:78 → dependencies=[Depends(require_auth), Depends(rate_limit)]; app.include_router(auth.router) рядом с :106, без зависимостей miniapp_v1 (Ш-18). Докстринги main.py и роутеров: «initData» → «вход: session_jwt или initData (переходный период)».
Роутеры берут из контекста только tg_user_id (Git Bash: 41 × ctx.tg_user_id, 2 × init_data.tg_user_id). Нашёл другой атрибут → стоп, вопрос ШТАБу.
6.5 POST /miniapp/v1/auth (routers/auth.py, APIRouter(prefix="/miniapp/v1/auth"), пути "" и "/refresh"). Тела нет. Порядок: initData из X-Telegram-Init-Data — verify_init_data(raw, settings, *, max_age_seconds=auth_init_data_max_age_seconds), вынести из require_init_data с теми же кодами (503 BOT_TOKEN, 401 TG_INIT_MISSING / TG_INIT_INVALID) и логами; require_init_data зовёт её с init_data_max_age_seconds → секрет 6.1 → 503 → rate-limit rl:auth (6.7) → 429 → find_active_participant(session, tg_user_id) (participants.py:50: (pid, short_no) | None) → participant (sub = pid) или pre_participant; БД → 503 SERVICE_UNAVAILABLE. auth_time = iat = now (get_clock). Только чтение, без commit. 401 раньше 503 по секрету и раньше 429 (Ш-9).
Ответ 200 {session_jwt, expires_in = exp − now, api_version: "v1"}, заголовок Cache-Control: no-store. Доступ (Р-2) здесь не проверяется.
6.6 POST /miniapp/v1/auth/refresh. Тела нет; X-Telegram-Init-Data не читается. Порядок: нет Authorization → 401 AUTH_TOKEN_MISSING; не «Bearer <token>» → 401 AUTH_TOKEN_INVALID; секрет → 503; проверка 6.2 (истёк → AUTH_TOKEN_EXPIRED); tg_user_id: pre — из sub, participant — по pid (6.3; нет строки → AUTH_TOKEN_INVALID); rate-limit rl:refresh → 429; find_active_participant → новый typ и sub (Ш-1, Ш-4); auth_time — из старого; new_exp = min(now + ttl, auth_time + max_age); new_exp == auth_time + max_age и new_exp ≤ exp старого → 401 AUTH_SESSION_EXPIRED (Ш-37). Ответ как в 6.5; старый токен не отзывается.
6.7 Rate-limit. rate_limit зависит от require_auth; ключ: participant → rl:miniapp:p:{pid}:{min}; pre_participant и init_data → rl:miniapp:t:{tg_user_id}:{min}; лимит rate_limit_per_minute. /auth → rl:auth:{tg_user_id}:{min}, auth_rate_limit_per_minute; /auth/refresh → rl:refresh:p:{pid}:{min} или rl:refresh:t:{tg_user_id}:{min}, auth_refresh_rate_limit_per_minute. Одна общая функция окна (429 RATE_LIMITED + Retry-After, fail-open — как сейчас); форма функций — на усмотрение Агента, ключи — ровно эти.
RedisCounter.incr — одной командой: pipeline(transaction=True): INCR key; EXPIRE key ttl NX; execute. Протокол Counter не меняется. EXPIRE NX требует Redis ≥ 7: infra/docker-compose.dev.yml:77 «image: redis:7-alpine» — поддерживается (Ш-42); selftest (раздел 10) остаётся.
6.8 R344 — jwt-api-2.
6.9 Логи: токен, заголовок Authorization, initData — никогда; на отказ — только причина (missing, invalid, expired, kid, typ); /auth и /auth/refresh — «auth: typ=<typ>» без pid и sub.
6.10 PyJWT==2.10.1 в requirements.txt (не проверено, Агент сверяет установкой; есть новее без известных уязвимостей — берёт её и пишет в PR). Основание — R-29 §3 п.12.
## 7. БД
Миграции нет. Только чтение tg_user_registry (pid → tg_user_id; find_active_participant). /auth и /auth/refresh ничего не пишут (Ш-26). expected_tables.txt не меняется.
## 8. Тесты (новые; с БД — только CI)
test_session_auth.py: T1 alg none, HS512, чужой ключ, неизвестный kid, испорченная подпись → 401 AUTH_TOKEN_INVALID; T2 ключ kid_prev принимается; T3 истёкший (фейк-часы, за leeway) → AUTH_TOKEN_EXPIRED; T4 Bearer + битая initData → проверяется только Bearer; нет обоих: флаг вкл → TG_INIT_MISSING, выкл → AUTH_TOKEN_MISSING; только initData при выключенном флаге → AUTH_TOKEN_MISSING.
T5 pre_participant на GET /miniapp/v1/me/card → 403 AUTH_PARTICIPANT_REQUIRED (R-29 §3 п.15; без БД); T6 ключи rate-limit p: и t: (фейк Counter); T7 RedisCounter — один execute pipeline с EXPIRE NX; T8 токена и Authorization нет в caplog; T9 таблица маршрутов: каждый /miniapp/v1, кроме /auth и /auth/refresh, под require_auth, 16 маршрутов 6.4 — под require_participant; T10 пустой или короткий секрет: Bearer → 503, /auth с валидной initData → 503, путь initData работает.
test_auth_routes.py: T11 /auth: initData старше 61 мин → 401 TG_INIT_INVALID; нет заголовка → TG_INIT_MISSING (и при пустом секрете); 11-й вызов в минуту → 429; битая initData при исчерпанном счётчике → 401, счётчик не растёт (Ш-9). T12 (БД) без участника → pre_participant, sub = tg_user_id; с участником → participant, sub = pid; expires_in 3600, api_version v1, Cache-Control no-store, alg HS256 и kid.
T13 (БД) refresh: pre → после first-launch → participant, auth_time тот же (Ш-1); exp у потолка по Ш-16; AUTH_SESSION_EXPIRED; токен с pid на first-launch → 201 тот же pid (§3 п.15). T14 (БД) tombstoned pid: GET /day/current → 404 PARTICIPANT_NOT_FOUND, refresh → pre_participant (Ш-4). T15 (БД) /auth и /auth/refresh не меняют count_registry_rows (Ш-26).
Цели: bash tools/check.sh api (в sandbox — тесты без БД); T12–T15 — только CI.
## 9. Задетые тесты (правило «Т»; флаг по умолчанию вкл — тесты с initData проходят как есть)
- conftest.py (общий помощник): TEST_JWT_SECRET (тестовая строка не короче 32 байт), TEST_JWT_KID = "test-k1"; в api_client и db_api_client — Settings(..., session_jwt_secret=TEST_JWT_SECRET, session_jwt_kid=TEST_JWT_KID); помощники make_session_jwt(sub, typ, *, auth_time, iat, exp, kid, secret, alg) и bearer(token) → {"Authorization": f"Bearer {token}"}.
- test_rate_limit.py: :135 и :160 ключ → f"rl:miniapp:t:{USER_A}:…"; если тест передаёт InitDataContext в rate_limit напрямую → AuthContext(kind="init_data", …); FakeRedis — pipeline(transaction=True) с incr, expire(nx=True), execute; :226–231 test_redis_counter_expire_only_on_first_incr — тот же смысл под NX (ключ "rl:miniapp:1:1" — произвольная строка, не меняется; fake.expires == [("rl:miniapp:1:1", 120)]). :184, :218–224 — без правки.
- test_day_writers.py: :35 импорт → «from app.session_auth import AuthContext, require_auth»; :245 dependency_overrides[require_init_data] → dependency_overrides[require_auth], возврат AuthContext(kind="init_data", tg_user_id=<тот же>, pid=None, auth_time=None). Почему require_auth, а не require_participant: FastAPI подменяет зависимость по объекту функции, а require_auth стоит в роутере main.py, внутри require_participant и внутри rate_limit — одна подмена закрывает все три, как сейчас require_init_data; kind init_data проходит require_participant. :248 (override rate_limit) — без правки.
- test_telegram_init_data.py :350–366 test_every_miniapp_v1_route_requires_init_data: исключить /miniapp/v1/auth/refresh из перебора и отдельно проверить для него 401 AUTH_TOKEN_MISSING; /miniapp/v1/auth остаётся в переборе (TG_INIT_MISSING, 6.5).
- test_telegram_init_data.py :370–373 test_openapi_has_only_expected_public_routes — без правки: публичные = пути не с «/miniapp/v1/». :376–400 test_router_level_dependency_protects_route_without_own_depends (build_miniapp_v1_router, БД не подменена; без заголовков → 401 TG_INIT_MISSING, с initData → 200) — должен пройти без правки; упал из-за БД в require_auth → правь require_auth (БД только в ветке participant), не тест.
- Без правки при флаге вкл: test_consents, test_day_reflection, test_day_report_submit, test_onboarding_status, test_support_db, test_api, test_day_current, test_errors, test_first_launch, test_pause_api, test_texts, прочие строки test_telegram_init_data. Упал тест вне списка → стоп, «тест X вне списка» в ИТОГ.
## 10. Живые проверки (выкат позже, PLAN §4; миграции нет — бэкап не нужен)
До выката: Р0 Автора (раздел 16) смержен; в .env сервера SESSION_JWT_SECRET (openssl rand -hex 32) и SESSION_JWT_KID=k1; пересборка образа api (PyJWT). После выката — у каждой команды ожидаем 401:
    curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8080/miniapp/v1/auth
    curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8080/miniapp/v1/auth/refresh
    curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8080/miniapp/v1/onboarding/status
В контейнере api: python -m app.rate_limit selftest → «OK» (проверяет EXPIRE NX на настоящем Redis; FAIL → стоп, вопрос ШТАБу). Mini App на initData работает как раньше; в логах api нет «Bearer» и «eyJ».
## 11. Запреты
AGENT-BRIEF §3 целиком. Плюс: токен, Authorization, initData — ни в какие логи; только HS256; /auth и /auth/refresh не пишут в БД и не создают участника; логику first-launch, status и гейта Р-2 не менять; новой проверки доступа не вводить (Ш-3); TTL day_report не трогать (Ш-23); заголовков версий не вводить (Ш-22); R344 не делать; .env.example, infra/**, texts.py, apps/miniapp/**, миграции не трогать; тесты вне раздела 9 не чинить.
## 12. Критерии готовности
6.1–6.7, 6.9, 6.10 сделаны; T1–T15 есть; bash tools/check.sh api зелёный в sandbox; 20 сигнатур по 6.4; main.py — require_auth и отдельный роутер auth; токена нет в логах тестов; ИТОГ с таблицей тестов и файлами, прочитанными вне раздела 4.
## 13. Оценка
Часы Автора ≈ 1–1,5 (DOCS-PR, sync, Р0, промпт). Кредиты Opus 5.5 ≈ 1 130–1 650; стоп 2 475 (1,5 × верх); остаток 6 994 (29.11). Основание: ядро (модуль, 2 эндпоинта, config, rate_limit, main, conftest, 2 файла тестов) — как pause-api-a2 (752) и a4 (851), без идемпотентности: 800–1 100; 20 сигнатур в 8 роутерах (day 42,8, pause 31,5 — местами): +150–250; задетые тесты 3 файла × 60–100 (DESIGNER «Размеры»): +180–300.
## 14. РЕВЬЮЕР: да (initData, rate-limit B-1).
## 15. Канон и решения
(а) Использует: R-29 §1–§3; 14-data :18, :72, :236, :246, :294–297, :341; контракт :25–33, :77, :96–99, :111–112, :117–118, :121–123, :129, :162–163, :184, :370, :402, :533, :555 и «401» маршрутов участника; stack :25, :35, :41, :42, :66; checklist :30, :84; screens :66; I4-wave-d :623–632, :988; OVERRIDES AD-04 (:226–235); seam-patch-1.
(б) Противоречат R-29 и DECISIONS: всё из (а), кроме I4 :988, AD-04, seam-patch-1 (совпадают). Сверх JWT: контракт :77 и :162–163 против Р-2 (Ш-11); путей day/marks, day/test-enter, support/question нет (Ш-10, Ш-24). R346 перекрыт R-29 §2; R344 (14-data:272) — jwt-api-2.
(в) Правки DOCS (пути architecture/…; маленький PR и sync до промпта):
В1 контракт — черновики jwt-2b §1 (колонка «черновик»), в том числе :77 и :162–163 (Ш-11) и «403» после «401» маршрутов участника; кроме :10, :105–106, :160 (Ш-1 б — правки нет) и :556 (Ш-12). Вставки jwt-2b §2.1–2.4 дословно, с заменами:
З1 §2.2 · найди «description: "Значение — Ш-6"» · замени «description: "Константа v1 (Ш-22)"».
З2 §2.3 · найди «typ и sub нового токена — по Ш-1 (переход pre_participant → participant после first-launch).» · замени «typ и sub нового токена: сервер заново ищет активного участника по tg_user_id (из sub или по pid старого токена); есть — typ=participant, sub=pid; нет, в том числе tombstoned, — typ=pre_participant, sub=tg_user_id (Ш-1, Ш-4).»
З3 §2.3 · найди «Потолок достигнут (новый exp не позже exp старого) → 401 AUTH_SESSION_EXPIRED.» · замени «Потолок: новый exp равен auth_time + 86400 и не позже exp старого → 401 AUTH_SESSION_EXPIRED.»
З4 §2.4 · найди «Вход пройден, доступа нет (R-2026-11-29 §3 п.3, п.8, п.15), формат Error; без продления токена:» · замени «Вход пройден, вид токена не подходит (R-2026-11-29 §3 п.15), формат Error; доступ (Р-2) — как сейчас, отдельного 403 JWT не вводит (Ш-3):»; строку «ACCESS_REVOKED — доступ участника отозван (условие — Ш-3).» удалить.
З5 §2.4 · найди «AUTH_PARTICIPANT_REQUIRED — токен typ=pre_participant на маршруте участника (Ш-2);» · замени «AUTH_PARTICIPANT_REQUIRED — токен typ=pre_participant на маршруте участника; клиент делает один POST /miniapp/v1/auth/refresh и повтор (Ш-2).»
З6 §2.4 · найди «AUTH_TOKEN_INVALID — подпись, alg, kid, typ или формат не годятся;» · замени «AUTH_TOKEN_INVALID — подпись, alg, kid, typ или формат не годятся, или pid токена нет в tg_user_registry;»
В2 контракт · после пути /miniapp/v1/day/report/submit — два пути ниже (коды — day.py:856–940, Git Bash; поля схем — по коду, не выдумывать); перед «/miniapp/v1/texts/{key}:» (:533) — support/question:
    /miniapp/v1/day/test-enter:
      post:
        summary: "Тестовый вход в день (day.py:856; флаг DAY_TEST_ENTRY_ENABLED); только typ=participant; тела нет; ответ TestEnterOut — схема по коду (day.py)"
        responses: { "202": { description: "принято" }, "200": { description: "already — позиция уже есть" }, "401": { $ref: "#/components/responses/Unauthorized" }, "403": { $ref: "#/components/responses/Forbidden" }, "404": { description: "NOT_FOUND (флаг выключен) / PARTICIPANT_NOT_FOUND" }, "409": { description: "RECONSENT_REQUIRED / DAY_STATE_SYNCING (Retry-After: 1)" }, "503": { description: "SERVICE_UNAVAILABLE / SERVICE_MISCONFIGURED / DAY_CONTENT_MISSING" } }
    /miniapp/v1/day/marks:
      put:
        summary: "Отметка блока дня (day.py:905); только typ=participant; тело DayMarkIn, ответ DayMarkOut — схемы по коду (day.py); успех 200 (status_code в декораторе day.py:905 не задан)"
        responses: { "401": { $ref: "#/components/responses/Unauthorized" }, "403": { $ref: "#/components/responses/Forbidden" }, "404": { description: "PARTICIPANT_NOT_FOUND" }, "409": { description: "DAY_NOT_STARTED / DAY_NOT_ACTIVE / DAY_CLOSED / DAY_ALREADY_SUBMITTED" }, "200": { description: "отметка сохранена, DayMarkOut" }, "422": { description: "BLOCK_NOT_IN_DAY / невалидное тело" }, "503": { description: "SERVICE_UNAVAILABLE — ошибка БД; DAY_CONTENT_MISSING" } }
    /miniapp/v1/support/question:
      post:
        summary: "Вопрос в поддержку (Р-19; support.py:242); только typ=participant; заголовок X-Client-Op-Id; ответ 201 SupportQuestionOut — схема по коду (support.py:242–252)"
        responses: { "201": { description: "вопрос принят, SupportQuestionOut" }, "401": { $ref: "#/components/responses/Unauthorized" }, "403": { $ref: "#/components/responses/Forbidden" }, "404": { description: "PARTICIPANT_NOT_FOUND" }, "409": { description: "RECONSENT_REQUIRED" }, "422": { description: "VALIDATION_ERROR / SUPPORT_TOPIC_INVALID / SUPPORT_TEXT_INVALID" }, "429": { description: "RATE_LIMITED / SUPPORT_TOO_FREQUENT, заголовок Retry-After" }, "503": { description: "SERVICE_UNAVAILABLE / SERVICE_MISCONFIGURED" } }
В3 stack, checklist, screens :66 — черновики jwt-2b §4 дословно; в черновике stack :66 «(кроме `AUTH_PARTICIPANT_REQUIRED` — Ш-2)» → «(кроме `AUTH_PARTICIPANT_REQUIRED`: один `POST /miniapp/v1/auth/refresh` и повтор — Ш-2)»; stack :64 и screens :67 не правятся (Ш-3).
В4 14-data — :72 и :246: черновики jwt-2b §8 Ш-14 дословно; :294–297 не править (перекрыто W1). Врезка W1 после :18 (jwt-2a §3 дословно + вставка Ш-5 в «Не действуют»):
    > **Уточнено решением Автора R-2026-11-29 (29.11.2026, уточняет Р-12; дополнено #323).** Вход: `POST /miniapp/v1/auth` — initData (TTL 60 мин от `auth_date`) → `session_jwt` HS256, 60 мин; ответ `{session_jwt, expires_in, api_version}`, pid не отдаётся. В заголовке JWT — `kid`; claims — `sub`, `typ`, `auth_time`, `exp`, `iat`. `typ=participant`: `sub` = pid. `typ=pre_participant` (онбординг до first-launch): `sub` = tg_user_id из проверенной initData; маршруты участника такой токен не открывают; после first-launch клиент сразу получает токен с pid. Роль, права, доступ (Р-2) и пауза — из БД на каждом запросе.
    > Продление: `POST /miniapp/v1/auth/refresh` по живому `session_jwt` (Bearer), без initData; ответ тот же, что у входа; за 5 мин до конца и при возврате в приложение; перед важной записью при остатке < 60 с. Истёкший токен не продлевается. Потолок сессии — 24 ч от первого входа (`auth_time` переносится в каждый новый токен), затем новый вход по initData.
    > Переход на `session_jwt` — внутри `/miniapp/v1`, не major (R-2026-11-29 §2, §3 п.9). При закрытии Mini App очищается кэш данных, очередь записей сохраняется; при смене tg_user_id очищается всё.
    > Не действуют: TTL 5 мин на write (INV-B14-INITDATA-TTL, Р325, `auth_date_ttl.write`), «авто-refresh через Telegram.WebApp.ready()» (Р325), refresh каждые 45 мин (Р370, §14.17), claims `role`, `photo_consent`, `helper_perms` (Р326, yaml `session_jwt`), `pid`, `role`, `photo_consent`, `helper_perms` в ответе `miniapp_auth`, payload `{initData}` у `auth_refresh`, «breaking change = major» для перехода на `session_jwt` (Р346), `client_op_id` и тело у `miniapp_auth` (initData — только заголовок `X-Telegram-Init-Data`, Ш-5), очистка очереди записей при закрытии (§14.17, Р380).
    > Полная правка тела по этому решению — отдельным пакетом; до неё действует эта врезка.
В5 normative/I4-wave-d.md · после шапки — врезка jwt-2c §7 дословно. OVERRIDES.yaml (путь как у AD-04) · после последней строки записи AD-04 (:235 «params_hash: …») вставить (формат AD-04, Ш-25):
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
## 16. Р0 Автора (до мержа PR Агента; Агенту .env.example и infra/** запрещены)
infra/docker-compose.dev.yml · найди строку :164 «      INIT_DATA_MAX_AGE_SECONDS: ${INIT_DATA_MAX_AGE_SECONDS:-86400}» · вставь после неё с тем же отступом (6 пробелов):
      SESSION_JWT_SECRET: ${SESSION_JWT_SECRET:-}
      SESSION_JWT_KID: ${SESSION_JWT_KID:-k1}
.env.example (корень) · найди строку :63 «INIT_DATA_MAX_AGE_SECONDS=86400» · вставь после неё:
    SESSION_JWT_SECRET=
    SESSION_JWT_KID=k1
Пустой секрет безопасен: Bearer → 503, вход по initData работает. Прочие поля 6.1 — умолчания в коде.
