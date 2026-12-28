# panel-core-db — whitelist и журнал аудита Панели (миграция 0025)
Основа: docs/research/panel-1.md §0, §2, §3, §6 п.4–6, §7 окно 1; решения ШТАБа З2 27.12.2026. Код сверен @668fccc.
Правило К — docs/process/CANON-CHECK.md. Сначала прочитай docs/decisions/DECISIONS.md целиком.

## 1. Паспорт
- id: panel-core-db · ветка: feat/panel-core-db · режим: Р0+ · исполнитель: КОДЕР (4 файла, код приложения не меняется, тесты с БД идут в CI).
- Заголовок PR: panel-core-db: panel_whitelist, panel_audit и права app_bot (0025)
- Условия старта, все обязательны:
  1. В1/В2 в DECISIONS смержены (R-2026-12-27.md и строка-ссылка).
  2. Правки канона из раздела 4 смержены в DOCS, sync в course-bot смержен.
  3. ШТАБ закрыл раздел 15 (пункты «до старта»).
- Последняя миграция в main — 0024_tone_dry. Параллельно с другими миграциями не вести.

## 2. Цель
Создать две таблицы ядра Панели: кто может работать в Панели и что в ней сделано. Дать роли app_bot минимальные права на них.
Бот и api таблицы пока не используют: это следующая задача, panel-core-bot.

## 3. Решения
- В1 = А [Автор 27.12 → DECISIONS, R-2026-12-27]: в Панели работает только owner; moderator — позже, отдельной задачей.
- В2 = Б [Автор 27.12 → DECISIONS, R-2026-12-27]: пауза сверх 14 дней — только через Панель, /pause_grant с hard-confirm и записью в аудит.
- [ШТАБ-тех, З2 п.3] CHECK роли — только 'owner'. Задача moderator расширит CHECK.
- [ШТАБ-тех, З2 п.4] Первых owner вносит владелец БД вручную на сервере при выкате panel-core-bot. ID в репо не кладём.
- [канон 17-99 audit, block_17_patch; ШТАБ-тех, З2 п.5] decision — 11 значений канона + dialog_expired + stub_not_ready. Человек не из whitelist → ignored, actor_role NULL.
- В4 = А [Автор 27.12 → DECISIONS, R-2026-12-27; против 17-99 idempotency: ttl_financial_h 24, ttl_other_h 1]: ключ повтора команд Панели бессрочный.
- [ШТАБ-тех, З2 п.8] reason — до 500 знаков; в params нет ПДн и текстов сообщений.
- [ШТАБ-тех, З2 п.12] Модель в app/db/models.py не нужна.

## 4. Канон и решения
Выдержки (docs/architecture/17/17-99-yaml-full.md):
- whitelist: «schema: {tg_user_id, role, added_by, added_at}»; «non_whitelisted: {action: ignore, notify_user: false, audit: true}».
- audit.operational: «schema: {ts_server, actor_id, actor_role, cmd, participant_id, params, dialog_id, decision, reason, operation_key, schema_version, compensates?}»; «retention: forever»; «transaction: same_as_state_change».
- idempotency: «one_shot_ops: [refund, admin_remove, admin_role, pause_grant]»; «one_shot_key: hash(actor_id, cmd, resource_id)», params не входят; «repeatable_key: hash(actor_id, cmd, participant_id, dialog_id)».
- compensation_model: «audit_link_field: compensates: <original_operation_key>».

Имена в БД: ts_server → created_at, participant_id → pid (как в других таблицах проекта).
Противоречие с DECISIONS: roles_final и command_role_matrix дают права moderator и finance. Действует В1; тело 17-99 в этой части не правим.

Правки DOCS до старта (пути в DOCS-course-bot):
1. architecture/17/17-06-invariants.md
   найди: Все команды идемпотентны по operation_key: `hash(actor,cmd,participant,argset)`, повтор возвращает первый результат.
   замени на: Все команды идемпотентны по operation_key (формулы — 17-99, `idempotency`): обычные — `hash(actor_id, cmd, participant_id, dialog_id)`, одноразовые — `hash(actor_id, cmd, resource_id)`; повтор возвращает первый результат, срок ключа не ограничен.
2. architecture/17/17-99-yaml-full.md, блок idempotency, три строки подряд
   найди:
        ttl_financial_h: 24
        ttl_other_h: 1
        repeat_within_ttl: returns_previous_result
   замени на (отступ в файле — 4 пробела, как у соседних строк):
        key_ttl: none
        repeat: returns_previous_result
3. architecture/17/17-02-ux-hard-confirm.md — есть третья формула ключа («хэш от актора, домена, ключевых параметров, `client_op_id`, окна»): правка — panel-core-bot §4. ttl нет. Ошибка ШТАБа 27.12: grep искал только латиницу.

## 5. ЧТО ПРОЧИТАТЬ (КОДЕР)
- База: docs/process/CODER.md (размер даст ШТАБ), docs/process/PACK.md 12,9 КБ, AGENT-BRIEF.md 17,3 КБ, docs/process/CANON-CHECK.md 4,9 КБ.
- docs/decisions/DECISIONS.md ≈ 8,2 КБ и docs/decisions/R-2026-12-27.md (размер даст ШТАБ).
- Эта карточка.
- apps/api/migrations/versions/2026_11_22_1200-0022_security_events_security_events.py ≈ 4,2 КБ — образец таблицы, CHECK и прав.
- apps/api/migrations/versions/2026_12_20_1200-0024_tone_dry_tone_dry.py 2,0 КБ — предыдущая миграция.
- apps/api/tests/test_db_roles_0022.py ≈ 7,6 КБ — образец тестов.
- apps/api/tests/test_db_models.py ≈ 9 КБ и apps/api/tests/expected_tables.txt 1,2 КБ — правка.
- apps/api/tests/conftest.py 9,2 КБ — фикстуры migrated_db, db_engine.
Чтение КОДЕРА ≈ 90 КБ + CODER.md + R-2026-12-27.md.

## 6. Файлы (4)
- создать: apps/api/migrations/versions/2026_12_27_1200-0025_panel_core_panel_core.py
- создать: apps/api/tests/test_db_roles_0025.py
- изменить: apps/api/tests/expected_tables.txt — в конец: комментарий «# 0025_panel_core», строки panel_whitelist и panel_audit.
- изменить: apps/api/tests/test_db_models.py — раздел 9.

## 7. Контракт для panel-core-bot (здесь не реализуется)
Эндпоинтов нет. Бот пишет под app_bot напрямую, без HTTP api. Команда по участнику — одна транзакция:
1. Замок participant:pid (ключ — как в apps/api/app/participant_lock.py).
2. SELECT по operation_key и decision = 'executed'. Строка есть → вернуть прошлый результат, ничего не писать.
3. Сверка expected под замком. Не совпало → INSERT с decision = 'stale_state_reject', события нет, commit.
4. INSERT с decision = 'executed':
       INSERT INTO panel_audit (actor_id, actor_role, cmd, pid, params, dialog_id, decision, reason, operation_key, schema_version, compensates)
       VALUES (:actor_id, :actor_role, :cmd, :pid, CAST(:params AS jsonb), :dialog_id, 'executed', :reason, :operation_key, :schema_version, :compensates)
       ON CONFLICT (operation_key) WHERE decision = 'executed' DO NOTHING
       RETURNING id
5. Строка вернулась → записать событие, commit. Не вернулась → шаг 2, событие не писать.
Требования к следующим окнам:
- executed значит «событие записано», а не «состояние изменено»: состояние позже меняет проектор.
- Два owner: actor_id входит в ключ, поэтому одну паузу могут выдать двое. Ключ это не ловит, ловит только шаг 3. Он обязан учитывать и события, которые проектор ещё не применил. Касается panel-core-bot и /pause_grant.
- /pause_grant: resource_id = pid + grant_no, иначе следующая пауза вернёт результат прошлой.
- admin_role и admin_remove (п.17): ключ бессрочный, поэтому resource_id должен отличаться при каждом изменении. Иначе повторная смена роли того же человека вернёт старый результат.
- cmd — имя из реестра команд; сырой ввод человека в cmd, params и reason не писать.
- Сейчас бот узнаёт Автора по ACCESS_ADMIN_IDS. Переход на panel_whitelist — panel-core-bot.

## 8. БД
revision 0025_panel_core, down_revision 0024_tone_dry. Таблиц после миграции — 27 (третья — panel_dialogs, З2–З3 ШТАБа, #470).

panel_whitelist:
- tg_user_id bigint PK, autoincrement=False (иначе SQLAlchemy создаст последовательность)
- role text NOT NULL · added_by bigint NOT NULL · added_at timestamptz NOT NULL DEFAULT now()
- ck_panel_whitelist_tg_user_id: tg_user_id IS NOT NULL AND tg_user_id > 0
- ck_panel_whitelist_role: role IS NOT NULL AND role IN ('owner')
- ck_panel_whitelist_added_by: added_by IS NOT NULL AND added_by > 0

panel_audit:
- id bigint PK autoincrement · created_at timestamptz NOT NULL DEFAULT now()
- actor_id bigint NOT NULL · actor_role text NULL · cmd text NOT NULL · pid uuid NULL, без FK
- params jsonb NOT NULL DEFAULT '{}'::jsonb · dialog_id text NULL · decision text NOT NULL · reason text NULL
- operation_key text NULL · schema_version integer NOT NULL (без DEFAULT) · compensates text NULL
- ck_panel_audit_actor_id: actor_id IS NOT NULL AND actor_id > 0
- ck_panel_audit_actor_role: actor_role IS NULL OR actor_role IN ('owner')
- ck_panel_audit_cmd: cmd IS NOT NULL AND char_length(cmd) BETWEEN 1 AND 64
- ck_panel_audit_params: params IS NOT NULL AND jsonb_typeof(params) = 'object'
- ck_panel_audit_dialog_id: dialog_id IS NULL OR char_length(dialog_id) BETWEEN 1 AND 64
- ck_panel_audit_decision: decision IS NOT NULL AND decision IN (executed, rejected, ignored, stale_state_reject, dialog_timeout, place_attempted, role_denied, auto_ban_blocked, wizard_preempted_by_owner, send_blocked_hard_ban, send_blocked_erased, dialog_expired, stub_not_ready) — в SQL каждое в кавычках
- ck_panel_audit_reason: reason IS NULL OR char_length(reason) BETWEEN 1 AND 500
- ck_panel_audit_operation_key: operation_key IS NULL OR char_length(operation_key) BETWEEN 1 AND 128
- ck_panel_audit_schema_version: schema_version IS NOT NULL AND schema_version >= 1
- ck_panel_audit_compensates: compensates IS NULL OR char_length(compensates) BETWEEN 1 AND 128
- ck_panel_audit_executed: decision IS NOT NULL AND (decision <> 'executed' OR (actor_role IS NOT NULL AND operation_key IS NOT NULL))
- индекс panel_audit_executed_key_uq: UNIQUE (operation_key) WHERE decision = 'executed'

Права (кортеж PRIVILEGES и один цикл, как в 0022; ROLES = app_bot, audit_reader):
- app_bot: SELECT на TABLE panel_whitelist
- app_bot: INSERT (actor_id, actor_role, cmd, pid, params, dialog_id, decision, reason, operation_key, schema_version, compensates) на TABLE panel_audit
- app_bot: SELECT (id, operation_key, decision, params, created_at) на TABLE panel_audit — для ON CONFLICT, RETURNING и прошлого результата
- app_bot: USAGE на SEQUENCE panel_audit_id_seq
- audit_reader: SELECT на TABLE panel_audit
UPDATE, DELETE, TRUNCATE не выдаются никому. У app_api и app_projector прав на обе таблицы нет.
downgrade: DROP индекса, panel_audit, panel_whitelist; роли не удаляются.

## 9. Тесты
Задетые, точные правки в apps/api/tests/test_db_models.py:
- константа TABLES_0025 = ("panel_whitelist", "panel_audit") после TABLES_0022;
- test_expected_tables_count_after_0022: 24 → 27 (с panel_dialogs) и строка assert set(TABLES_0025) <= _expected_tables(); имя функции не менять;
- test_upgrade_downgrade_upgrade_cycle: первым шагом в try, до отката на 0021:
        command.downgrade(cfg, "0024_tone_dry")
        assert _tables(migrated_db) == expected - set(TABLES_0025)  # 0025 не ломает 0024

        expected = expected - set(TABLES_0025)  # дальше — как было, без таблиц 0025
- docstring модуля: в описание цикла добавить «0024 (без panel_whitelist и panel_audit)» перед 0021.
Не задеты (ШТАБ, Git Bash): test_texts.py, test_db_roles.py, test_db_roles_0009/0010/0022.py; ci.yml не трогаем.
Тест вне списка упал → не чинить, написать в ИТОГ.

Новый apps/api/tests/test_db_roles_0025.py (по образцу 0022):
1. Без БД: revision и down_revision; ROLES и PRIVILEGES равны ожидаемым; нет ALTER DEFAULT PRIVILEGES и PUBLIC; GRANT в коде один.
2. Права: всё из раздела 8 — True; INSERT (id, created_at), SELECT остальных колонок аудита, запись в whitelist, UPDATE/DELETE/TRUNCATE у app_bot — False; у app_api, app_projector и public прав нет; audit_reader аудит только читает, whitelist не видит.
3. Под SET LOCAL ROLE app_bot: INSERT из раздела 7 возвращает id; повтор с тем же ключом строки не возвращает, в таблице одна executed; UPDATE и DELETE → 42501.
4. Тот же operation_key с decision = 'stale_state_reject' пишется дважды и не мешает executed.
5. Плохие значения отклоняются: NULL в каждом NOT NULL; role 'moderator'; id 0 и −1; неизвестный decision; params — массив; reason '' и 501 знак; schema_version 0; ключ 129 знаков; executed без actor_role; executed без operation_key.
6. Границы принимаются: reason 500, ключ 128; ignored с actor_role NULL, pid NULL и operation_key NULL; каждый из 13 decision.
7. Последним в файле: downgrade до 0024_tone_dry — обеих таблиц нет; upgrade head — есть; в finally head.
Изоляция: свой uuid4 и свой ключ в каждом тесте; строки whitelist — в транзакции с rollback. ID в тестах только вымышленные.
Цель: bash tools/check.sh api. Пункты 2–7 и цикл миграций проверяет только CI.

## 10. Сервер (выкат позже, PLAN §4)
- Бэкап БД до миграции. После: alembic current → 0025_panel_core; таблиц 27 без alembic_version; три новые таблицы пустые.
- При выкате panel-core-bot, до запуска нового бота, владелец БД вносит owner; <ID> только на сервере:
        INSERT INTO panel_whitelist (tg_user_id, role, added_by) VALUES (<ID>, 'owner', <ID>);
- После появления записей аудита downgrade на сервере не делать: он удалит журнал.

## 11. Запреты
AGENT-BRIEF §3. Не менять: apps/api/app/**, apps/bot/**, docs/architecture/**, .github/**, старые миграции. Реальных ID, ПДн и секретов в файлах нет.

## 12. Готово, когда
4 файла раздела 6; check api зелёный; CI зелёный, включая цикл миграций; РЕВЬЮЕР без блокеров.

## 13. Оценка
Кредиты — 0 (Р0+). Часы Автора — не оценено: данных о похожих задачах в прочитанном нет.

## 14. РЕВЬЮЕР: да
Роли и GRANT (B-3). Смотреть: лишние права app_bot, CHECK при NULL, частичный UNIQUE и ON CONFLICT, downgrade.

## 15. Не проверено — сверяет ШТАБ
До старта КОДЕРА:
- [закрыт 27.12 @668fccc: OVERRIDES молчит; retention forever — B17:537, B17:543, I1:193–201] Нормы об аудите и whitelist в normative (B17-admin-panel-patch, I1, I2, I3, I4, errata) и OVERRIDES.yaml.
- [исправлено 28.12: в 17-02 третья формула есть — правка DOCS по panel-core-bot §4; ttl нет] Строки раздела 4 п.3 в 17-author-panel.md; нет ли в 17-02 третьей формулы ключа (panel-1 §8 п.7).
- [закрыт 27.12 @668fccc: :74 сравнивает только с TABLES_DROP_ORDER — тест не задет] Сверяет ли apps/api/tests/test_migration_init.py полный список таблиц после отката.
До карточки panel-core-bot:
- Может ли проектор отклонить событие, когда в аудите уже executed.
- Ключи /life и /revive в коде бота.
- Хватает ли app_bot прав на INSERT нужных событий (по документам — 0018, 0020, 0021).
- ignored бессрочно хранит tg_user_id посторонних: сверить с правилами стирания и решить, ограничивать ли частоту таких записей.
- Ключ refund: I3:195 one_shot_key "refund:{payment_id}" против 17-99 hash(actor_id, cmd, resource_id) — выбрать в карточке /refund.
- Приватностный аудит: B17:80 и B17:540–544 (privacy_view, owner_only) — panel_audit сейчас только операционный; решить в panel-core-bot.
