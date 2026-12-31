# panel-ops-core — доработка ядра Панели под рабочие команды (Я1–Я4)
Основа: docs/research/panel-revive-1.md §Б, §Ж, §К (@f265346). Код сверен @b1eca2f.
Правило К — docs/process/CANON-CHECK.md. Сначала прочитай docs/decisions/DECISIONS.md целиком.

## 1. Паспорт
- id: panel-ops-core · ветка: feat/panel-ops-core · режим: Р1.
- Заголовок PR: panel-ops-core: сообщение после COMMIT, expected в write_event, итог под предпросмотром, отказы без цели
- Зависит от: panel-core-bot (в main). Следующая: panel-revive-move — начинать только после мержа этой.
- Миграций нет.

## 2. Цель
Дать ядру то, без чего /life и /revive на него не перевести: сообщение участнику после COMMIT, сверенное состояние для записи события, итог под текстом предпросмотра, понятный отказ без участника.
Рабочих команд задача не добавляет: OPERATIONS остаётся пустым.

## 3. Решения
- В1 [Автор 27.12 → R-2026-12-27]: «В Панели работает только owner; moderator — позже, отдельной задачей.»
- В4 [Автор 27.12 → R-2026-12-27]: «Ключ повтора команд Панели (operation_key в panel_audit) бессрочный». Формула ключа не меняется.
- Я1–Я4 — делать [ШТАБ-тех, К-5; исследование §К п.1].
- Я1: ошибка отправки участнику — WARNING без ID [ШТАБ-тех, К-5; §К п.1].
- Я4: текст PANEL_TARGET_NOT_FOUND «Участник не найден.» — заглушка, правит Автор [ШТАБ-тех, К-5; §К п.1].

## 4. Канон и решения
Выдержки 17/17-99 и 17-06 (по docs/tasks/panel-core-bot.md §4):
- two_step_confirm: «stale_expected: {execute: false, audit: stale_state_reject}»; «post_execute_ui: disable_buttons_edit_message».
- audit.operational: «transaction: same_as_state_change».
- callback_payload_redesign: «on_dialog_id_not_found: {execute: false, ui: "Мастер устарел или отменён", audit: dialog_expired}».
- NR-17.3: «никаких DM Автору вне рабочей группы». Сообщение Я1 идёт участнику, не Автору.
Противоречий с DECISIONS у этой задачи нет. Правки DOCS по всей пачке — docs/tasks/panel-revive-move.md, раздел 4.

## 5. ЧТО ПРОЧИТАТЬ
- AGENT-BRIEF.md — 17 346 Б; docs/decisions/DECISIONS.md — 8 190 Б; эта карточка.
- apps/bot/bot/panel.py — 7 503 Б; apps/bot/bot/panel_db.py — 15 362 Б; apps/bot/bot/panel_handlers.py — 11 925 Б; apps/bot/bot/texts.py — 20 159 Б.
- apps/bot/tests/test_panel.py — 26 677 Б; apps/bot/tests/test_panel_handlers.py — 14 587 Б.
Чтение КОДЕРА ≈ 122 КБ без этой карточки.
По необходимости: apps/bot/bot/panel_store.py — 4 919 Б (поля Dialog).

## 6. Файлы (6)
- изменить: apps/bot/bot/panel.py, apps/bot/bot/panel_db.py, apps/bot/bot/panel_handlers.py, apps/bot/bot/texts.py
- изменить: apps/bot/tests/test_panel.py, apps/bot/tests/test_panel_handlers.py

## 7. Контракт
### 7.1 Я1 — сообщение участнику после COMMIT
panel.py, рядом с Preview:
    @dataclass(frozen=True)
    class Notice:
        """Личное сообщение после COMMIT. tg_user_id в логи не писать."""
        tg_user_id: int = field(repr=False)
        text: str
- write_event возвращает Notice или None.
- panel_db.Outcome получает третье поле: notice: panel.Notice | None = None. Заполняется только при исходе executed.
- panel_handlers._button: порядок после COMMIT — _finish, _answer(callback), затем bot.send_message(notice.tg_user_id, notice.text), если notice есть.
- Отправка — в своём try. Ошибка → logger.warning с именем класса. Наружу она не выходит: иначе on_button показал бы PANEL_TRY_LATER, хотя событие уже записано.
- Повторной отправки нет. Внутри транзакции в Telegram не ходить.
### 7.2 Я2 — write_event видит сверенное состояние
Новая подпись в Operation:
    async def write_event(self, conn, pid, params: dict, expected: dict) -> Notice | None: ...
В panel_db._execute снимок сохранить в переменную:
    snapshot = await _snapshot(conn, operation, pid, args)
- Сравнить snapshot с dialog.expected_state, как сейчас. Не совпало → stale.
- Совпало → write_event(conn, pid, args, snapshot["expected"]).
- expected прошёл normalize: кортежи внутри стали списками. Записать это в docstring Operation.
- Порядок шагов и SQL в _execute не менять.
### 7.3 Я3 — итог дописывается к предпросмотру
panel_handlers._finish, как в life_handlers._finish:
    text = getattr(msg, "text", None) or ""
    новый текст = f"{text}\n\n{note}", если text не пуст, иначе note
- Относится ко всем исходам с текстом: executed, отмена, «Данные изменились», «Уже принято», истёкший срок.
- Исход EXPIRED (строки мастера нет) не трогать: текст сообщения не меняется, кнопки снимаются.
### 7.4 Я4 — отказ, когда участника нет
panel_db.start, ветка operation.participant:
    if short_no is None:
        args = operation.parse(raw_args)
        if isinstance(args, panel.Refusal):
            await audit(conn, REJECTED, actor_id=actor_id, role=role, cmd=cmd, reason=args.code)
            return Screen(args.text)
        return Screen(texts.PANEL_TARGET_REQUIRED)
    cur = await conn.execute(life.FIND, (short_no,))
    found = await cur.fetchone()
    if found is None:
        return Screen(texts.PANEL_TARGET_NOT_FOUND)
    pid = found[0]
- При отказе без цели pid в аудите NULL, DELETE_ACTIVE не вызывать: тройка неизвестна.
- Номер указан, но не найден → PANEL_TARGET_NOT_FOUND при любых аргументах, parse не вызывать. Аудита нет, как сейчас.
- PANEL_TARGET_REQUIRED тоже без аудита, как сейчас.
- Номер больше bigint приходит как short_no = None → общий путь «цели нет».
- Код после определения pid не менять.
### 7.5 Тексты и docstring
- texts.py, сразу после PANEL_TARGET_REQUIRED: комментарий «# bot.panel_target_not_found» и PANEL_TARGET_NOT_FOUND = "Участник не найден."
- Обновить docstring: Operation, Outcome, start, шапка panel_handlers.py (порядок с Telegram).

## 8. БД
Миграций, новых таблиц, прав и запросов нет. expected_tables.txt не меняется.

## 9. Тесты
FakeOp дополнить полями notice = None и seen = None: write_event сохраняет expected в seen и возвращает notice.
Новые:
1. write_event вернул Notice → Outcome.notice заполнен; вернул None → notice None.
2. Роутер: после «Да» порядок вызовов EditMessageText, AnswerCallbackQuery, SendMessage участнику; к моменту отправки транзакция закрыта (commit).
3. SendMessage участнику падает → событие и executed на месте, PANEL_TRY_LATER нет, в логе имя класса, ID и текста Notice нет.
4. Отмена, stale, истёкший срок и второе нажатие → SendMessage участнику нет.
5. write_event получил expected == {"state": 1, "pair": [1, 2]}.
6. stale и истёкший срок: текст предпросмотра сохранён, итог дописан; у сообщения нет text → показан только итог.
7. short_no None и parse отказал → текст операции, одна строка rejected с pid None и reason bad_args; DELETE_ACTIVE в SQL нет.
8. short_no 7 и аргумент bad → PANEL_TARGET_NOT_FOUND, аудит пуст.
Цель: bash tools/check.sh bot. Тестов, которые идут только в CI, задача не добавляет.
### Задетые тесты
| Файл · тест | Правка |
|---|---|
| test_panel.py · FakeOp.write_event | четвёртый аргумент expected (Я2) |
| test_panel.py · test_target_required_no_row | параметры: (None, PANEL_TARGET_REQUIRED), (7, PANEL_TARGET_NOT_FOUND) (Я4) |
| test_panel_handlers.py · test_wizard_full_path | edit.text == "предпросмотр\n\nПринято." (Я3) |
| test_panel_handlers.py · test_cancel_button | ["предпросмотр\n\n" + texts.PANEL_CANCELLED] (Я3) |
Другие проверки с пустой целью — не проверено, сверяет ШТАБ:
- test_panel_handlers.py · test_target_required: аргумент «слово», FakeOp.parse его принимает. По тексту теста правка не нужна.
- test_panel.py · test_null_pid_wizard: short_no None, но participant = False, ветка Я4 не задета.
Новая константа в texts.py: есть ли тест, который сверяет список констант целиком, — не проверено, сверяет ШТАБ.
Тест вне списка упал → не чинить, написать «тест X вне списка» в ИТОГ и остановиться.

## 10. Живые проверки
Отдельный выкат не обязателен: рабочих операций нет. Удобнее выкатить вместе с panel-revive-move; решает ШТАБ.
Если выкатывать отдельно: пересобрать только bot. Бэкап не нужен, миграций нет.
- owner в Рабочей группе пишет /refund → «Команда пока не готова.».
- /life и /revive работают по-старому.
- Логи bot: Traceback 0.

## 11. Запреты
AGENT-BRIEF §3. Не менять: docs/architecture/**, .github/**, apps/api/**, миграции, app.py, config.py, life*.py, revive*.py, panel_registry.py, panel_store.py.
Не добавлять операции в OPERATIONS. Не менять формулу ключа, порядок SQL в _execute и тексты, кроме одной новой константы.
Не писать в логи tg_user_id, pid, номер, params и текст Notice.

## 12. Готово, когда
Я1–Я4 сделаны по разделу 7; тесты раздела 9 есть; задеты только четыре места списка; check bot и CI зелёные; РЕВЬЮЕР без блокеров.

## 13. Оценка
Оценку даёт ШТАБ. Известные основания:
- DESIGNER «Задетые тесты» п.4: +60–100 за файл списка; файлов 2 → +120–200.
- STATE: bot-pause-move-1 #374 — Sonnet, факт 215. Насколько задача похожа, не проверено.
Часы Автора: основания в прочитанных файлах нет.

## 14. РЕВЬЮЕР и исполнитель — предложение, решает ШТАБ
- РЕВЬЮЕР: да. Меняется общий слой исполнения и аудита Панели, доступ к которому держится на роли (B-3).
- Смотреть: отправку строго после COMMIT; ошибку отправки, которая не должна выглядеть как «не выполнено»; событие без аудита; ID в логах; отказ без цели.
- Исполнитель: Агент. Правки точечные, а пакет КОДЕРА потребовал бы переписать целиком 6 файлов, ≈ 96 КБ.
