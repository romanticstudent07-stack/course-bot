# panel-core-bot — ядро Панели в боте: owner, мастер, двухшаг, ключ, аудит
Основа: docs/research/panel-1.md §0, §2, §3, §6, §7 окно 1; docs/tasks/panel-core-db.md §7, §8, §15 (@26a9f96). Код и канон сверены @9962615.
Правило К — docs/process/CANON-CHECK.md. Сначала прочитай docs/decisions/DECISIONS.md целиком.

## 1. Паспорт
- id: panel-core-bot · ветка: feat/panel-core-bot · режим: Р1 · исполнитель: Агент · РЕВЬЮЕР: да.
- Заголовок PR: panel-core-bot: проверка owner, мастер, двухшаг, ключ и аудит
- Начинать после мержа panel-core-db (0025) и panel-core-reg. Пункты «до старта» раздела 15 закрыты.
- Миграций нет. Схема таблиц — строго panel-core-db.md §8.

## 2. Цель
Общий слой для команд Панели: проверка owner, мастер с предпросмотром, подтверждение, ключ повтора и запись в аудит одной транзакцией с событием.
Рабочих команд ядро не добавляет. Первой на него переходит /revive (panel-revive-move, окно 2). Команды без реализации отвечают «пока не готова».

## 3. Решения
- В1 = А [Автор 27.12 → R-2026-12-27]: «В Панели работает только owner». «Остальным ролям кнопки не показывать, вызов — отказ и аудит role_denied».
- В2 = Б [Автор 27.12 → R-2026-12-27]: /pause_grant — с hard-confirm и записью в аудит. Сама команда — окно 3.
- В4 = А [Автор 27.12 → R-2026-12-27]: «Ключ повтора команд Панели (operation_key в panel_audit) бессрочный: повтор возвращает первый результат».
- [ШТАБ-тех, panel-core-db §3] Человек не из whitelist → ignored, actor_role NULL. Первых owner вносит владелец БД на сервере.
- [предложение окна] /life, /revive, /card, /access_* здесь не трогаем: они остаются на ACCESS_ADMIN_IDS до своих задач (panel-1 §1, §7). Ядро берёт owner только из panel_whitelist.
- [предложение окна] Состояние мастера — в Redis: канон допускает redis_or_pg, а таблицы для мастера нет и новых миграций нельзя.
- [предложение окна] Двухшаг: команда или кнопка фиксирует намерение, предпросмотр с «Да» подтверждает. Второго экрана «Да» нет.

## 4. Канон и решения
Выдержки 17/17-99:
- whitelist: «non_whitelisted: {action: ignore, notify_user: false, audit: true}»; «miss_policy: force_read_db_then_deny»; «db_timeout_s: 3».
- wizard: «timeout_min: 10»; «on_timeout: {execute: false, audit: dialog_timeout}»; «concurrency: one_active_per {actor_id, cmd, participant_id}».
- two_step_confirm: «yes_button_position: "not_at_first_button_slot"»; «stale_expected: {execute: false, audit: stale_state_reject}»; «post_execute_ui: disable_buttons_edit_message».
- idempotency: «one_shot_key: hash(actor_id, cmd, resource_id)», params не входят; «repeatable_key: hash(actor_id, cmd, participant_id, dialog_id)»; «key_ttl: none».
- callback_payload_redesign: «dialog_id_short: 12-16 base62, step: 1 byte, nonce: 4 bytes»; «payload_max_bytes: 22»; «on_dialog_id_not_found: {execute: false, ui: "Мастер устарел или отменён", audit: dialog_expired}».
- audit.operational: «transaction: same_as_state_change»; stub_audit_decision: stub_not_ready.
Выдержки 17/17-06: NR-17.2 — участник из reply-target; NR-17.3 — «никаких DM Автору вне рабочей группы»; NR-17.5 — /place: «попытка — аудит, а не исполнение»; NR-17.9 — «устаревшие/чужие — no-op»; NR-17.10 — /legal командой: «no-op с аудитом».
Противоречия с DECISIONS: роли moderator и finance → действует В1.
Правка DOCS до старта (путь в DOCS-course-bot), architecture/17/17-02-ux-hard-confirm.md:
- найди: (хэш от актора, домена, ключевых параметров, `client_op_id`, окна)
- замени на: (формулы — 17-99, `idempotency`)
Причина: это третья формула ключа, она противоречит 17-99 и В4. panel-core-db §15 считает пункт закрытым — по тексту @9962615 это не так.

## 5. ЧТО ПРОЧИТАТЬ (Агент)
- AGENT-BRIEF.md 17,3 КБ; docs/decisions/DECISIONS.md 8,2 КБ; docs/process/CANON-CHECK.md 5,1 КБ; эта карточка; docs/tasks/panel-core-db.md §7–§8 (файл 18,2 КБ).
- apps/bot/bot/access.py 15,2 КБ — connect(), образец транзакций; apps/bot/bot/life.py 8,2 КБ — FIND, LOCK, образец команды.
- apps/bot/bot/panel_registry.py — из panel-core-reg.
- apps/bot/bot/app.py, config.py, texts.py и файл обработчика /life (размеры и имя даст ШТАБ).
- apps/bot/tests/test_access.py 22,7 КБ — FakeConn, _feed, приём подделки Bot API.

## 6. Файлы (до 12)
- создать: apps/bot/bot/panel.py — типы, ключ, callback_data, клавиатуры; без сети и БД.
- создать: apps/bot/bot/panel_store.py — состояние мастера в Redis.
- создать: apps/bot/bot/panel_db.py — SQL: whitelist, аудит, транзакция.
- создать: apps/bot/bot/panel_handlers.py — роутер.
- создать: apps/bot/tests/test_panel.py, apps/bot/tests/test_panel_handlers.py
- изменить: apps/bot/bot/app.py — подключить роутер; у build_dispatcher новый аргумент только необязательный.
- изменить: apps/bot/bot/config.py — адрес Redis; apps/bot/bot/texts.py — тексты раздела 7.7.
- только если у бота нет Redis (раздел 15): apps/bot/requirements.txt, infra/docker-compose (имя даст ШТАБ), .env.example.

## 7. Контракт
### 7.1 Включение и вход
- Панель включена, если заданы BOT_DATABASE_URL, WORK_GROUP_ID и адрес Redis. Иначе роутер не подключается: один WARNING с именами переменных, без значений.
- Роутер берёт только: команды STUB из panel_registry, зарегистрированные операции, /place, callback «pnl:» и «place_*», ответы на вопрос мастера. Команды LEGACY без операции ядро не перехватывает.
- Фильтр — чат равен WORK_GROUP_ID, тема любая. В личке и других чатах всё работает как сейчас, аудита нет.
- Порядок: чат → whitelist → роль → команда. Whitelist читается из БД каждый раз, без кэша, не дольше 3 с. БД недоступна → отказ PANEL_TRY_LATER.
- Нет в whitelist → молчание (на callback — пустой ответ), аудит ignored. Не чаще 1 записи в час на {actor, cmd}: Redis SET NX EX 3600; Redis недоступен → запись не делать.
- Роль не из roles команды → молчание и role_denied; actor_role = NULL, если роль не 'owner' (CHECK 0025).
### 7.2 Операция (её пишет карточка команды)
    class Operation(Protocol):
        name: str                      # есть в panel_registry.COMMANDS
        participant: bool              # нужна ли цель-участник
        one_shot: bool
        watch_kinds: tuple[str, ...]   # виды событий, меняющих то же состояние
        def parse(self, args) -> dict | Refusal
        def ask(self, params) -> Ask | None          # какого параметра не хватает
        async def preview(self, conn, pid, params) -> Preview | Refusal
        async def expected(self, conn, pid, params) -> dict
        def resource_id(self, pid, params) -> str    # только для one_shot
        def audit_params(self, params) -> dict       # без ПДн и сырого ввода
        async def write_event(self, conn, pid, params) -> None
        def result_text(self, params) -> str
- Регистрация при запуске падает с ошибкой, если имени нет в реестре, confirm = phrase (ввод фразы ядро пока не умеет) или privacy_view = True (раздел 7.6).
### 7.3 Мастер
- dialog_id — 12 знаков base62 из secrets. callback_data: «pnl:» + dialog_id + шаг (1 знак: y, n) + nonce (4 знака) = 21 байт.
- Redis panel:dlg:<dialog_id>: cmd, pid, actor_id, params, expected, schema_version = 1, step, nonce, chat_id, message_id, expires_at, done. Мастер живёт 10 минут, запись — 60 минут: так видна разница dialog_timeout и dialog_expired.
- Redis panel:active:<actor>:<cmd>:<pid или «-»> → dialog_id, 10 минут. Новый мастер той же тройки закрывает прежний.
- Участник: «#N» в команде или reply — той же функцией, что у /life. Не найден → PANEL_TARGET_REQUIRED.
- Не хватает параметра → вопрос; ответ принимается только reply на это сообщение от того же actor_id.
- Предпросмотр: что изменится, кнопки в ряд [Отмена] [Да]. «Да» — не первая.
- Отказ операции → rejected, reason = код. Отмена → rejected, reason = cancelled.
### 7.4 Нажатие кнопки
1. Записи нет → PANEL_EXPIRED, аудит dialog_expired с cmd = SERVICE_CMD: имя команды уже неизвестно, а cmd NOT NULL.
2. Чужой actor_id, другой nonce или schema_version → пустой ответ, без записи.
3. done → PANEL_ALREADY. expires_at прошло → PANEL_EXPIRED, аудит dialog_timeout.
4. «Да» → раздел 7.5. После ответа БД: done = true, кнопки снять, текст заменить итогом.
Redis недоступен → PANEL_TRY_LATER, ничего не выполняется.
### 7.5 Исполнение — одна транзакция (panel-core-db §7)
1. Замок: life.LOCK по pid; без участника — hashtext('panel:' || cmd).
2. Повторно прочитать роль в whitelist. Не owner → role_denied, commit.
3. SELECT id, params, created_at по operation_key и decision = 'executed'. Есть → PANEL_ALREADY, ничего не писать.
4. Сверить expected и last_event_id. Не совпало → stale_state_reject, commit, PANEL_STALE.
5. INSERT executed с ON CONFLICT и RETURNING id — текст запроса в panel-core-db §7 п.4.
6. Строка вернулась → write_event, commit. Не вернулась → шаг 3, событие не писать.
Ошибка на любом шаге → откат всего, PANEL_TRY_LATER, в лог только имя класса.
- last_event_id = max(id) из participant_events по pid и watch_kinds; право SELECT (id, pid, kind) есть (0020). Снимается на предпросмотре и сверяется под замком: ловит второго owner.
- Не ловит событие, записанное до предпросмотра и ещё не применённое проектором. Это обязана закрыть карточка команды.
- executed значит «событие записано»: проектор может его пропустить (life.py, docstring). Поэтому итог — «Принято», а не «Сделано».
- Ключ: "p1:" + sha256 hex от json.dumps(список, ensure_ascii=False, separators=(",", ":")). Обычная: [actor_id, cmd, pid или "", dialog_id]. one_shot: [actor_id, cmd, resource_id]. Длина 67 ≤ 128.
- Ключ считает одна функция ядра. Для /refund формула не выбрана (I3:195 «refund:{payment_id}» против 17-99) — решает карточка /refund; здесь refund остаётся STUB.
### 7.6 Команды без операции и приватность
- STUB от owner → PANEL_NOT_READY, аудит stub_not_ready. /legal → молчание, rejected, reason = button_only. /place и «place_*» → PANEL_PLACE_REMOVED, аудит place_attempted, cmd = place.
- Приватный журнал (B17:80, B17:540–544; 17-99 privacy_152fz) в этой задаче не делается: panel_audit только операционный, отдельной таблицы нет. Поэтому ядро не принимает операции с privacy_view. /card работает как сейчас. Журнал — отдельная карточка с миграцией [предложение окна].
### 7.7 Тексты (заглушки, правит Автор)
PANEL_NOT_READY «Команда пока не готова.» · PANEL_TRY_LATER «Не получилось. Попробуйте позже.» · PANEL_EXPIRED «Мастер устарел или отменён.» · PANEL_STALE «Данные изменились. Ничего не сделано, начните заново.» · PANEL_ALREADY «Уже принято раньше.» · PANEL_CANCELLED «Отменено.» · PANEL_TARGET_REQUIRED «Укажите участника: ответом на сообщение или #номер.» · PANEL_PLACE_REMOVED «Команда /place удалена.» · кнопки «Отмена», «Да».

## 8. БД
Миграций и новых GRANT нет. Права — panel-core-db §8: SELECT whitelist; INSERT 11 колонок аудита; SELECT (id, operation_key, decision, params, created_at). reason, actor_id и dialog_id бот не читает. Только параметры %s.

## 9. Тесты
Новые, без сети, Postgres и Redis (подделки по образцу test_access.py):
1. Ключ: одинаковый вход — один ключ; другой dialog_id — другой; у one_shot dialog_id и params не влияют; длина 67.
2. callback_data ≤ 22 байт, разбор туда и обратно, мусор → None; «Да» не первая.
3. Вход: чужой чат — ни SQL, ни ответа; чужой человек — ignored один раз в час; БД недоступна — отказ.
4. Мастер: 10 минут → dialog_timeout; нет записи → dialog_expired с panel_dialog; чужой actor и nonce — без действий; второй мастер закрывает первый.
5. Транзакция: порядок SQL раздела 7.5; повтор «Да» — одно событие; stale — события нет; ошибка write_event — откат вместе с аудитом; роль снята между шагами — role_denied.
6. Новое событие из watch_kinds между предпросмотром и «Да» → stale; событие другого вида не мешает.
7. STUB, /legal, /place — свои decision; LEGACY без операции ядро не трогает.
8. Регистрация с phrase, privacy_view и неизвестным именем падает.
9. Redis недоступен → ничего не выполнено. В логах нет ID, pid, params и текста причины.
Операция в тестах — вымышленная, в рабочий код не попадает. Цель: bash tools/check.sh bot.
Настоящие права app_bot на INSERT и ON CONFLICT проверяет CI тестом test_db_roles_0025.py (panel-core-db).

### Задетые тесты
- apps/bot/tests/test_access.py — правки не ожидаются: вызов build_dispatcher(config, connect) прежний, cfg() без Redis оставляет Панель выключенной, /access_* ядро не перехватывает.
- Другие тесты apps/bot/tests окно не читало. ШТАБ до промпта ищет: build_dispatcher, BotConfig(, сверку всех полей config, полного списка роутеров или констант texts. Найденное внести сюда: файл → правка.
Тест вне списка упал → не чинить, написать «тест X вне списка» в ИТОГ и остановиться.

## 10. Сервер (выкат позже, PLAN §4)
- До запуска нового бота: миграция 0025 и строки owner по panel-core-db §10, иначе Панель молчит и для Автора.
- После, в Рабочей группе: owner пишет /refund → «Команда пока не готова.», в panel_audit одна строка stub_not_ready. Тот же /refund в личке → ответ как раньше, новых строк нет. /life и /card работают как раньше.
- Логи бота: Traceback 0, нет WARNING о выключенной Панели.

## 11. Запреты
AGENT-BRIEF §3. Не менять: docs/architecture/**, .github/**, apps/api/**, миграции, обработчики /life, /revive, /card, /access_*. participant_state не писать. Новая зависимость — только после согласия Автора. Реальных ID в файлах нет.
Не делать: перехват мастера вторым owner («⛔ Перехватить»), bootstrap-режим, рассылку в admin_topic, недельную сводку, ввод фразы.

## 12. Готово, когда
Файлы раздела 6; тесты раздела 9; check bot и CI зелёные; без адреса Redis бот работает как до задачи; РЕВЬЮЕР без блокеров.

## 13. Оценка
Кредиты — оценку даёт ШТАБ. Часы Автора — не оценено: данных в прочитанном нет.

## 14. РЕВЬЮЕР: да
Роли и доступ (B-3). Смотреть: обход whitelist, порядок шагов 7.5, событие без аудита и аудит без события, гонку двух owner, отказ при сбое Redis, ID и тексты в логах.

## Основание
- Состав ядра — panel-1 §3, §7. Транзакция, права, CHECK — panel-core-db §7–§8. Решения — R-2026-12-27.
- Закрыто по коду @9962615 (life.py): проектор может молча пропустить событие; ключ /life — «life_op:{pid}:{op}» в idempotency_keys, ttl 1 ч; app_bot вставляет в participant_events pid, kind, payload, actor, actor_role.
- Всё с меткой [предложение окна] и числа «60 минут», «1 запись в час» — не решения, подтверждает ШТАБ.

## 15. Не проверено — сверяет ШТАБ
До старта Агента:
- Есть ли у бота Redis: клиент в requirements, адрес в config.py и compose. Нет → нужна новая зависимость и согласие Автора (AGENT-BRIEF §3).
- Имя файла и функции, которой /life находит участника по reply; порядок роутеров в app.py; занят ли префикс «pnl:».
- ignored хранит tg_user_id посторонних бессрочно. Предложено: только Рабочая группа и 1 запись в час. С правилами стирания не сверено: normative в списке не было.
- dialog_timeout пишется при нажатии после срока; мастер, который просто бросили, следа не оставит. Канон on_timeout этого не уточняет. Достаточно ли.
- B17:80 и B17:540–544 окно не читало, цитата взята из 17-99. Подтвердить отдельную карточку журнала.
- Рассылка destructive_ops_broadcast в admin_topic (17-99, 17-99 NR_17_12) отложена. Нужна ли она до первой команды.
- Канон 17-99 даёт «⛔ Перехватить» и замок на 10 минут; вместо них — замок транзакции и сверка expected. Подтвердить.
До следующих карточек:
- Ключ /revive в коде не проверен — panel-revive-move.
- CHECK на participant_events.kind для новых событий не проверен — карточка каждой команды.
- /pause_grant требует reason, а сырой ввод в аудит писать нельзя (panel-core-db §7): нужен список кодов причин.
- Формула ключа /refund — карточка /refund.
