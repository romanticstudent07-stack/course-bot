# DEFECTS-ARCHIVE.md — закрытые расхождения (архив)

Сюда переносятся записи из `docs/DEFECTS-FOUND.md`, у которых «Ждём решения Автора: нет»
и нет открытых пунктов «Остаётся», а также закрытые части действующих записей.
Тексты — дословно. Новые записи сюда не пишут: они идут в `docs/DEFECTS-FOUND.md`.
Правило А (решение Автора 04.10): решения приняты, «Остаётся» — условия будущих карточек → запись переносится целиком; в `docs/DEFECTS-FOUND.md` на её месте — строка-ссылка.

---

## D-2. CSP: три разные редакции в зеркале

- **Файл архитектуры (зеркало):** `normative/errata-unified.md` (E2 `csp_final`),
  `build/miniapp-frontend-stack.md`, `build/miniapp-api-contract.yaml` (комментарий в конце).
- **Файл реализации:** `apps/miniapp/nginx.conf`.
- **Суть расхождения:** E2 разрешает `script-src 'self' https://telegram.org`
  и `frame-ancestors https://web.telegram.org https://telegram.org`. В build-файлах
  указаны `script-src 'self'`, `connect-src 'self' https://api.telegram.org`
  и `frame-ancestors https://web.telegram.org https://t.me`.
- **Решение агента:** взята редакция E2 (у ERRATA высшее старшинство). Домен
  `{s3-domain-ru}` не подставлен: это плейсхолдер-шлюз, решение Автора.
- **Решение Автора:** выравнивать CSP в DOCS-course-bot, не здесь.
  В `apps/miniapp/nginx.conf` остаётся редакция E2.
- **Зеркало исправлено:** DOCS PR #10 (`build/miniapp-frontend-stack.md`, `build/miniapp-api-contract.yaml`: CSP = E2 `csp_final`), sync PR #51.
- **Ждём решения Автора:** нет.

## D-3. Остатки MinIO и версия Garage в документах

- **Файл архитектуры (зеркало):** `build/build-order.md` (Итерация 0-А: «MinIO», `minio-init`).
- **Файлы вне зеркала:** `.genspark/rules.md` (хосты `minio:9000`),
  `infra/SERVER-IRONCLAD.md` (`dxflrs/garage:v2.1.0`, а в compose и README — `v2.3.0`).
- **Суть расхождения:** MinIO устарел, код использует Garage (`http://garage:3900`).
- **Решение агента:** в коде только Garage.
- **Статус:** вне зеркала исправлено — `.genspark/rules.md` (хосты MinIO → Garage
  `garage:3900` / `127.0.0.1:9000`) и `infra/SERVER-IRONCLAD.md` (`v2.1.0` → `v2.3.0`)
  в PR «docs: dev-вход через Tailscale, --env-file, остатки MinIO».
  MinIO в зеркале (`build/build-order.md`: Итерация 0-А, `minio`, `minio-init`,
  состав `docker-compose.yaml`) — править в DOCS-course-bot.
- **Зеркало исправлено:** DOCS PR #9 (`build/build-order.md`: MinIO → Garage), sync PR #51.
- **Ждём решения Автора:** нет (правка зеркала — в DOCS-course-bot).

## D-4. Кто принимает Telegram webhook

- **Файл архитектуры (зеркало):** `build/DIVISION.md` (backend: «Обработчик Telegram Webhook»).
- **Файлы реализации:** `apps/bot/bot/app.py`, `infra/README.md` (шаг 8: `setWebhook` → `/webhook/telegram`).
- **Суть расхождения:** по DIVISION апдейты принимает backend, но диспетчер
  aiogram живёт в `apps/bot`. Контракт передачи апдейтов api → bot не описан.
- **Решение агента:** в Итерации 0-А бот работает на long polling (входящий порт
  не нужен). Если webhook зарегистрирован, бот его не удаляет, а пишет ошибку в лог.
- **Решено (Автор):** long polling до отдельной итерации webhook. `setWebhook`
  в `infra/README.md` помечен «НЕ выполнять», добавлена команда `deleteWebhook`.
- **Ждём решения Автора:** нет.

## D-8. BotFather: `/setmenubutton`, `/setdomain`, `/newapp` не нужны для Mini App

- **Файл архитектуры (зеркало):** `build/DIVISION.md` (Bot: «Меню-кнопка → открытие
  Mini App (`WebAppInfo`, `/setmenubutton`)»; приоритеты бота, п.1: «Menu Button →
  Mini App URL (`/setmenubutton` в BotFather)»), `build/build-order.md`
  (Итерация 0-А, шаг 2: `/newbot`, `/newapp` «домен привяжется после туннеля»;
  Итерация 0-Б, шаг 2: `/newbot`, `/newapp`, `/setmenubutton https://<s3-domain-ru>/`, `/setdomain`).
- **Файлы реализации:** `apps/bot/bot/app.py` (Menu Button ставится ботом через
  `set_chat_menu_button` из `WEBAPP_URL`), `infra/README.md` (шаги 1 и 8).
- **Суть расхождения:** зеркало описывает настройку Mini App руками в BotFather.
  Факты (проверены Автором на IRONCLAD):
  - Menu Button бот ставит сам при старте из `WEBAPP_URL` — `/setmenubutton` не нужен;
  - `/setdomain` — настройка Telegram Login Widget, к Mini App отношения не имеет;
  - `/newapp` нужен только для прямой ссылки вида `t.me/<бот>/<app>`.
- **Сделано здесь:** `infra/README.md`, шаги 1 и 8, переписаны под эти факты.
- **Предлагаемое решение:** править в DOCS-course-bot (`build/DIVISION.md`,
  `build/build-order.md`): Menu Button — через Bot API из `WEBAPP_URL`;
  `/setdomain` — только для Login Widget; `/newapp` — только для прямой ссылки.
- **Зеркало исправлено:** DOCS PR #9 (`build/DIVISION.md`, `build/build-order.md`), sync PR #51.
- **Ждём решения Автора:** нет.

## D-12. first-launch: `short_no` и ответы вне контракта

- **Файлы архитектуры (зеркало):** `normative/I1-wave-a.md` (`tg_user_id_pid_registry.columns`
  без `short_no`), `06-participant-card.md` §6.3 (`short_number: "#000123"`,
  `assigned_at: registration`), `build/miniapp-api-contract.yaml` (first-launch: 201/401/403).
- **Файлы реализации:** `apps/api/migrations/versions/…0002_tg_user_registry…`,
  `apps/api/app/routers/onboarding.py`, `apps/api/app/participants.py`.
- **Суть расхождения / сделано здесь:**
  1. **`short_no`** есть в контракте (`PidCreated`) и в Б6, но не в колонках И1. Добавлен в
     `tg_user_registry` как `bigint GENERATED ALWAYS AS IDENTITY UNIQUE`, формат ответа
     `#%06d` (после 999999 — больше цифр). **Пропуски номеров возможны** (конфликт/гонка/откат
     расходуют значение последовательности) — допустимо, номер только для показа (решение Автора).
  2. **Повторный вызов** → 201 с тем же телом (как в контракте, решение Автора). После
     tombstone тот же `tg_user_id` получает новый `pid` и новый `short_no` (И1, Р243).
  3. **503 `SERVICE_UNAVAILABLE`** (БД недоступна) — в формате `schemas.Error`, в контракте
     такого ответа нет (решение Автора). Также 503 `SERVICE_MISCONFIGURED`, если
     `SERVER_TIMEZONE` неизвестен (fail closed; для пустого `BOT_TOKEN` — см. D-9 п.3).
  4. **422** (`BIRTH_DATE_IN_FUTURE` и ошибки валидации тела) — в контракте нет.
  5. **«Сегодня» для возраста** — дата в `SERVER_TIMEZONE` (Europe/Moscow), а не
     `tz_at(pid_candidate)` из ADD3: часовой пояс участника на first-launch ещё неизвестен
     (решение Автора).
  6. **Дата рождения не хранится** (решение Автора): проверка только в момент запроса.
- **Предлагаемое решение:** в DOCS-course-bot добавить `short_no` в колонки И1, описать
  в контракте 422/503 и семантику повторного 201.
- **Зеркало исправлено:** DOCS PR #11 (контракт first-launch; И1 — врезка «Уточнено реализацией»; DOCS D-32), sync PR #51.
- **Ждём решения Автора:** нет (решения приняты); правки зеркала — в DOCS-course-bot.

### D-7 (закрытые части) — initData и rate-limit

- **Закрыто PR 1a («Итерация 1a: проверка initData (HMAC + TTL)»):**
  - HMAC-SHA256 по алгоритму Telegram (`secret_key = HMAC("WebAppData", BOT_TOKEN)`,
    `data_check_string` без `hash`, поле `signature` и неизвестные поля остаются),
    сравнение `hmac.compare_digest`; только стандартная библиотека;
  - TTL `auth_date` — `INIT_DATA_MAX_AGE_SECONDS`, по умолчанию 86400; `auth_date`
    дальше `now + 60 с` (`init_data_future_skew_seconds`) — отказ;
  - зависимость `require_init_data` на уровне роутера — на ВСЕХ `/miniapp/v1/**`;
    `/healthz` и `/security/csp-report` — без проверки;
  - ответы: 401 `TG_INIT_MISSING` (нет/пустой заголовок), 401 `TG_INIT_INVALID`
    (всё остальное), 503 `SERVICE_MISCONFIGURED` (пустой `BOT_TOKEN`, fail closed);
    в лог — только причина (`reason`), без initData, hash и токена;
  - dev-обхода проверки нет.
- **Закрыто PR B-1 (#36, «B-1: rate-limit /miniapp/v1 — Redis, 60/мин на tg_user_id, fail-open»):**
  - rate-limit на `/miniapp/v1/**` (Б14 R328, §14.13) — `apps/api/app/rate_limit.py`:
    фиксированное окно 1 мин в Redis (`rl:miniapp:{tg_user_id}:{unix_minute}`, INCR + EXPIRE 120),
    лимит `RATE_LIMIT_PER_MINUTE` (по умолчанию 60); превышение → 429 `RATE_LIMITED` + `Retry-After`;
  - ключ — `tg_user_id` из проверенной initData, а не `pid`, как в R328 (`pid` есть не у всех:
    его создаёт first-launch); unauth без лимита: отдельного `/auth` нет, поэтому «10/мин на unauth
    `/auth`» из §14.13 не применяется — запросы без валидной initData отсекаются 401 раньше
    счётчика и не считаются (решение Автора 5Б);
  - Redis недоступен или `REDIS_URL` пуст → fail-open: запрос проходит, WARNING в лог
    (только имя исключения); nginx-лимит не делается: за туннелем один IP (решение Автора 5Б).
- **Живой 429 проверен 02.10 (закрывает B-1):** лимит временно 1/мин, в логе api
  «rate-limit: 429» = 9, fail-open = 0; через минуту «Повторить» → приложение открылось;
  лимит возвращён (в `.env` `RATE_LIMIT_PER_MINUTE` нет → действует 60 из кода).
### D-10 (закрытые части) — согласия до pid

- **Закрыто для API — PR 1e-1a (#38), решения Автора «1А», «2А», «В1 А»:**
  - порядок: initData → тело → hard-check 18+ без БД (403) → обязательные согласия (422) →
    ОДНА транзакция: тексты согласий из `text_registry` → `pid` (get_or_create) →
    `consent_events` → commit. Нет текста согласия в `text_registry` → откат,
    503 `SERVICE_MISCONFIGURED`, `pid` не создаётся;
  - **расширение контракта:** тело first-launch `{birth_date, consents: ["C0", "C1"]}`,
    `consents` обязателен; 422 `CONSENTS_REQUIRED` `{details: {missing: [...]}}`;
    дубли и id вне C0–C6 — 422 валидации тела; C2–C6 на first-launch — 422
    `CONSENT_NOT_SUPPORTED` `{details: {unsupported: [...]}}` (текстов для них нет;
    C5 — свой экран перед фото);
  - текст согласия выбирает сервер (`CONSENT_TEXT_KEYS`), клиент шлёт только id;
  - **сверх колонок R_378:** `id`, `text_key` (FK `text_registry`), `text_snapshot`
    (принятый текст), `created_via`; `ver_of_text` = `registry_version`;
  - **`ip` и `ua` не заполняются (NULL):** за туннелем IP недостоверен,
    `--proxy-headers` — к проду;
  - повтор → 201 тот же `pid`, без дублей give; участник, созданный до 0004, получает
    согласия при повторном first-launch; гонка — строка участника блокируется до commit;
  - append-only: UPDATE/DELETE запретит GRANT в B-3 (D-13).
- **Закрыто для Mini App — PR 1e-1b (#40) + живые проверки 02.10 (B-2 закрыт):**
  живой проход в Telegram (welcome → 18+ и дата → C1 → номер участника → «Начать»):
  C0 + C1 у единственного pid, активных pid без C0/C1 = 0, в логе api `consents_recorded=2`;
  ветка 403 «младше 18»: экран отказа без кнопок, `reason=underage` = 1, отказ ничего
  не создал (`tg_user_registry` = 1, `consent_events` = 2).

### D-19: sessionStorage в SDK (исследование 1e-2b, решение Автора 6А)

- **Версии (package-lock):** `@telegram-apps/sdk-react` 3.3.9 → `@telegram-apps/sdk` 3.11.8 →
  `@telegram-apps/bridge` ^2.11.0 (исходник смотрели в 2.11.0), `@telegram-apps/toolkit` 2.1.3.
- **Что и где:** `retrieveLaunchParams()` в bridge ищет launch params в URL, затем в `performance`
  (navigation), затем в sessionStorage; найденную строку сохраняет в sessionStorage под ключом
  с префиксом `tapps/` (`toolkit.setStorageValue` → `sessionStorage.setItem('tapps/' + key, JSON)`).
  В строке — `tgWebAppData`, сырая initData: `user` (id, имя, username), `auth_date`, `hash`,
  `signature`. Компоненты SDK кладут туда своё состояние (в коде видно `tapps/backButton`).
- **Кто вызывает у нас:** `src/index.tsx` (`retrieveLaunchParams`), `src/init.ts` (`initData.restore()`),
  dev-мок `src/mockEnv.ts` (только `import.meta.env.DEV`); `src/api/client.ts` — сверить на 0-Б.
- **Оценка:** те же данные Telegram передаёт в URL; sessionStorage живёт одну сессию webview.
  Тест «нет хранилищ» это не ловит: запись внутри SDK. Удалять ключ рискованно: после смены URL
  и перезагрузки SDK находит параметры только там → экран EnvUnsupported.
- **Решение Автора (03.10, 6А):** записать как свойство SDK, ничего не менять, пересмотреть на 0-Б.
### Закрытые части записей (шаг 8)
**D-7, было:**
- **Суть расхождения (было):** в Итерации 0-А — заглушка: заголовок
  `X-Telegram-Init-Data` обязателен, но HMAC-подпись и `auth_date` НЕ проверялись
  (`verified=False`).
**D-10, было:**
- **Было (ВРЕМЕННО, PR 1b+1c):** `pid` создавался сразу после hard-check даты рождения,
  без согласий.
**D-15 (б):**
  - **(б) участники до 0004 без C0/C1:** решение Автора 1А — долечиваются на живом
    проходе 1e-1b (повторный first-launch пишет согласия). Затем проверка
    «активные pid без give C0 или C1 = 0» обязательна перед B-3 и перед VPS.
    Выполнено 02.10: активных pid без C0/C1 = 0;
**D-14, сделано здесь:**
- **Сделано здесь (решение Автора, PR 1d):** seed — JSON, один файл на домен
  (`apps/api/config/texts/<домен>.json`, как `per_domain_files` в И4), проверка схемой
  (Draft 2020-12). API и загрузчик принимают шаблон СХЕМЫ (одна константа `KEY_PATTERN`);
  тоны — по схеме. Те же правила — в CHECK таблицы `text_registry`.
  PR 1e-1a: добавлен `legal.json` (3 заглушки).
  PR 1e-2: `B4.json` + 4 заглушки (`B4.onb_email`, `B4.onb_city`, `B4.onb_checkup`,
  `B4.onb_rules`), `legal.json` + `legal.offer`; версия обоих файлов — 0.2.0.

## D-17. Mini App: first-launch уходил без `X-Client-Op-Id`

- **Источник правила:** `AGENTS.md` (запрет №4), `AGENT-BRIEF.md` §7.
- **Файлы реализации:** `apps/miniapp/src/api/client.ts`, `apps/miniapp/src/components/OnboardingFlow.tsx`.
- **Сделано (PR 1e-2):** один uuid v4 на весь онбординг (`ref` в `OnboardingFlow`), повтор после
  ошибки — с тем же id. Сервер заголовок не читает; повторы гасит уникальность активного `tg_user_id`.
- **Остаётся:** серверная идемпотентность по `client_op_id` — с первой финансовой / state-меняющей
  операцией без естественного ключа. Правило (ревью #43): хранить только ответ 2xx и хэш тела;
  4xx (422) не хранить — повтор с тем же op-id после исправления тела выполняется заново;
  тот же op-id после 2xx с другим телом → 409 `IDEMPOTENCY_KEY_REUSED`.
- **Ждём решения Автора:** нет.

## D-19. Хранилища на устройстве: тест «нет хранилищ», TTL черновика, SDK

- **Файлы реализации:** `apps/miniapp/src/components/OnboardingFlow.test.ts`, `drafts.ts`, `LaterSteps.tsx`.
- **Сделано (PR 1e-2):** тест запрещённых подстрок проверяет `OnboardingFlow.tsx`, `LaterSteps.tsx`,
  `App.tsx`, `api/client.ts`; черновик — только `drafts.ts` (IndexedDB: `step`, `email`, `city`).
- **Сделано (PR #46, 1e-2b-2):** «Перейти к курсу» → в черновике только `{step: 'finished'}`,
  email и город стёрты; ошибка записи переход не блокирует (решение Автора 5Б).
- **Остаётся:**
  - TTL 24 ч проверяется только при открытии: не нажал «Перейти к курсу» и не открывает
    приложение → email и город лежат дольше 24 ч (I4 R380 «wipe within 24h» — остаточный риск);
  - метка `finished` живёт по тому же TTL: не открывал больше 24 ч → шаги онбординга снова
    (пока «онбординг пройден» не хранится на сервере);
  - SDK пишет launch params с сырой initData в sessionStorage (ключ `tapps/launchParams`).
    Решение Автора 03.10 (6А): свойство SDK, ничего не менять, пересмотреть на 0-Б (с CSP / XSS).
    Подробности — `docs/DEFECTS-ARCHIVE.md`, «D-19: sessionStorage в SDK».
- **Закрыто (08.10, PR #63 returning-2):** метка `finished` на устройстве убрана — «пускать ли» решает сервер (`GET /onboarding/status`, D-22); старая метка стирается при открытии; живая 08.10 ✅. Остаются: TTL 24 ч для email и города; sessionStorage SDK (6А, пересмотр на 0-Б).
- **Ждём решения Автора:** нет.

### Блокеры B-1, B-2 (закрытые части, 04.10)

| # | Блокер | Где описан | Статус |
|---|---|---|---|
| B-1 | Rate-limit на `/miniapp/v1/**` (Б14 R328) | D-7 | **закрыт**: код PR #36 + живой 429 02.10 (лимит временно 1/мин: «rate-limit: 429» = 9, fail-open = 0; лимит возвращён) |
| B-2 | Согласия (`legal_consents`, C0 (18+) и C1 (ПДн); C2–C6 — позже) **до** создания `pid` (ADD3 ordering) | D-10 | **закрыт**: API PR #38 + экраны PR #40 + живой проход 02.10 (C0 + C1 у единственного pid, активных pid без C0/C1 = 0); отмечено в PR 1e-2 |

### D-5 (закрытые части, 04.10)

- **Сделано здесь:** `infra/README.md` переписан под Tailscale serve;
  `infra/CLOUDFLARE-TUNNEL.md` сохранён как архив с предупреждением «НЕ применять
  на IRONCLAD».

### D-9 (закрытые части, 04.10)

     **PR 1b+1c (решение Автора):** применён SEAM-1 — неизвестный `tg_user_id` на
     first-launch создаётся, 403 для него не отдаётся (403 — только возрастной гейт).
     Мок 501 и `details.tg_user_id` удалены. Правка зеркала (пометить R327 отменённым) —
     по-прежнему в DOCS-course-bot.
- **Сделано здесь (решение Автора, PR 1a):** TTL по умолчанию 86400 (как в контракте);
  `auth_date > now + 60 с` — отказ; 503 `SERVICE_MISCONFIGURED` при пустом `BOT_TOKEN`.
  Для R327 ничего не делалось — применяется SEAM-1 как старший слой.

## D-15. Ревью #38 (1e-1a): отложенное

- **Файл архитектуры (зеркало):** `normative/errata-unified.md` (ADD3 ordering),
  И1 R_378 (`consent_events`, append-only) — см. D-10.
- **Файлы реализации:** `apps/api/app/routers/onboarding.py`, `apps/api/app/participants.py`,
  `apps/api/app/db/models.py`, `apps/api/migrations/versions/…0004_consent_events…`.
- **Суть расхождения:** РЕВЬЮЕР PR #38 блокирующих замечаний не нашёл; неблокирующие
  и решения Автора по ним собраны здесь:
  - **(а) revoke:** сейчас «согласие дано» = есть событие give. Когда появится revoke,
    given считать по ПОСЛЕДНЕМУ событию на kind. Это условие для первой задачи,
    которая пишет revoke. PR 1e-2: чтение `GET /miniapp/v1/consents` уже считает
    по последнему событию на kind; запись give в first-launch пока проверяет только give;
  - **(б)** выполнено 02.10 (активных pid без C0/C1 = 0), повторить перед B-3a и VPS — текст в архиве;
  - **(в) `ver_of_text`:** снимок текста берётся в момент first-launch, а клиент видел
    текст раньше (версия могла смениться между показом и отправкой). Решение Автора 2А:
    для И1 допустимо; до 0-Б клиент шлёт версию показанного текста, сервер сверяет
    (блокер к 0-Б). Первая смена версии — `legal.json` 0.2.0 в PR 1e-2: после загрузки
    текстов у старых записей `consent_events` `ver_of_text` обязан остаться 0.1.0;
  - **(г) в B-3 добавить тесты:** откат после get_or_create (OperationalError на INSERT
    `consent_events` → 0 строк участника); гонка для участника до 0004 (8 потоков →
    ровно 2 give); явный rollback для любых исключений в first-launch;
  - **(д) downgrade 0004 = DROP журнала согласий:** на сервере запрещён; откат только
    через бэкап (before-0004) по решению Автора;
  - **(е) compare_metadata не сравнивает CHECK:** ограничения `consent_events` сейчас
    сверены глазами; тест через `pg_constraint` — позже.
- **Предлагаемое решение:** (а) — в карточку первой задачи с revoke; (б) — в 1e-1b
  и в критерии B-3; (в) — в план 0-Б; (г) и (е) — в карточку B-3; (д) — в задания серверу.
- **Ждём решения Автора:** нет (решения 1А/2А приняты 02.10).
- **Закрыто (B-3b, #73; сервер ✅ 590936b):** (г) — тесты отката после get_or_create, гонки участника до 0004 (ровно 2 give), явный rollback в get_db_session; (е) — тест CHECK `consent_events` через `pg_constraint`. Открытыми остаются (а) — к первой задаче с revoke и (в) — к 0-Б.

## D-18. Ошибки 422 и 500 приходят не в формате `Error`

- **Файл архитектуры (зеркало):** `build/miniapp-api-contract.yaml` (`components.schemas.Error`).
- **Файл реализации:** `apps/api/app/errors.py` (ловит только `HTTPException`).
- **Суть расхождения:** (1) `RequestValidationError` → стандартный `{"detail": [...]}` с полем
  `input` (для first-launch дата рождения возвращается клиенту); клиент видит `HTTP_ERROR`.
  (2) Ревью #43: прочие исключения в first-launch и `/consents` → 500 текстом без `code`;
  traceback со значениями параметров SQL уходит в лог api.
- **Предлагаемое решение:** 422 `{code: "VALIDATION_ERROR", details: {errors: [{loc, type}]}}`
  без значений полей; общий перехват → 500 с кодом `INTERNAL_ERROR`, в лог только имя класса;
  `hide_parameters=True` у движка. Тесты с `"detail"` в 422 — поменять.
- **Решение Автора (03.10):** «D-18 в B-3» → карточка `docs/tasks/B-3b.md`.
- **Закрыто (B-3b, #73; сервер ✅ 590936b):** 422 `VALIDATION_ERROR` (в details только loc и type), 500 `INTERNAL_ERROR` через http-middleware (в лог только имя класса), `hide_parameters=True`, тесты 422 обновлены.
- **Контракт:** формат 422 зафиксирован в контракте DOCS PR #11 — B-3b делает ровно его.
- **Ждём решения Автора:** нет.

## D-11. `participant_state.lifecycle_phase`: значения 0001 ≠ FSM И2

- **Файлы архитектуры (зеркало):** `build/db-schema.sql` (комментарий к `lifecycle_phase`:
  `pre_road, active, pending_erasure, erased`) vs `normative/I2-wave-b.md` →
  `participant_state_contract.fsm_participant.states: [pre_registered, onboarding, active,
  sleeping, muted, erased]`.
- **Файл реализации:** `apps/api/migrations/versions/…0001_init…` (дословно из db-schema.sql).
- **Суть расхождения:** два разных набора состояний; неясно, какая фаза у участника сразу
  после first-launch.
- **Сделано здесь:** ничего — в PR 1b+1c `participant_state` не пишется (решение Автора:
  писатель — только проектор, E1/INV-1; отдельный PR вместе с проектором).
- **Решение Автора:** «6А» — FSM из I2, после согласий — onboarding. Делают: миграция 0005 (CHECK `participant_state_lifecycle_phase_check`, `docs/tasks/projector-1.md`) и проектор (`docs/tasks/projector-2.md`).
- **Ждём решения Автора:** нет.
- **Закрыто (06.10):** код — CHECK 6 фаз FSM И2 в миграции 0005 (PR #55) + проектор (PR #56, #57), сервер 06.10: onboarding|1; зеркало — DOCS PR #12 (db-schema.sql), sync PR #59.

## D-16. Журнал событий участника: `participant_events` (И2) ≠ `state_transition_log` (build-order)

- **Файлы архитектуры (зеркало):** `build/build-order.md`, Уровень 2, п.1 («participant_state_projector (владелец Б10) — читает state_transition_log, пишет participant_state»); `normative/I2-wave-b.md` → `participant_state_contract.storage.event_log` («table: participant_events; append_only: true»).
- **Файлы реализации:** `apps/api/migrations/versions/…0005_participant_events…`, `apps/api/app/routers/onboarding.py` (`docs/tasks/projector-1.md`); `apps/api/app/projector.py` (`docs/tasks/projector-2.md`).
- **Суть расхождения:** журнал событий назван по-разному: build-order — `state_transition_log`, И2 — `participant_events`.
- **Решение Автора:** «7 да (participant_events, D-15)»; номер D-16 — ШТАБ, 02.10 (D-15 занят ревью #38).
- **Решено (карточка projector, раздел 8):** build-order — state_transition_log, I2 — participant_events (выбрано); партиции pid_bucket отложены; ранние участники с C1 получают событие бэкфиллом 0005 (actor 'migration_0005'), без C1 — нет.
- **Предлагаемое решение:** в DOCS-course-bot (`build/build-order.md`) заменить `state_transition_log` на `participant_events` — вместе с D-21 после projector (карточку даёт ШТАБ).
- **Ждём решения Автора:** нет; ждём правки зеркала: да.
- **Закрыто (06.10):** журнал participant_events — миграция 0005 + событие first-launch + бэкфилл (PR #55), проектор (PR #56, #57); зеркало — DOCS PR #12 (build-order.md, 2 места), sync PR #59.

## D-20. CSP: `font-src 'self' data:` шире E2, а комментарий называет его ужесточением

- **Файл архитектуры (зеркало):** `normative/errata-unified.md` → E2 `csp_final` (директивы
  `font-src` нет — для шрифтов действует `default-src 'self'`).
- **Файл реализации:** `apps/miniapp/nginx.conf` (заголовок `Content-Security-Policy`
  и комментарий «font-src / base-uri / form-action / object-src — не ослабляют E2 (ужесточение)»).
- **Суть расхождения:** `font-src 'self' data:` дополнительно разрешает шрифты из `data:` —
  это шире E2, а не строже. `base-uri 'self'`, `form-action 'self'`, `object-src 'none'` —
  действительно строже. В DOCS — ровно E2 (решение Автора 03.10, 5А).
- **Сделано здесь:** ничего (код не трогали).
- **Предлагаемое решение:** варианты для Автора: (А) убрать `data:` из `font-src` и поправить
  комментарий; (Б) оставить `data:`, если сборка встраивает шрифты как data:-URI, и исправить
  комментарий на «шире E2 — решение Автора». До выбора проверить, есть ли data:-шрифты в сборке.
- **Решение Автора (04.10):** «А: убрать data: из font-src в apps/miniapp/nginx.conf и поправить комментарий; сервер 04.10 проверил сборку — шрифтов нет (ни data:, ни файлов); появятся шрифты — font-src правится в той же задаче». Делает `docs/tasks/miniapp-csp.md`.
- **Ждём решения Автора:** нет.
- **Закрыто (06.10):** решение А исполнено — font-src 'self' без data: (PR #58), сервер 06.10: CSP подтверждён curl, csp-report 0.

## D-21. Имя переменной URL Mini App: `MINIAPP_URL` в зеркале, `WEBAPP_URL` в коде

- **Файл архитектуры (зеркало):** `build/build-order.md`, «Переменные окружения (минимум)»:
  «`MINIAPP_URL` — URL Mini App (в РФ).»
- **Файл реализации:** `apps/bot/bot/app.py` (Menu Button из `WEBAPP_URL`).
- **Суть расхождения:** одна переменная названа по-разному. В DOCS PR #9 (D-8) текст пишет
  «URL Mini App (`WEBAPP_URL` в course-bot)»; список переменных не менялся (решение Автора 9А).
- **Предлагаемое решение:** варианты для Автора: (А) в DOCS переименовать `MINIAPP_URL` →
  `WEBAPP_URL`; (Б) в коде перейти на `MINIAPP_URL`.
- **Решение Автора (04.10):** «А: в DOCS переименовать MINIAPP_URL → WEBAPP_URL; код не меняется; правка DOCS — вместе с D-16 после projector». Карточку DOCS (D-16 + D-21) даёт ШТАБ.
- **Ждём решения Автора:** нет.
- **Закрыто (06.10):** решение А исполнено — в DOCS MINIAPP_URL → WEBAPP_URL (DOCS PR #12, sync PR #59); код не менялся.

## D-13. Роли и GRANT для `tg_user_registry` не определены; приложение ходит под владельцем БД

- **Файлы архитектуры (зеркало):** `build/db-schema.sql` (6 ролей, GRANT только на таблицы 0001),
  `build/db-tables-index.md` (роли только для `participant_state`), `normative/I2-wave-b.md`
  (`read_only_enforcement`), `normative/OVERRIDES.yaml` N-02.
- **Файлы реализации:** `apps/api/migrations/versions/…0002_tg_user_registry…`,
  `apps/api/app/db/session.py` (DSN из `.env` — сейчас пользователь-владелец БД).
- **Суть расхождения:** для `tg_user_registry` ролей/GRANT в архитектуре нет. API подключается
  под `POSTGRES_USER` (владелец БД) — это обходит INV-1/E1 на уровне прав (приложение
  технически может писать и в `participant_state`).
- **Сделано здесь:** ничего (решение Автора — отложить). В коде API запись в
  `participant_state` отсутствует. Добавилась `consent_events` (0004): для неё в B-3 —
  только SELECT, INSERT (append-only).
- **⛔ БЛОКЕР к проду / до VPS (B-3):** отдельная роль приложения с минимальными GRANT
  (`tg_user_registry`: SELECT, INSERT; `participant_state`: только через reader/projector).
- **Ждём решения Автора:** да — набор ролей и кто их создаёт (миграция vs ручная операция).
- **Решения приняты:** Автор «4А» — миграция создаёт роли NOLOGIN и GRANT, LOGIN-пользователей с паролями из `.env` создаёт серверный чат вручную; ШТАБ Ш1 (08.10) — UPDATE (created_via) ради FOR UPDATE (`docs/tasks/B-3a-1.md`, раздел 3); D-24 = А (10.10).
- **Закрыто (14.10, этап B-3; блокер B-3 снят):**
  - B-3a-1 (#69): миграция 0006_app_roles — роли NOLOGIN app_api и app_projector, минимальные GRANT по SQL, который реально выполняют API и проектор; `consent_events` — SELECT, INSERT (append-only);
  - B-3a-2 (#70), B-3a-3 (#71): свои DSN — DATABASE_URL (api, coursebot_api), PROJECTOR_DATABASE_URL (проектор, coursebot_projector), MIGRATIONS_DATABASE_URL (alembic и загрузчик текстов — владелец); projector и bot без env_file;
  - B-3b (#73), B-3c (#74): ошибки без значений SQL и DSN (D-18, D-15 г/е), DSN скрыты из repr;
  - B-3d-1 (#76), B-3d-2 (#77): пароль владельца — только у одноразового сервиса migrate, у api нет env_file (D-24);
  - сервер ✅ 113acb8 (14.10): api — coursebot_api, projector — coursebot_projector, перезагрузка пройдена.
- **Правило дальше:** каждая миграция с новой таблицей выдаёт GRANT ролям app_api / app_projector в той же миграции; ALTER DEFAULT PRIVILEGES не используется.
- **Ждём решения Автора:** нет.

## D-23. Черновик на устройстве: зависание IndexedDB, гонка записи, текст ErrorBoundary

- **Файлы реализации:** `apps/miniapp/src/components/App.tsx`, `LaterSteps.tsx`, `drafts.ts`, `Root.tsx`.
- **Суть (ревью #63, неблокирующее; обхода согласий нет):**
  1) openDraft без таймаута: IndexedDB.open завис → «Продолжить» неактивна навсегда;
  2) saveDraft без очереди: put прошлого шага может завершиться после clear (finishDraft) →
     email и город снова на устройстве (до 24 ч), номер ведёт в анкету;
  3) Root.tsx (шаблон): ErrorBoundary показывает пользователю error.message.
- **Предлагаемое решение:** таймаут openDraft (→ курс); одна очередь записей черновика;
  ErrorBoundary — нейтральный текст без message. Задача без БД, вместе с мелочами Mini App.
- **Ждём решения Автора:** нет.
- **Закрыто (15.10):** PR #82 miniapp-fix-1 — таймаут openDraft 3 с, одна очередь записей черновика с seal, ErrorBoundary — нейтральный текст без message (+ текст HomePage); сервер ✅ 50d44b0 (пересобран только miniapp); живые 3–7 ✅ на двух аккаунтах Telegram.

## D-24. Пароль владельца БД в контейнере api (env_file)

- **Файлы реализации:** `infra/docker-compose.dev.yml` (у api было env_file ../.env), `apps/api/app/texts.py`, `apps/api/migrations/env.py`.
- **Суть:** после B-3a у api оставался env_file: в контейнер api попадали POSTGRES_PASSWORD и MIGRATIONS_DATABASE_URL (пароль владельца), хотя API ходит в БД под coursebot_api; alembic и загрузчик текстов запускались в контейнере api.
- **Решение Автора (10.10):** «D-24 = А: alembic и texts load — отдельный одноразовый сервис compose; у api нет пароля владельца».
- **Закрыто (14.10):** B-3d-1 (#76) — сервис migrate (profiles tools, только MIGRATIONS_DATABASE_URL и TZ, 128M), у api явный environment без env_file; B-3d-2 (#77) — texts load при кривом DSN выходит с кодом 1 без traceback; #78 — SERVER-IRONCLAD (откат B-3d-1, ручной `projector once` не нужен). Сервер ✅ 113acb8: в env api нет POSTGRES_PASSWORD, MIGRATIONS_DATABASE_URL, PROJECTOR_DATABASE_URL; пользователь БД — coursebot_api.
- **Ждём решения Автора:** нет.

## Перенесено 24.10 (правило А, docs-compress-2410) — дословно

## D-1. Блок 15: доставка медиа (pre-signed URL vs внешний Telegram-канал)
- **Статус:** решено (Р-5, 17.10): медиа — только внешний Telegram-канал; pre-signed URL не делать.
- Правка канона (DIVISION.md) — в DOCS-course-bot.

## D-6. Ограничения Telegram в РФ
- **Статус:** решено (Р-11, 19.10): данные в РФ + прокси к api.telegram.org; план Б — зарубежный бот-слой + уведомление РКН (позже).
- Правки канона (build-order 0-Б, 99-legal) — в DOCS-course-bot.

## D-10. Порядок first-launch: согласия и оплата до `pid` — источники расходятся, в контракте их нет

- **Файлы архитектуры (зеркало):**
  - `normative/errata-unified.md` → ADD3: `ordering: [age_soft_checkbox, age_hard_check_dob,
    legal_consents, pid_creation]`;
  - `build/miniapp-security-checklist.md` §3: `age_gate → legal_consents → payment → pid_creation`;
  - `AGENTS.md` (репо реализации), «Связь с Mini App»: сначала SEAM-1 создаёт participant,
    потом проверяется `payment_confirmed`, потом Age Gate → PID;
  - `build/miniapp-api-contract.yaml` → first-launch: в теле только `birth_date`
    (нет ни soft-checkbox, ни согласий, ни ссылки на оплату);
  - И1 R_378 (`consent_events: [pid, kind, action, at, ip, ua, ver_of_text]`, append-only), И1 D_14.
- **Файлы реализации:** `apps/api/app/routers/onboarding.py`, `apps/api/app/participants.py`,
  `apps/api/app/db/models.py`, `apps/api/migrations/versions/…0004_consent_events…`,
  `apps/api/config/texts/legal.json`.
- **Суть расхождения:** три разных порядка (оплата до `pid` / после / не упомянута), а контракт
  first-launch не несёт данных ни для согласий, ни для soft-checkbox 18+.
- **Закрытые части записи** (API PR #38, Mini App PR #40, живые проверки 02.10) — `docs/DEFECTS-ARCHIVE.md`, «D-10 (закрытые части)».
- **Остаётся:** оплата до `pid` — до решения противоречия по оплате; отложенное по ревью #38 — D-15.
  Правка контракта сделана: DOCS PR #11 (first-launch: `consents`, 422, 503), sync PR #51.
- **Ждём решения Автора:** нет для API и экранов; по оплате — да.

## D-14. text_registry: шаблон ключа, формат seed и тоны — источники расходились
- **Файлы:** зеркало — `build/config-schemas/text_registry.schema.json`, `build/miniapp-api-contract.yaml`, `normative/I4-wave-d.md` §1; код — `apps/api/app/texts.py`, `apps/api/config/texts/*.json`.
- **Статус:** решено (Р-8 + «ОК А», 17–19.10): ключ B2…B16/legal, seed JSON, тоны soft/neutral/dry + strict; код не менять; правки — в каноне.

## D-22. Вернувшийся участник: GET /onboarding/status и повторное согласие

- **Файл архитектуры (зеркало):** `build/miniapp-api-contract.yaml` (first-launch; пути status нет).
- **Файлы реализации:** `apps/api/app/routers/onboarding.py`, `apps/api/app/consent_status.py` (PR #62);
  `apps/miniapp/src/components/App.tsx`, `startup.ts`, `drafts.ts` (PR #63).
- **Суть расхождения:** 1) в контракте нет способа узнать «кто я» без экранов 18+ и C1;
  2) «уже данные согласия повторно не записываются» — после отзыва или смены текста
  повторное согласие не записалось бы (круг); 3) что видит фаза sleeping — не определено.
- **Решение Автора (06.10, вариант А; returning: 1 Б, 2 Б, 3 да):**
  а) GET /miniapp/v1/onboarding/status → 200: {status: returning, short_no} / {status: reconsent,
     reasons} / {status: new}; «нет участника» и erased — одно тело; pid не отдаётся;
     401/429/503 как у /miniapp/v1/**; 403 нет;
  б) reasons — закрытый перечень: C0_missing, C0_revoked, C0_text_changed, C1_missing,
     C1_revoked, C1_text_changed;
  в) согласие действует = последнее событие по kind — give, и text_snapshot = текущий текст
     ключа (snapshot_of при записи и проверке); ver_of_text не критерий; participant_state не используется;
  г) first-launch пишет give по присланному kind, только если согласие не действует;
     revoke не трогает; participant_events — только при создании pid;
  д) sleeping — позже (задача, которая введёт /block);
  е) метка finished на устройстве убрана, «пускать ли» решает сервер — исполнено PR #63 (D-19).
- **Сделано:** PR #62 (живая 06.10: status без initData 401, у Автора returning);
  PR #63 (живая 08.10: номер сразу, без экранов; first-launch не вызывался).
- **Остаётся (ревью #62):** условие для первой задачи, которая пишет revoke: revoke берёт ту же
  блокировку строки участника (FOR UPDATE), порядок событий — по id (bigint), не по at
  (at = время начала транзакции: give может встать «после» более позднего revoke).
- **Правка DOCS сделана:** DOCS PR #13 (miniapp-api-contract.yaml: путь status, схема OnboardingStatus, reasons, повторный give в first-launch), sync PR #65.
- **Ждём решения Автора:** нет.

## D-28. Квота пауз: П.8 «1 пауза на Этап» vs патч И2 «14 дн./год»
- **Файл архитектуры (зеркало):** `02-access-lives-pause.md` (П.8 — «1 пауза на Этап»; шапка, патч И2 — «14 дн./год»).
- **Файл реализации:** нет — паузы в коде не построены.
- **Статус:** решено (Р-6а, 17.10): канон — патч И2 (14 дн./год, одна ≤ 7 дн., между ≥ 24 ч).
- **Предлагаемое решение:** П.8 привести к патчу И2 в DOCS-course-bot.
- **Ждём решения Автора:** нет.


## Перенос 28.10 (docs-pack-2810)

Из `docs/DEFECTS-FOUND.md` (main 4995a06), дословно. На их месте в DEFECTS-FOUND — строки-ссылки.

### Блокеры B-1…B-3 (раздел целиком)

## ⛔ Блокеры до выхода на VPS (любой внешний доступ, кроме Автора в tailnet)

Пока пункты ниже не закрыты, Mini App **не открывать** никому, кроме Автора
(dev-вход — Tailscale serve, только tailnet). Список ведёт агент; закрывает — PR + решение Автора.

| # | Блокер | Где описан | Статус |
|---|---|---|---|
| B-1 | Rate-limit на `/miniapp/v1/**` (Б14 R328) | D-7 | **закрыт** (PR #36, живой 429 02.10) — подробности: `docs/DEFECTS-ARCHIVE.md` |
| B-2 | Согласия (`legal_consents`, C0 (18+) и C1 (ПДн); C2–C6 — позже) **до** создания `pid` (ADD3 ordering) | D-10 | **закрыт** (PR #38, #40, живой проход 02.10) — подробности: `docs/DEFECTS-ARCHIVE.md` |
| B-3 | Роли и GRANT в БД: приложение ходит под владельцем БД; ролей/GRANT на `tg_user_registry` нет | D-13 | **закрыт** (PR #69–#71, #73, #74, #76, #77; сервер ✅ 14.10) — подробности: `docs/DEFECTS-ARCHIVE.md` |

### D-9 (закрытые части, 28.10)

- Суть расхождения, п. 3:
  3. **503:** контракт не описывает ответ при неправильной конфигурации сервера
     (пустой `BOT_TOKEN`). Реализация отвечает 503 `SERVICE_MISCONFIGURED` в формате
     `schemas.Error` — в контракте такого ответа нет.
- Предлагаемое решение, пункт (в):
  (в) добавить в контракт `503` (`SERVICE_MISCONFIGURED`) в `components.responses` — **сделано:** DOCS PR #11 (`ServiceUnavailable`), sync PR #51.

### D-32 (закрытая часть, 28.10)

- **Дополнение 25.10 (ШТАБ):** живое закрытие несданного дня ✅ (silent 00:02:08, missed_streak 1, lives 3). Списание (streak 2 → −1 жизнь) — живьём 26.10. idem +1 при закрытии = ключ day_close (life-ops-a §7); day_no N+1 сразу при submit — норма (DM 3.19).

## Перенос 18.12 (docs-pack-1812-к)

- D-9 — целиком (открытый остаток — строка «Целиком в ARCHIVE» в DEFECTS-FOUND); D-25 — закрыт OVERRIDES AD-06 (#354; см. D-43).

## D-9. initData: противоречия в зеркале (TTL, session_jwt, 403 vs SEAM-1, 503)

- **Статус:** частично решено (Р-12): TTL 24 ч до прода, session_jwt 60 мин — к проду.
- **Файлы архитектуры (зеркало):**
  - `build/miniapp-api-contract.yaml` → `securitySchemes.TelegramInitData`:
    TTL `auth_date` 24 ч (1 ч для `/erasure`, `/refund`); ответы 401/403/409, **503 нет**;
  - `AGENTS.source.md` и `build/miniapp-frontend-stack.md` (§Аутентификация): 24 ч / 1 ч;
  - `build/miniapp-security-checklist.md` §2: `max_age_seconds`, «ориентир — 3600»;
  - `14-data-durability.md` §14.13, `INV-B14-INITDATA-TTL`, `R325`–`R327`,
    `auth_date_ttl: {write: 300, read: 3600}`: TTL 5 мин (write) / 60 мин (read),
    затем `POST /miniapp/auth` → `session_jwt` HS256 TTL 60 мин;
    `R327`: «несуществующий `tg_user_id` → 403 (участник создаётся только через
    bot-онбординг); авто-создание участника через Mini App запрещено».
- **Файлы реализации:** `apps/api/app/telegram_init_data.py`, `apps/api/app/config.py`,
  `.env.example`.
- **Суть расхождения:**
  1. **TTL:** три разных значения (24 ч / 3600 / 300+3600). Модель Б14 опирается на
     `session_jwt`, которого в контракте `miniapp-api-contract.yaml` нет (там initData
     на каждом запросе). Без `session_jwt` TTL 300 с сломает Mini App через 5 минут.
  2. **403 для неизвестного `tg_user_id` (Б14 R327) vs SEAM-PATCH-1:** SEAM-1 (выше Б14
     по старшинству) делает first-launch Mini App ЕДИНСТВЕННОЙ точкой создания участника;
     R327 это прямо запрещает. Для PR 1a не критично (проверка initData от этого не
     зависит), но важно для PR 1b+ (first-launch с БД).
     **PR 1b+1c:** применён SEAM-1 — `docs/DEFECTS-ARCHIVE.md`, «D-9 (закрытые части, 04.10)».
  3. **503:** — закрыто, `docs/DEFECTS-ARCHIVE.md`, «Перенос 28.10 (docs-pack-2810)».
- **Сделано здесь (PR 1a):** — `docs/DEFECTS-ARCHIVE.md`, «D-9 (закрытые части, 04.10)».
- **Предлагаемое решение:** в DOCS-course-bot
  (а) выбрать одну модель авторизации: «initData на каждом запросе, TTL N» или
  «initData → session_jwt» (Б14) и привести к ней контракт, checklist и Б14;
  (б) пометить R327 как отменённый SEAM-PATCH-1 (или внести в OVERRIDES);
  (в) — сделано, `docs/DEFECTS-ARCHIVE.md`, «Перенос 28.10 (docs-pack-2810)».
- **Ждём решения Автора:** да — механизм продления `session_jwt` к проду (Р-12); правки зеркала — в DOCS-course-bot.

## D-25. Ключ замка дня: I2B 'life:' vs код 'participant:'
- **Файл архитектуры (зеркало):** I2B — ключ замка 'life:' || pid.
- **Файл реализации:** `apps/api/app/participant_lock.py` — 'participant:' || pid (В20, `docs/tasks/iter2-api-2a.md`).
- **Суть расхождения:** канон и код используют разные ключи advisory-замка.
- **Предлагаемое решение:** в коде один ключ 'participant:'; канон привести в DOCS-course-bot.
- **Ждём решения Автора:** нет.

### D-7 (закрытая часть, 18.12)

- Закрыто: pipeline(transaction=True) + expire(nx=True) — rate_limit.py:69–71 (Git Bash Автора @c2f95d5). Было:
  - rate-limit, РЕВЬЮЕР PR #36 (неблокирующее): INCR и EXPIRE — две команды; при сбое между
    ними ключ остаётся без TTL (ключ поминутный — лимит не «залипает», только лишние байты
    в Redis). Фикс позже: MULTI/pipeline (INCR + EXPIRE) или Lua;

### Закрыто 22.12: D-29, D-30 (#434 К3), D-50 (#432) — перенесено из DEFECTS-FOUND без изменений

## D-29. life-ops-c Н1: WARNING day_clock о плохом поясе каждые 30 с
- **Файл архитектуры (зеркало):** решение #111 Н9.
- **Файл реализации:** day_clock / «часы» life_ops в projector.
- **Статус:** открыт. Источник: PR #113, 21.10.
- **Суть расхождения:** WARNING day_clock о плохом поясе повторяется каждые 30 с на каждого участника (решение #111 Н9).
- **Предлагаемое решение:** сделать «один раз» (на участника).
- **Ждём решения Автора:** нет.

## D-30. life-ops-c Н3: вечно пропускаемый участник занимает MAX_PER_TICK
- **Файл архитектуры (зеркало):** —
- **Файл реализации:** «часы» life_ops в projector.
- **Статус:** открыт. Источник: PR #113, 21.10.
- **Суть расхождения:** участник, которого вечно пропускают («state out of range»), занимает место в MAX_PER_TICK и пишет WARNING каждые 30 с.
- **Предлагаемое решение:** исключать такого участника из выборки тика и писать WARNING один раз.
- **Ждём решения Автора:** нет.

## D-50. POST /pause/request: ValueError границ паузы → 500
- **Файлы:** apps/api/app/routers/pause.py _bounds (:452, вызов :539); pause_rules.pause_days; day_clock.next_midnight.
- **Суть:** пояс с переводом часов в полночь: next_midnight даёт момент перехода, pause_days → ValueError, не ловится (except только :780) → 500. Затронутые пояса — не проверено.
- **Статус:** открыт. **Решение:** отказ с кодом по канону — отдельная задача.

<!-- следующие записи: новые — с D-51 -->

### Закрыто 22.12: D-38, D-47 — из DEFECTS-FOUND без изменений

## D-38. Контракт не знает 403 ACCESS_NOT_GRANTED и status no_access (Р-2)
- **Файл архитектуры (зеркало):** `docs/architecture/build/miniapp-api-contract.yaml`.
- **Файл реализации:** `apps/api/app/routers/onboarding.py`.
- **Статус:** открыт. Источник: api-access-1, 23.10.
- **Суть расхождения:** build/miniapp-api-contract.yaml не знает 403 ACCESS_NOT_GRANTED (first-launch) и status no_access (Р-2).
- **Предлагаемое решение:** правка DOCS вместе с D-22.
- **Ждём решения Автора:** нет.

## D-47. write_via_bot_flow: I4 §5 (пишет участник) против P8 §8.8 (пишет Автор)
- **Файлы:** docs/research/bot-i3-3.md §9.
- **Суть:** I4 §5 write_via_bot_flow — пишет участник; P8 §8.8 — пишет Автор.
- **Статус:** открыт. **Решение:** правка канона DOCS (SHTAB-DEBTS-2 §8).

### Закрыто 22.12: D-5 — зеркало build/build-order.md:27 уже «Cloudflare Tunnel неприменим (course-bot D-5)» (Git Bash @5364eee)

## D-5. Публичный вход: Cloudflare Tunnel неприменим

- **Файл архитектуры (зеркало):** `build/build-order.md` (Итерация 0-А: «публичный
  HTTPS через Cloudflare Tunnel», шаг 1 «`cloudflared` установлен», шаг 3
  «именованный туннель», ссылка на `infra/CLOUDFLARE-TUNNEL.md`).
- **Файлы реализации:** `infra/README.md`, `infra/CLOUDFLARE-TUNNEL.md`,
  `infra/SERVER-IRONCLAD.md`.
- **Суть расхождения:** зеркало предполагает Cloudflare Tunnel как вход. Факты
  (проверены Автором на IRONCLAD 24.09.2026):
  - Cloudflare Tunnel из РФ нестабилен: ~2200 обрывов за месяц;
  - на сервере работает служба `cloudflared` чужого проекта maxmover —
    `cloudflared service install` для course-bot с ней конфликтует; её не трогать;
  - dev-вход — Tailscale serve (только tailnet, только Автор);
  - прод / внешние тестировщики — позже: российский VPS как вход, туннель
    дом→VPS через autossh или WireGuard (не Tailscale: из РФ блокируются его
    админка и логин).
- **Сделано здесь:** — `docs/DEFECTS-ARCHIVE.md`, «D-5 (закрытые части, 04.10)».
- **Предлагаемое решение:** в DOCS-course-bot поправить `build/build-order.md`
  (вход Итерации 0-А и ссылку на `infra/CLOUDFLARE-TUNNEL.md`).
- **Ждём решения Автора:** нет — провайдер Timeweb Cloud (Р-9, 18.10); правка build-order — в DOCS.

## D-26. Контракт day/*: тела и «повтор = тот же 200» есть в коде, нет в каноне
- **Файл архитектуры (зеркало):** `build/miniapp-api-contract.yaml`.
- **Файл реализации:** `apps/api/app/routers/day.py` (#101, #103).
- **Суть расхождения:** тела запросов/ответов day/* и правило «повтор = тот же 200» есть в коде, в контракте их нет.
- **Предлагаемое решение:** PR в DOCS-course-bot (miniapp-api-contract). — 22.12: правка DOCS по частям перед задачей, которая заденет (шапка DECISIONS; решил ШТАБ, К-5).
- **Ждём решения Автора:** нет.
- **Закрыт 23.12:** правка DOCS #41 → sync #451 (cf3afc1), research g4a.

## D-31. Дни рефлексии (6, 13-M, 13-P): пропуск = −1 жизнь сразу
- **Файл архитектуры (зеркало):** `02-access-lives-pause.md` §2.3.
- **Файл реализации:** «часы» life_ops — не реализовано.
- **Статус:** открыт. Источник: PR #113, 21.10.
- **Суть расхождения:** по канону (02 §2.3) пропуск дня рефлексии = −1 жизнь сразу — не реализовано, контента этих дней нет.
- **Предлагаемое решение:** реализовать вместе с контентом дней рефлексии.
- **Ждём решения Автора:** нет.
- **Закрыт 23.12:** #168 api-refl-1; REFLECTION_DAYS = (6, 13) — apps/api/app/day_clock.py:63 (Git Bash @2472012); life_ops.py — по передаче ШТАБа 23.12.

## D-33. Контракт Mini App отстаёт от кода дня
- **Файл архитектуры (зеркало):** `docs/architecture/build/miniapp-api-contract.yaml`.
- **Файл реализации:** `apps/api/app/routers/day.py`.
- **Статус:** открыт. Источник: ПРОЕКТИРОВЩИК day-screen, PR #115, 21.10.
- **Суть расхождения:** у /day/current только summary «Текущий день + чек-лист» — нет полей, статусов queued/closed и ответов 409; нет PUT /day/marks и POST /day/test-enter; тело report/submit — TODO.
- **Предлагаемое решение:** дописать контракт по routers/day.py в DOCS-course-bot (PR в репо DOCS). — 22.12: правка DOCS по частям перед задачей, которая заденет (шапка DECISIONS; решил ШТАБ, К-5).
- **Ждём решения Автора:** нет.
- **Закрыт 23.12:** правка DOCS #41 → sync #451 (cf3afc1), research g4a.

## D-34. Шаблон ключа текста в контракте ≠ схеме
- **Файл архитектуры (зеркало):** `docs/architecture/build/miniapp-api-contract.yaml` (/texts/{key}) и `docs/architecture/build/config-schemas/text_registry.schema.json`.
- **Файл реализации:** не проверено (Mini App ходит через /texts/bulk).
- **Статус:** открыт. Источник: PR #115, 21.10.
- **Суть расхождения:** в контракте `^[a-z0-9_]+\.[a-z0-9_]+$`, ключи B9.*/B4.* (раздел с большой буквы, схема и Р-8) под него не подходят. Не блокер.
- **Предлагаемое решение:** исправить шаблон в контракте (DOCS). Зеркало contract.yaml:667 не исправлено (Git Bash @5364eee). — 22.12: правка DOCS по частям перед задачей, которая заденет (шапка DECISIONS; решил ШТАБ, К-5).
- **Ждём решения Автора:** нет.
- **Закрыт 23.12:** правка DOCS #41 → sync #451 (cf3afc1), research g4b, п. 34.1, 34.5–34.7.

## D-35. Канон не знает доступа по промокоду (Р-2)
- **Файл архитектуры (зеркало):** `docs/architecture/build/db-tables-index.md`, `docs/architecture/build/bot-commands-registry.yaml`, `docs/architecture/17/17-01*`.
- **Файл реализации:** `apps/api/migrations/versions/2026_10_24_1200-0010_access_grants_access_grants.py`.
- **Статус:** открыт. Источник: db-access-1, 23.10.
- **Суть расхождения:** таблицы access_grants нет в db-tables-index.md; команд /access_grant и /access_deny нет в bot-commands-registry.yaml и 17/17-01.
- **Предлагаемое решение:** правка DOCS-course-bot (таблица и команды по Р-2). — 22.12: правка DOCS по частям перед задачей, которая заденет (шапка DECISIONS; решил ШТАБ, К-5).
- **Ждём решения Автора:** нет.
- **Закрыт 23.12:** правка DOCS #41 → sync #451 (cf3afc1), research g4b, п. 35.4–35.13; пометка Р-2 в C-registries — g45-fix (передача ШТАБа 23.12).

## D-9 (остаток, перенос 23.12)
- Было: Открытый остаток D-9: контракт, checklist и Б14 привести к модели initData → session_jwt (код: #333, #339, #344, #394) и пометить R327 отменённым SEAM-1 — правки DOCS; продление session_jwt к проду — К-4 Автору (Р-12).
- **Закрыт 23.12:** по передаче ШТАБа 23.12; код — #333, #339, #344, #394.

## Перенос 27.12 (docs/peredacha-2712)
- D-50 — исправлен #432.
- D-43 — исправлен #355 и #356, выкачен и проверен на сервере 24.12: замок взят 22:55:27, bot waits 22:55:32, released 22:55:37. Ниже — запись дословно, её статус «не выкачено» устарел.

## D-43. Замки участника api и бота не исключали друг друга
- **Файлы:** apps/api/app/participant_lock.py:34; apps/bot/bot/life.py:32; канон normative/I2-wave-b.md:508 (:462 — 'life:', переопределена OVERRIDES AD-06, #354).
- **Суть:** api — hashtext('participant:' || pid), бот — hashtextextended('participant:' || pid, 0): int4 расширяется со знаком, ключи int8 разные → /life, /revive, рестарт и решение паузы не исключались с роутерами и часами api.
- **Статус:** исправлено в main, не выкачено — lock-1a #355 (бот на hashtext, тест гонки в CI api), lock-1b #356 (проверки submit_request под замком). Источник: research lock-1 §6 (#351).
- **Решение:** ШТАБ, К-5 по канону I2:508 (вопросов Автору нет, lock-1 §7).
