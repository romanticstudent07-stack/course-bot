# pause-move-1 — исследование: «Перенести паузу» (02 П.7) и «Дополнительная пауза» (02 П.9)
Окно ИССЛЕДОВАНИЕ, З1. Hash main d9ec102 (полный — в старте окна). Правило К — docs/process/CANON-CHECK.md.
Запись «файл@d9ec102» — файл по этому hash. День 6, ban_mod и Панель не трогаем (указание ШТАБа).

## 1. Канон и решения (К-2)
| Источник | Что сказано |
|---|---|
| docs/decisions/DECISIONS.md@d9ec102 Р-6а, Р-20 | одна пауза на Этап, не дольше 7 дн.; не больше 14 дн. за годовой цикл; между паузами не меньше 24 ч |
| docs/decisions/R-2026-11-15.md@d9ec102 §1 В3 | /pause_grant — Панель (PLAN §5 п.16) |
| R-2026-11-15.md §2 А3 | пауза относится к Этапу, где началась; отменённая до старта не считается; досрочный выход возвращает дни в бюджет |
| docs/decisions/R-2026-11-26.md@d9ec102 §1 | пауза только в Mini App; «Перенести» и «Дополнительная пауза» — отдельная задача api + miniapp; §3 п.16–17 свёрнуты в пункт «Пауза» |
| R-2026-11-26.md §7 | экран паузы: две полосы (бюджет, ход паузы) |
| docs/architecture/02-access-lives-pause.md@d9ec102 П.1 | начало «с завтра или отложенно», срок до 7; уточнение 21.11: дата сама не сдвигается, новая дата — новое подтверждение участника |
| 02 П.3 | пауза начинается в 00:00 по поясу; горящий сегодняшний дедлайн не спасает |
| 02 П.7 | «отменить или перенести паузу самостоятельно в любое время. Перенос — максимум на 2 дня, с алертом Автору. Перенос — это правка уже взятой паузы (доп.опция), он НЕ добавляет новую паузу» |
| 02 П.8 | лимит тратится в момент запуска паузы |
| 02 П.9 | после израсходования лимита сообщить «пауза потрачена» и предложить запросить доп.; только с подтверждения Автора; /pause_grant (Блок 17) |
| 02 YAML pause.reschedule | allowed_shift_max: 2; consumes_limit: false; alerts_author: true |
| docs/architecture/debt/02-C5-forward-events.md@d9ec102 Р-C5.2 | pause_reschedule — правка атрибутов, не новый переход; extra_pause — pause_start с атрибутом, не новое событие; идемпотентно, гонка → silent_noop |
Канон молчит: от какой даты считать 2 дня; в какую сторону сдвиг; сколько переносов; перенос активной паузы; канал алерта П.7. Тексты алерта и экранов — заглушки до 0-Б. normative/I2-wave-b.md не открыт (бюджет окна).

## 2. (а) Правила переноса
| Вопрос | Ответ | Основание |
|---|---|---|
| От чего 2 дня | канон молчит | 02 П.7 → В1 |
| Сколько раз | канон молчит | 02 П.7 → В2 |
| Запланированная пауза | можно | 02 П.7 |
| Активная пауза | неясно: «в любое время» + «правка взятой паузы» | 02 П.7 → В3 |
| Сторона сдвига сейчас | только позже: API ставит начало всегда на ближайшие 00:00 (завтра), раньше нельзя | routers/pause.py@d9ec102 _bounds; 02 П.1, П.3 |
| Окно переноса сейчас | от заявки до 00:00 старта (меньше 24 ч) | там же |
| Лимит Этапа | не тратит | 02 YAML consumes_limit: false |
| Бюджет 14 дней | длина не меняется → дни не меняются; бюджет применяет проектор, не API | pause_ops.py@d9ec102 docstring |
| Проверки при старте | после переноса часы заново зовут start_refusal: gap_24h, stage_taken, no_budget, годовщина roll_cycle | pause_ops.py@d9ec102 _plan_start |
| Перенос через границу Этапа | пауза относится к Этапу старта | R-2026-11-15 §2 А3 |
| Алерт Автору | обязателен (П.7); получатель — Автор, как алерты П.2; канал и текст — не проверено (API не пишет outbox) | 02 П.2, П.7; routers/pause.py docstring «Права» |

## 3. (б) П.9 без Панели
- Экран «пауза потрачена»: GET /pause уже отдаёт refusal = stage_taken (routers/pause.py@d9ec102 read_status), API менять не нужно. Текст — заглушка.
- Запрос доп. паузы (кнопка): новый эндпоинт, событие и алерт Автору — можно без Панели (В4).
- Выдача /pause_grant, атрибут extra у pause_start (Р-C5.2) и обход stage_taken — ядро Панели (PLAN §5 п.16–18). Миграция, если нужна, — там.
- Касается ли П.9 исчерпания 14 дней (no_budget) — канон 02 молчит; I2 не открыт → окну Панели.

## 4. (в) Что есть в коде
| Что | Где | Факт |
|---|---|---|
| GET /pause | apps/api/app/routers/pause.py@d9ec102 | бюджет, открытая пауза, can_request, refusal (already_open или причина start_refusal), start_date; замок не берёт |
| POST /pause/request | там же | 1..7 дн., начало завтра 00:00; X-Client-Op-Id UUID4; ключ pause_request:{pid}:{op} с params_hash; другая сверка → 409 IDEMPOTENCY_CONFLICT + security_events; start_date_passed → 409 PAUSE_REFUSED |
| POST /pause/cancel, /pause/resume | там же | тело pause_id; ключ pause_op:{pid}:{op} с target_hash; маркер pause_cancel / pause_resume:{pid}:{pause_id}; ключ часов pause_start / pause_end есть → 409; события pause_cancel, pause_ended {reason: by_participant} |
| Замок | там же active_pid_locked; pause_ops.py@d9ec102 process_one | participant:pid, одна транзакция; у часов lock_timeout 5s |
| Права app_api | routers/pause.py@d9ec102 docstring | participant_pauses — INSERT и SELECT, UPDATE нет; participant_events — только INSERT; idempotency_keys — SELECT, INSERT; outbox — нет |
| Статусы | там же; pause_ops.py | API пишет requested; часы стартуют requested и approved при start_at ≤ now; кто ставит approved — не проверено |
| Защита от старта по старой дате | pause_ops.py@d9ec102 plan | проектор не догнал pid (life_ops._PENDING_EVENT) → пропуск тика |
| Правила | apps/api/app/pause_rules.py@d9ec102 | pause_days: границы 00:00, 1..7; порядок start_refusal; REFUSAL_REASONS |
| Mini App | apps/miniapp/src/components/pause.ts@d9ec102 | request / cancel / resume через очередь (pauseQueue, PauseOpKind); тексты бизнес-409 |
Переноса и доп. паузы нет: ни эндпоинта, ни события, ни ключа (по трём файлам api и pause.ts).

Блокеры:
- Б1. UPDATE у app_api нет → перенос = событие pause_rescheduled, даты правит проектор (PROJECTOR_VERSION + 1).
- Б2. API не читает participant_events → один перенос считаем маркером pause_reschedule:{pid}:{pause_id}; несколько переносов в сумме до 2 дней → колонка, миграция 0023 (номер раздаёт ШТАБ).
- Б3. CHECK на participant_events.kind и idempotency_keys.kind — не проверено (миграции не читались).
- Б4. Путь алерта Автору (бот, #259) — не проверено.

## 5. (г) Задачи до 18.12
| id | Область | Что | Файлы (сверить в окне КАРТОЧКИ) | БД |
|---|---|---|---|---|
| pause-move-1a | api + проектор, Opus | POST /pause/reschedule {pause_id, start_date}, X-Client-Op-Id; шаги как cancel: замок → ключ pause_op (action reschedule + дата) → статус requested или approved → нет ключа часов pause_start → маркер → новая дата в пределах правила В1 → событие pause_rescheduled {pause_id, start_at, planned_end_at} → алерт; проектор меняет даты | routers/pause.py, day_keys.py, projector.py, тесты pause, projector, day_keys | В1-А и В2-А — нет; В2-Б — 0023 |
| pause-move-1b | miniapp, Sonnet, после 1a | «Перенести» +1 или +2 дня; вид операции reschedule; экран «пауза потрачена» при stage_taken | pause.ts, pauseQueue.ts, pauseQueueStore.ts, pauseSend.ts, api/client.ts, экран паузы | нет |
| pause-move-1c | api, Sonnet, только при В4-А | POST /pause/extra-request → событие + алерт; повтор — по ключу | routers/pause.py, day_keys.py, тесты | нет |
Задетые тесты (правило Т, искать в окне КАРТОЧКИ): apps/api/tests/test_day_current.py::test_kinds_and_ttl (новый вид ключа); тесты списка kinds и PROJECTOR_VERSION проектора; tests/test_pause_ops.py (константы событий).

## 6. (д) Вопросы Автору
В1. От какой даты считать 2 дня переноса?
А — от даты начала в заявке, только позже, на 1 или 2 дня, длина паузы та же (плюс: просто, без миграции). Б — разрешить и раньше (минус: сейчас начало всегда завтра, раньше некуда). Мнение: А.
Канон: проверено 02 П.1, П.3, П.7, YAML reschedule; R-2026-11-15 §2 А3 — молчит.

В2. Сколько раз можно переносить одну паузу?
А — один раз (маркер, без миграции). Б — несколько, в сумме не больше 2 дней (нужна миграция 0023 и больше кредитов). Мнение: А.
Канон: проверено 02 П.7, YAML reschedule; 02-C5 Р-C5.2 — молчит.

В3. Можно ли переносить идущую паузу?
А — нет, только до старта; из идущей есть «Продолжить» (плюс: бюджет и предел 7 дней не задеты). Б — да, как сдвиг конца до 2 дней (минус: по сути продление; тратит бюджет; упирается в 7 дней). Мнение: А.
Канон: проверено 02 П.7, П.6, П.8 — неясно: «перенести паузу … в любое время» и «Перенос — это правка уже взятой паузы».

В4. Что из П.9 делать до Панели?
А — экран «пауза потрачена» и кнопка «Запросить дополнительную» с алертом Автору (минус: выдать паузу Автор сможет только после Панели, участник ждёт). Б — только экран с текстом-заглушкой «напишите в Помощь», кнопку — вместе с Панелью. Мнение: Б.
Канон: проверено 02 П.9, R-2026-11-15 §1 В3, R-2026-11-26 §1 — молчит, что делать с запросом до /pause_grant.

## 7. Надо дочитать (окно КАРТОЧКИ)
- apps/api/app/projector.py — ветки пауз, список kinds, PROJECTOR_VERSION (Б1).
- apps/api/app/day_keys.py — TTL_BY_KIND, ключи pause_* (общий список).
- миграции 0018_pauses и 0007 — CHECK на kind (Б3).
- бот: путь алерта заявки паузы, #259 (Б4).
- docs/architecture/normative/I2-wave-b.md — reschedule и extra_pause в И2.
- apps/miniapp/src: pauseQueueStore.ts, pauseSend.ts, api/client.ts, экран паузы.

## 8. Прочитано
| Путь | КБ | Главный факт |
|---|---|---|
| docs/process/DESIGNER.md | 22,0 | ИССЛЕДОВАНИЕ: файл целиком и вопросы в З1 |
| docs/process/PACK.md | 12,7 | формат пакета, метка конца есть |
| docs/STATE.md | 20,3 | дальше по плану: перенос и доп. пауза — ИССЛЕДОВАНИЕ |
| AGENT-BRIEF.md | 17,1 | запреты; Панель не переносить в Mini App |
| docs/decisions/DECISIONS.md | 8,2 | Р-6а: одна пауза на Этап, 7 и 14 дн., 24 ч |
| docs/process/CANON-CHECK.md | 4,9 | К-4: вопрос только со строкой «Канон:» |
| docs/decisions/R-2026-11-26.md | 10,3 | пауза только в Mini App; перенос и доп. — api + miniapp |
| docs/decisions/R-2026-11-15.md | 15,5 | /pause_grant — Панель; пауза относится к Этапу старта |
| docs/architecture/02-access-lives-pause.md | 20,4 | П.7: до 2 дней, алерт, не новая пауза |
| docs/architecture/debt/02-C5-forward-events.md | 3,3 | reschedule — правка; extra — pause_start с атрибутом |
| apps/api/app/pause_ops.py | 17,4 | часы не стартуют, пока проектор не догнал pid |
| apps/api/app/pause_rules.py | 7,2 | границы 00:00, 1..7; порядок отказов |
| apps/api/app/routers/pause.py | 32,4 | 4 маршрута; UPDATE у app_api нет |
| apps/miniapp/src/components/pause.ts (по необходимости) | 10,2 | очередь операций request, cancel, resume — нужен вид экрана для 1b |
Итого ≈ 202 КБ: лимит 200 КБ превышен на ≈ 2 КБ из-за файла по необходимости.
