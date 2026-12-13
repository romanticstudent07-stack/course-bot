# bot-pause-move-1 — алерт Автору о переносе паузы (бот)

## 1. Паспорт
- id: bot-pause-move-1 · заголовок PR: «bot-pause-move-1: алерт Автору о переносе паузы (02 П.7)» · ветка исполнителя: feat/bot-pause-move-1.
- Область bot. Исполнитель — КОДЕР (0 кр.) или Агент Sonnet: выбирает ШТАБ. Ветка карточки: docs/tasks-bot-pause-move-1. Hash main: b47ec39.
- Зависит от: pause-move-1a1, миграции 0023, pause-move-1a2 — все в main. Миграции нет. Выкат — раздел 10.
- Основание: docs/tasks/pause-move-1a1.md §15; docs/research/pause-move-1.md §1–§2. Правило К — docs/process/CANON-CHECK.md. Сначала прочитай docs/decisions/DECISIONS.md целиком.
- Метки К-6: [канон §] · [решил ШТАБ К-5] · [по коду @b47ec39] · [решение окна].

## 2. Цель
Участник перенёс паузу (api пишет маркер pause_reschedule, проектор v10 меняет start_at и planned_end_at).
Наблюдатель пауз видит маркер и шлёт Автору в админ-тему ОДИН алерт с новыми первым и последним днём.
Алерт уходит только после того, как проектор применил перенос: тогда даты в строке уже новые.

## 3. Что уже в main (по коду @b47ec39, day_keys.py прочитан ШТАБом целиком; routers/pause.py, projector.py — по git grep ШТАБа)
- api пишет ключ idempotency_keys «pause_reschedule:{pid}:{pause_id}»; формат ключа — day_keys.py:188–190 @b47ec39 [по коду]
  (f"pause_reschedule:{pid}:{pause_id}"). result_ref маркера — новая start_at в ISO UTC (day_keys.py:38–39; routers/pause.py:80, 790).
- Проектор v10 применяет pause_rescheduled: меняет start_at и planned_end_at (projector.py:1510, #371). Миграция 0023 в main.
- bot/pause_watch.py: раз в 60 с WATCH → метки pause.labels_for → по каждой метке KEY_TTL pause_note:{pid}:{pause_id}:{метка} → отправка.

## 4. Канон и решения
Выдержки (через research §1; docs/architecture в этом окне не открывались):
- 02 П.7: «отменить или перенести паузу самостоятельно в любое время. Перенос — максимум на 2 дня, с алертом Автору».
- 02 YAML pause.reschedule: allowed_shift_max: 2; consumes_limit: false; alerts_author: true.
(а) Используются: 02 П.7, YAML pause.reschedule (alerts_author). (б) Противоречий с DECISIONS.md нет.
(в) Правок DOCS нет. (г) Правок канона нет.
Решения:
- Р1. Канал: как алерт AUTO — WORK_GROUP_ID, тема ACCESS_ADMIN_TOPIC_ID, без кнопок [решил ШТАБ К-5, 1a1 §15 — как алерты П.2].
- Р2. Сравнение: строки не сравнивать; result_ref → datetime.fromisoformat → сравнить с row.start_at как aware datetime;
  без пояса или ошибка разбора → метки MOVED нет + WARNING [решил ШТАБ К-5].
- Р3. MOVED — для ЛЮБОГО статуса строки; дубль закрывает ключ pause_note:{pid}:{pause_id}:moved [решил ШТАБ К-5;
  pause.py@b47ec39 docstring «пропущенные статусы не досылаются (Р9), кроме алерта»; 02 П.7, alerts_author: true].
- Р4. Row.moved_ref со значением по умолчанию None; labels_for с прежней подписью [решение окна].
- Р5. Текст — заглушка до 0-Б [DESIGNER: тексты курса — только заглушки].

## 5. ЧТО ПРОЧИТАТЬ (исполнитель)
AGENT-BRIEF.md 17,1 КБ; docs/decisions/DECISIONS.md 8,2; docs/process/CANON-CHECK.md 4,9; эта карточка ≈ 13;
apps/bot/bot/pause.py 9,9; apps/bot/bot/pause_watch.py 6,6; apps/bot/bot/texts.py 18,7; apps/bot/tests/test_pause.py 13,7.
Чтение ≈ 92 КБ (wc -c Автора: файлы @b47ec39, карточка @2a9d14e). outbox.py, apps/api/**, projector, миграции, docs/architecture не открывать.

## 6. Файлы
Изменить: apps/bot/bot/pause.py; apps/bot/bot/pause_watch.py; apps/bot/bot/texts.py; apps/bot/tests/test_pause.py.
Создать и удалить — нет. Миграции нет.

## 7. Механика
7.1 pause.py — WATCH: в конец списка колонок и новый LEFT JOIN (прочие строки запроса — как есть):
    (p.status = 'requested' AND now() < p.start_at) AS open,
      k.result_ref AS moved_ref
    FROM participant_pauses p
    JOIN tg_user_registry r ON r.pid = p.pid
    LEFT JOIN participant_state s ON s.pid = p.pid
    LEFT JOIN idempotency_keys k
      ON k.key = 'pause_reschedule:' || p.pid::text || ':' || p.id::text
key в idempotency_keys уникален (ON CONFLICT (key) в KEY_TTL) → строки WATCH не удваиваются. Только параметры %s, RETURNING нет.
7.2 Права: app_bot на idempotency_keys — SELECT (key, result_ref), INSERT (key, kind, result_ref, ttl) [по коду: pause.py docstring
@b47ec39]. JOIN читает только k.key и k.result_ref; «k.*» не писать. Ключи pause_note уже пишутся через KEY_TTL.
7.3 Row: последним полем после open — moved_ref: str | None = None. tick строит pause.Row(*raw) из 11 колонок — правки нет.
7.4 Метка: MOVED = "moved" рядом с AUTO. В _STATUS_LABELS не добавлять.
7.5 Новая чистая функция moved_applied(row) -> bool:
    moved_ref is None → False;
    parsed = datetime.fromisoformat(row.moved_ref); ValueError или TypeError → WARNING, False;
    parsed.tzinfo is None или parsed.utcoffset() is None → WARNING, False;
    иначе return _aware(row.start_at) == parsed  (оба aware: == сравнивает моменты, +03:00 и +00:00 совпадают).
WARNING: «pause: moved — result_ref не разобран (%s)» с именем класса ошибки или «naive»; без pid, ключа и дат.
Известный минус: битый result_ref даёт WARNING на каждом тике, пока строка в окне 10 дней (маркер пишет только api).
7.6 labels_for(row, n, decided) — подпись прежняя. Текущее тело — в _status_labels(row, n, decided) без изменений логики;
labels_for возвращает _status_labels(...) + [MOVED], если moved_applied(row). MOVED всегда последняя, для любого статуса (Р3).
7.7 text_for_label: MOVED → texts.PAUSE_MOVED_ALERT.format(who=…, first=…, last=…); who, first, last — так же, как у AUTO
(local_dates строки; даты уже новые, т.к. MOVED только после применения проектором).
7.8 pause_watch._send: условие ветки AUTO → «elif label in (pause.AUTO, pause.MOVED):» — WORK_GROUP_ID,
message_thread_id ACCESS_ADMIN_TOPIC_ID, без reply_markup. _note и tick не меняются (ключ pause_note:{pid}:{pause_id}:moved
через прежний KEY_TTL; rowcount 0 → skip; ошибки — по прежним правилам).
7.9 texts.py, после PAUSE_AUTO_ALERT:
    # bot.pause_moved_alert — {who}, {first}, {last}
    PAUSE_MOVED_ALERT = "[заглушка] Пауза {who} перенесена: с {first} по {last}."
7.10 Docstring:
- pause.py: фразу «пропущенные статусы не досылаются (Р9), кроме алерта» заменить на «пропущенные статусы не досылаются (Р9),
  кроме алертов (auto, moved)»; добавить: «moved — маркер pause_reschedule есть и start_at == result_ref (проектор применил)».
- pause_watch.py: в п.2 после «auto — алерт Автору туда же» дописать «; moved — алерт о переносе туда же, без кнопок».

## 8. Задетые тесты (правило «Т»)
- apps/bot/tests/test_pause.py::test_all_pause_texts_are_stubs — общий список PAUSE_ сверяется целиком:
  «assert len(names) == 17» → «assert len(names) == 18».
- Строки 99, 183, 306 (conn.sqls() == [WATCH, KEY_TTL] и ответ db() по WATCH) — правок не требуют: сравнение идёт с тем же
  импортированным именем WATCH, не с текстом SQL. _assert_no_returning — не задет (RETURNING в WATCH нет).
- Хелпер row() — правок не требует: moved_ref имеет значение по умолчанию None. Для новых тестов можно добавить
  необязательный параметр moved=None, передаваемый последним полем.
Другие тест-файлы бота: не ожидается (сверка ШТАБа git grep до промпта). Упал тест вне списка — не чинить, «тест X вне списка» в ИТОГ.

## 9. Новые тесты (в test_pause.py, без сети и Postgres)
Данные: START2 = START + 1 день, END2 = END + 1 день, REF = "2026-11-20T21:00:00+00:00" (= START2 в UTC).
a) moved_applied: moved_ref None → False.
b) start_at = START2 (UTC), REF → True.
c) start_at = 21.11.2026 00:00 с поясом +03:00, REF «+00:00» → True (тот же момент).
d) start_at = START (проектор ещё не применил), REF → False.
e) REF без пояса «2026-11-20T21:00:00» → False + WARNING (caplog, логгер bot.pause).
f) мусор «not-a-date» → False + WARNING.
g) labels_for с переносом: requested → [requested, moved]; approved → [approved, moved];
   active без решения → [auto, active, moved]; cancelled → [cancelled, moved]; маркер есть, не применён → без moved.
h) tick, approved + перенос применён: conn.sqls() == [WATCH, KEY_TTL, KEY_TTL]; второй ключ
   (f"pause_note:{PID}:{PAUSE_ID}:moved", "pause_note", "moved"); второе сообщение: chat_id GROUP, message_thread_id TOPIC,
   без reply_markup, text == texts.PAUSE_MOVED_ALERT.format(who="#004408", first="21.11", last="23.11").
i) tick, ключ moved уже есть (key_rowcount=0): counts["skip"] == 2, bot.sent == [].
j) «LEFT JOIN idempotency_keys» и «k.result_ref» есть в WATCH.
Тесты со значениями START / END без moved не меняются.

## 10. Живые проверки (сервер Автора)
Только после выката 1a1 + 0023 + 1a2 + этот bot одним шагом (очередь выката, PLAN §4). Аккаунт — метка А2.
Перенос делается кнопкой Mini App (pause-move-1b); 1b не выкачен — проверки 2–4 ждут его выката.
1. Бот запущен, в логах нет ошибок наблюдателя.
2. А2: заявка на паузу → перенос +1 день до старта. В течение 1–2 мин после применения проектором в админ-теме —
   одно сообщение-заглушка «перенесена: с … по …» с новыми датами, без кнопок.
3. Через 3 мин повтора нет.
4. В логах бота нет «moved — result_ref не разобран».
Имён, username и реальных ID в отчёт не писать.

## 11. Запреты
participant_pauses и participant_state бот не пишет; новых прав и миграций нет; тексты — только заглушки;
логи без tg_user_id, pid, short_no и дат; .github/**, docs/architecture/** не трогать; новых зависимостей нет.

## 12. Критерии готовности
Разделы 7–9 выполнены; check bot зелёный; в PR — прочитанные файлы и каждое отличие от карточки.

## 13. Оценка
Ставит ШТАБ.

## 14. РЕВЬЮЕР
Нет: initData, 18+, согласия, rate-limit, роли/GRANT и оплату задача не трогает.

## 15. Следующие
pause-move-1b (miniapp) — по 1a1 §15. Живая проверка этой задачи (§10 п.2–4) — после выката 1b.
