# bot-pause-who-1 — who() при NULL short_no: карточка паузы не зацикливается (долг #259)

## 1. Паспорт
- id: bot-pause-who-1. Заголовок PR Агента: «bot-pause-who-1: who() при NULL short_no (долг #259)».
- Ветка Агента: fix/bot-pause-who-1. Режим: Р1, Агент Sonnet 5 (SHTAB-DEBTS §0, 27.11: мелочи кода — Sonnet, пока кредиты сгорают 18-го). Зависит от: нет. Хэш сверки: main 24aafcf. Карточку пишет ШТАБ (SHTAB §3-Б: одна область, 2 файла).

## 2. Цель
- Долг SHTAB-DEBTS-2 §7 (дословно): «Долги #259: заглушка «(UTC) … по вашему поясу»; who() при NULL short_no и типы start_at/planned_end_at — не проверено.»
- По коду @24aafcf: pause.who(short_no) = f"#{int(short_no):06d}" → при None TypeError. Вызов — в text_for_label для меток requested, auto, moved; pause_watch._note ловит прочую ошибку отправки как временную → _Retry → ROLLBACK ключа → повтор каждый тик (60 с), WARNING «не отправлено, повтор (TypeError)», карточка Автору не уходит никогда.
- NULL short_no бот уже допускает: outbox._group_who («—»), card_handlers.py:78/91/103, outbox.py:436.
- Не делаем: заглушка PAUSE_USER_ENDING «(UTC) … по вашему поясу» — текст (К-4 в), отдельно; типы start_at/planned_end_at — _aware уже приводит naive к UTC, долг снят. [ШТАБ-тех, К-5]

## 3. Решения
- Р1 who(None) → «#—» (как _group_who в outbox: num «—»). Иначе — как сейчас «#NNNNNN». [ШТАБ-тех, К-5]
- Р2 Row.short_no: int | None (аннотация). [ШТАБ-тех]
- Р3 Тексты, SQL, pause_watch — без изменений.

## 4. Выдержки (pause.py@24aafcf, прочитан ШТАБом целиком)
- A1 = «    short_no: int» (поле Row) — строка целиком, 1 раз.
- A2 = «def who(short_no: int) -> str:» — 1 раз; сразу за ней A3 = «    return f"#{int(short_no):06d}"» — 1 раз.
- tests/test_pause.py: помощники row(), db(), FakeBot, _tick; константы SHORT = 4408, PAUSE_ID; импорты pause, texts — есть. Последняя строка файла — «        assert getattr(texts, name).startswith("[заглушка]"), name».

## 5. ЧТО ПРОЧИТАТЬ и 6. Файлы
- Читать: карточку, AGENT-BRIEF.md, docs/decisions/DECISIONS.md, docs/process/CANON-CHECK.md, apps/bot/bot/pause.py (11 324 Б), apps/bot/tests/test_pause.py. pause_watch.py, outbox.py, texts.py — не читать.
- Изменить (от apps/bot/): bot/pause.py, tests/test_pause.py. Скрипт вне репо: /home/user/webapp/.tmp/bot_pause_who_1.py (редактором, не heredoc).
- 7. Контракт и 8. БД — не меняются.

## 9. Скрипт
Пути — от apps/bot/. Якорь — строка файла целиком. Блоки 9.1–9.3 — с отступом markdown 4 пробела: строку брать без первых 4 пробелов, пустые — пустыми.
Проверки до любой записи; провал → print(<текст>), exit 1, ни один файл не меняется: (а) A1, A2, A3 — каждый ровно 1 раз в bot/pause.py как строка целиком, иначе print("A<n>: <число>"); (б) строка после A2 — A3, иначе print("A2+1"); (в) оба файла кончаются ровно одним "\n", иначе print("конец: <путь>").
- bot/pause.py: A1 — заменить 9.1; A2 и A3 (две строки) — заменить 9.2.
- tests/test_pause.py: в конец — две пустые строки и 9.3, файл кончается одним "\n".
Записать файлы; print("правок: 3"). Запуск из корня репо.

9.1 — вместо A1:

        short_no: int | None

9.2 — вместо A2 и A3:

    def who(short_no: int | None) -> str:
        """«#NNNNNN»; short_no нет (NULL в tg_user_registry) → «#—», как подпись outbox (_group_who)."""
        return "#—" if short_no is None else f"#{int(short_no):06d}"

9.3 — в конец tests/test_pause.py:

    # --- short_no нет (bot-pause-who-1, долг #259) ---

    def test_who_without_short_no():
        assert pause.who(None) == "#—"
        assert pause.who(SHORT) == "#004408"


    def test_tick_card_without_short_no_sent_not_retried():
        conn = db(watch_rows=[row("requested")._replace(short_no=None)])
        bot = FakeBot()
        counts = _tick(conn, bot)
        assert counts["sent"] == 1 and counts["retry"] == 0
        (msg,) = bot.sent
        assert msg["text"] == texts.PAUSE_CARD.format(who="#—", first="20.11", last="22.11", days=3)

Цели: bash tools/check.sh bot — оба теста без БД, должны пройти в sandbox. CI Агент не ждёт (А-CI).
Стоп (в ИТОГ, не чинить): скрипт вышел с кодом 1; тест упал — код сверх 9.1–9.2 не трогать, тест не подгонять; одна ошибка дважды.

## Задетые тесты (правило «Т»)
- Не ожидается: who() с int даёт то же «#NNNNNN» (test_tick_key_inserted_send_commit, test_tick_active_not_decided_sends_auto_alert, test_tick_moved_sends_author_alert ждут «#004408»); тексты не меняются (test_all_pause_texts_are_stubs — 18).

## 10. Живые проверки — нет; бот перевыкатывается в общей очереди (PLAN §4).
## 11. Запреты — AGENT-BRIEF §3; pause.py сверх 9.1–9.2, pause_watch.py, outbox.py, texts.py, SQL, прочие тесты и строки; новый помощник; sleep, потоки, реальные ID, heredoc, ожидание CI.
## 12. Готово — «правок: 3»; check.sh bot зелёный, оба новых теста passed; в diff только 3 правки §9 (+≈17 / −3).
## 13. Оценка — Sonnet 5: 120–200 кредитов, стоп 300. Основание: §9 ≈ 20 строк, 2 файла; факт Sonnet: tests-debt-4 #390 120–200 / 188 (5 правок, 2 файла), tests-debt-2 #385 120–200 / 179 (У12). Часы Автора — промпт и мерж.
## 14. РЕВЬЮЕР — нет: одна чистая функция, тест без БД.

## Канон и решения
- (а) Подпись участника для Автора — Р-15 (DECISIONS); формат «#NNNNNN» и «—» при отсутствии номера — по коду outbox._group_who (К-2 п.5, «как сейчас»). Канон о NULL short_no в алерте паузы — не проверено; решение «#—» — ШТАБ-тех (К-5), по образцу outbox.
- (б) Противоречий нет. (в) —. (г) Правок канона нет.
