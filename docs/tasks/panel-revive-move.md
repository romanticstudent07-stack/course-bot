# panel-revive-move — /life и /revive на ядре Панели
Основа: docs/research/panel-revive-1.md §Б–§К (@f265346); факты проектора — Ф8 ШТАБа (projector.py, строки 71–165 @b1eca2f). Код сверен @b1eca2f.
Правило К — docs/process/CANON-CHECK.md. Сначала прочитай docs/decisions/DECISIONS.md целиком.

## 1. Паспорт
- id: panel-revive-move · ветка: feat/panel-revive-move · режим: Р1.
- Заголовок PR: panel-revive-move: /life и /revive на ядре Панели
- Зависит от: panel-ops-core. Начинать после мержа panel-ops-core.
- Миграций нет.

## 2. Цель
Перевести /life и /revive на ядро: владелец из panel_whitelist, мастер на 10 минут, сверка состояния под замком, аудит в одной транзакции с событием.
Правила отказа, вид события и тексты команд прежние. При выключенной Панели работает старый путь.

## 3. Решения
- В1 [Автор 27.12 → R-2026-12-27]: «В Панели работает только owner; moderator — позже, отдельной задачей.»
- В4 [Автор 27.12 → R-2026-12-27]: «Ключ повтора команд Панели (operation_key в panel_audit) бессрочный: повтор возвращает первый результат, срок ключа не ограничен.»
- Р-20 [Автор 15.11 → DECISIONS]: «/life в строю день не трогает, при 0 — отказ; из block_lives — рестарт по промокоду (…) или revive (min(3, 1 + возврат §2.6))».
- Флаг Д1: старые роутеры life и revive подключаются при card_enabled и не panel_enabled [ШТАБ-тех, К-5; §К п.2].
- Ключ — только operation_key; в idempotency_keys операция не пишет [ШТАБ-тех, К-5; §К п.3].
- watch_kinds — раздел 7.4 [ШТАБ-тех, К-5; §К п.4 и дополнение ШТАБа 30.12 по Ф8].
- Правка debt/02-C3 по Р-20 — раздел 4 [ШТАБ-тех, К-5; §К п.6].
- Принятый риск Я5 [ШТАБ-тех, К-5; §К п.5]: событие, записанное до предпросмотра и ещё не применённое проектором, не ловится — /life покажет старое число, а второй /revive может повторно написать участнику.
- Принятый риск [ШТАБ-тех, К-5; §К п.5]: COMMIT прошёл, ответ БД потерян — повтор кнопки даст «Мастер устарел или отменён.»; перед новой командой смотреть /card.

## 4. Канон и решения
Что используется:
- 17/17-99 (по panel-core-bot §4): «timeout_min: 10»; «concurrency: one_active_per {actor_id, cmd, participant_id}»; «stale_expected: {execute: false, audit: stale_state_reject}»; «repeatable_key: hash(actor_id, cmd, participant_id, dialog_id)».
- debt/02-C3, Р-C3.3: «композиция revive_by_author атомарна одной транзакцией Б2 (жизнь+позиция вместе)». Бот пишет одно событие, применяет проектор.
- R-2026-11-15 §2 А2: «/life +N при 0 жизней — отказ; подсказка Автору в рабочей группе «используй revive»»; revive — «только owner, hard_confirm, двухшаг».
Противоречат решениям: debt/02-C3 «scope: always» и «работает всегда» — против Р-20; в 17-07 нет оговорки Р-20 для /life; в 17-01, 17-07, 17-08 нет /revive.
Правки DOCS-course-bot — маленький PR и sync ДО промпта Агенту. Отступ в 4 пробела в текст не входит.
1) architecture/17/17-01-command-catalog.md
- найди:
    `/life ±N` — Б2.
- замени на:
    `/life ±N`, `/revive` — Б2.
2) architecture/17/17-07-matrix-command-state.md, строка таблицы
- найди:
    | `/life ±N`                      | OK     | OK       | OK           | WARN        | —           | —           | —               | —      |
- замени на две строки:
    | `/life ±N`                      | OK     | OK       | OK           | WARN        | —           | —           | —               | —      |
    | `/revive`                       | —      | OK       | OK           | OK          | —           | —           | —               | —      |
3) architecture/17/17-07-matrix-command-state.md, примечание под таблицей
- найди:
    эскалация внутри бана; см. NR-17.14.
- замени на (между абзацами — пустая строка):
    эскалация внутри бана; см. NR-17.14.

    `/life +N` при флаге `block_lives` или 0 жизней — отказ с подсказкой «используй revive» в любом состоянии (Р-20). `/revive` допустима только при флаге `block_lives`; флага нет — отказ (Р-20, debt/02-C3).
4) architecture/17/17-08-matrix-command-role.md
- найди:
    | `/life ±N`                      | Y     | Y         | —       | —      |
- замени на две строки:
    | `/life ±N`                      | Y     | Y         | —       | —      |
    | `/revive`                       | Y     | —         | —       | —      |
5) architecture/debt/02-C3-lives-pause-mercy.md, «Выжимка»
- найди:
    работает всегда — независимая операция над счётчиком
- замени на:
    независимая операция над счётчиком; команда /life +N при 0 жизней или block_lives — отказ, выход — revive_by_author или restart_paid, Р-20
6) architecture/debt/02-C3-lives-pause-mercy.md, YAML
- найди:
    bounds: [0,3], scope: always}
- замени на:
    bounds: [0,3], scope: not_in_block_lives}   # Р-20: /life +N при 0 жизней или block_lives — отказ
Не проверено, сверяет ШТАБ: повторяет ли architecture/17-author-panel.md эти таблицы; читает ли что-нибудь значение scope; столбцы пауз для /revive взяты по коду (revive.check смотрит на block_lives, паузу не запрещает).

## 5. ЧТО ПРОЧИТАТЬ
- AGENT-BRIEF.md — 17 346 Б; docs/decisions/DECISIONS.md — 8 190 Б; эта карточка.
- apps/bot/bot/panel.py — 7 503 Б; panel_db.py — 15 362 Б; panel_handlers.py — 11 925 Б; life.py — 8 205 Б; revive.py — 10 495 Б; app.py — 12 469 Б (все в apps/bot/bot/).
- apps/bot/tests/test_panel.py — 26 677 Б; apps/bot/tests/test_panel_handlers.py — 14 587 Б.
Чтение КОДЕРА ≈ 133 КБ без этой карточки. Размеры @b1eca2f, после panel-ops-core немного вырастут.
По необходимости: panel_store.py — 4 919 Б; panel_registry.py — 4 636 Б; config.py — 13 028 Б; texts.py — 20 159 Б; test_life.py — 12 572 Б; test_revive.py — 17 235 Б.

## 6. Файлы (5)
- создать: apps/bot/bot/panel_ops.py, apps/bot/tests/test_panel_ops.py
- изменить: apps/bot/bot/panel_handlers.py (OPERATIONS), apps/bot/bot/app.py (Д1 и docstring), apps/bot/tests/test_panel_handlers.py

## 7. Контракт
### 7.1 Общее для panel_ops.py
Классы LifeOperation и ReviveOperation. participant = True, one_shot = False, ask → None, resource_id → NotImplementedError.
    WHO = "SELECT short_no, tg_user_id FROM tg_user_registry WHERE pid = %s AND tombstoned_at IS NULL"
- alive = строка WHO есть. short_no для предпросмотра — оттуда же.
- tg_user_id в expected, params и аудит не класть.
- SQL состояния и событий брать из bot.life и bot.revive: STATE, AFTER, WRITEOFFS, EVENT. Оттуда же check, has_flag, count_returned, lives_after, TEXT_FOR. KEY не использовать.
- blocked = has_flag(flags, "block_lives"). Весь status_flags в expected не класть.
- Нет строки participant_state → все её поля None.
- parse: parse_args вернул не «ok» или снова дал номер → Refusal(USAGE, *_USAGE). Иначе «/life #42 #43 +1» ушла бы на #42.
### 7.2 /life
- parse("+1") → {"delta": 1}. audit_params → {"delta": delta}.
- expected → {alive, phase, blocked, lives}.
- preview: не alive → Refusal(NOT_FOUND); код из life.check → Refusal(код, life.TEXT_FOR[код]); иначе LIFE_PREVIEW.format(num=f"{short_no:06d}", before=lives, after=lives + delta).
- write_event: life.EVENT, payload {"delta": int, "reason": life.REASON}. Возвращает None.
- result_text → LIFE_DONE.
### 7.3 /revive
- parse("") → {"module_no": None, "day_no": None}; parse("2.3") → 2 и 3. audit_params — те же два поля.
- target = (stage, module_no или текущий module, day_no или 1).
- expected → {alive, phase, blocked, stage, module, day, returned}.
- returned: revive.check отказал → None, AFTER и WRITEOFFS не читать. Иначе count_returned по списаниям после AFTER. Ядро вызывает expected ДО preview: без этого правила участник без позиции дал бы TypeError вместо REVIVE_REFUSE_NO_POSITION.
- preview: не alive → Refusal(NOT_FOUND); код revive.check → Refusal(код, revive.TEXT_FOR[код]); иначе REVIVE_PREVIEW с полями num, s, m, d, ts, tm, td, returned, after = lives_after(returned).
- write_event: target и returned брать только из expected и params, позицию и списания заново не читать.
  Сначала WHO. Строки нет → RuntimeError без ID в тексте: откат, событие не пишется.
  Затем revive.EVENT, payload {"target": {"stage_no", "module_no", "day_no"}, "lives_returned"}, все значения int.
  Вернуть Notice(tg_user_id, texts.REVIVE_USER).
- result_text → REVIVE_DONE.
### 7.4 watch_kinds
- life: ("life_op", "revive_by_author", "restart_paid", "pause_started", "pause_ended")
- revive: те же и "day_report_submitted", "day_entered"
Причина: pause_started и pause_ended меняют pause_user и фазу, отчёт и вход в день меняют позицию. Другие события пауз и day_closed не добавлять.
### 7.5 Подключение
- panel_handlers.py: OPERATIONS = (panel_ops.LifeOperation(), panel_ops.ReviveOperation()). Порядок такой.
- app.py: внутри ветки card_enabled подключать life и revive только при not config.panel_enabled. Роутер card не трогать. Обновить docstring.
- panel_registry.py не менять: статус LEGACY остаётся, ядро берёт команду по регистрации.
- Панель включена без карточек → /life и /revive работают через ядро.
- Флаг true, а переменной ядра нет → panel_enabled = False → старый путь.
- Кнопки «life:…» и «rvb:…», выданные до переключения, не обрабатываются: команду повторить.
### 7.6 Что меняется для Автора
- Кнопки [Отмена] [Да], срок 10 минут, новый предпросмотр отменяет старый.
- Состояние изменилось → «Данные изменились. Ничего не сделано, начните заново.».
- /revive и «/life +1» без участника → PANEL_TARGET_REQUIRED; «/life» без аргументов → LIFE_USAGE; номера нет → «Участник не найден.».
- Чужой → молчание и аудит.

## 8. БД
Миграций и новых GRANT нет: INSERT те же, что сейчас; чтение — в пределах прав из docstring life.py и revive.py. Только параметры %s. expected_tables.txt не меняется.
CHECK и GRANT в файлах 0005, 0007, 0025 окно не читало.

## 9. Тесты
test_panel_ops.py, без сети и Postgres. Подделка: наследники FakeDb и Conn из test_panel.py, которые знают WHO, STATE, AFTER, WRITEOFFS, EVENT; остальные запросы — в super(). Payload событий хранить в таблице, входящей в TABLES, чтобы откат её возвращал.
1. parse: верные формы; пусто, «1», «+4», «0.1» и второй номер → usage.
2. /life: каждый отказ life.check, нет состояния, участник стёрт → свой код и текст, аудит rejected.
3. /revive: каждый достижимый отказ revive.check; без позиции → refuse_no_position, AFTER и WRITEOFFS не вызваны.
4. Предпросмотр: номер, «было → стало», точка отката по умолчанию и заданная, returned.
5. «Да» /life: SQL после EXECUTED_SEEN — LAST_EVENT, WHO, STATE, AUDIT_EXECUTED, EVENT, DELETE; payload точный; сообщения участнику нет.
6. «Да» /revive: payload точный, все значения int; участнику одно REVIVE_USER после COMMIT; Telegram упал → событие на месте.
7. Изменилось любое поле expected → stale, события нет. Другой флаг в status_flags → исполняется.
8. Каждый вид из watch_kinds между предпросмотром и «Да» → stale; day_closed и pause_approved → исполняется; для /life day_entered не мешает.
9. Две команды /life +1 подряд → два события, ключи разные; idempotency_keys не вызывается.
10. WHO в write_event пуст → откат, событий и executed нет, строка мастера цела.
11. В логах нет tg_user_id, pid, номера и позиции; в expected_state и аудите нет tg_user_id.
12. Д1: Панель и карточка включены → роутеров life и revive нет; Панель выключена → есть; Панель без карточек → /life отвечает.
Цель: bash tools/check.sh bot. Тестов, которые идут только в CI, задача не добавляет.
### Задетые тесты
| Файл · тест | Правка |
|---|---|
| test_panel_handlers.py · test_no_working_operations_yet | переименовать в test_working_operations; [o.name for o in OPERATIONS] == ["life", "revive"]; проверку _utcnow оставить |
| там же · test_real_dispatcher_order_and_legacy | "life" и "revive" нет в names; «/life» → LIFE_USAGE; в аудите одна строка rejected, reason usage |
Не задеты по исследованию §Ж: test_life.py, test_revive.py, test_panel_registry.py, test_support.py, test_pause.py.
Тест вне списка упал → не чинить, написать «тест X вне списка» в ИТОГ и остановиться.

## 10. Живые проверки
Сервер: b1eca2f, alembic 0025_panel_core, PANEL_ENABLED=true, owner в panel_whitelist (отчёт 29.12). После выката /life и /revive сразу идут через ядро.
Выкат: пересобрать и перезапустить только bot; точные команды даёт ШТАБ. Миграций и бэкапа нет.
Аккаунты — из А1–А4, какой именно — решает ШТАБ. Для п.5–6 нужен участник с 0 жизней. Команды пишет owner в Рабочей группе.
1. /life → LIFE_USAGE. /life с несуществующим номером и +1 → «Участник не найден.».
2. Участник в строю, жизней меньше 3: /life #N +1 → предпросмотр, [Отмена] первая. «Отмена» → под предпросмотром «Отменено.», жизни прежние.
3. Та же команда, «Да» → под предпросмотром LIFE_DONE. /card: жизней на 1 больше. При желании вернуть /life #N -1.
4. Две команды /life на одного участника подряд → у первого предпросмотра кнопки сняты.
5. Участник с 0 жизней: /life #N +1 → LIFE_REFUSE_REVIVE.
6. Он же: /revive #N → предпросмотр с позицией, «Да» → REVIVE_DONE; участнику пришло одно REVIVE_USER; /card: жизни = «Станет жизней», позиция = «Откат на».
7. panel_audit, последние строки: rejected и executed по этим командам; на каждое executed — одно событие.
8. Логи bot и projector: Traceback 0.
Откат: PANEL_ENABLED=false и перезапуск bot → старый путь.

## 11. Запреты
AGENT-BRIEF §3. Не менять: docs/architecture/**, .github/**, apps/api/**, миграции, life.py, revive.py, life_handlers.py, revive_handlers.py, panel.py, panel_db.py, panel_store.py, panel_registry.py, config.py, texts.py.
Старый путь не удалять: это отдельная задача после живой проверки.
participant_state, outbox, life_writeoffs и idempotency_keys не писать. Тексты LIFE_* и REVIVE_* не менять.
Ядра не хватает → не дорабатывать, вопрос ШТАБу в ИТОГ.

## 12. Готово, когда
Обе команды идут через ядро при включённой Панели и по-старому при выключенной; тесты раздела 9 есть; задеты только два места списка; check bot и CI зелёные; РЕВЬЮЕР без блокеров.

## 13. Оценка
Оценку даёт ШТАБ. Известные основания:
- DESIGNER «Задетые тесты» п.4: +60–100 за файл списка; файл 1 → +60–100.
- STATE: bot-pause-move-1 #374 — Sonnet, факт 215. Насколько задача похожа, не проверено.
Часы Автора: основания в прочитанных файлах нет.

## 14. РЕВЬЮЕР и исполнитель — предложение, решает ШТАБ
- РЕВЬЮЕР: да. Меняются рабочие команды и источник доступа: ACCESS_ADMIN_IDS → роль owner в panel_whitelist (B-3).
- Смотреть: payload события против Ф8; returned только из expected; отказ без позиции; Д1 без двойного подключения; tg_user_id вне expected, аудита и логов.
- Исполнитель: Агент. Задача меняет рабочие команды, и тесты нужно прогонять по ходу работы.
