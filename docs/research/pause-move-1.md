# pause-move-1 — исследование: «Перенести паузу» (02 П.7) и «Дополнительная пауза» (02 П.9)
Окно ИССЛЕДОВАНИЕ, З1 + З2 (ответы Автора и замечания ШТАБа 07.12). Hash main d9ec102 (полный — в старте окна). Правило К — docs/process/CANON-CHECK.md.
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
| docs/architecture/normative/I2-wave-b.md@d9ec102 | по git grep ШТАБа (reschedule, перенос, extra_pause, дополнительн, pause_grant) переноса паузы нет: стр. 496 — только ключ user_pause_grant, стр. 641 — заголовок «ЯВНЫЕ ПЕРЕНОСЫ В И3/И4» (не пауза). Источник — вывод Git Bash ШТАБа, файл не читался |
Канон молчал: от какой даты считать 2 дня, сколько переносов, перенос активной паузы — закрыто ответами В1–В3 (§6). Не закрыто: канал алерта П.7. Тексты алерта и экранов — заглушки до 0-Б.

## 2. (а) Правила переноса
| Вопрос | Ответ | Основание |
|---|---|---|
| От чего 2 дня | только вперёд: +1 или +2 дня от даты начала в заявке; длина паузы та же | В1 = А [решил ШТАБ К-5, Автор ОК 07.12] |
| Сколько раз | одну паузу — один раз; защита — маркер pause_reschedule:{pid}:{pause_id}, без миграции | В2 = А [решил ШТАБ К-5, Автор ОК 07.12] |
| Активная пауза | нельзя: переносится только пауза, которая ещё не началась (нет ключа часов pause_start); у идущей — «Продолжить» и «Отменить» | В3 = А [решил ШТАБ К-5, Автор ОК 07.12] |
| Запланированная пауза | можно: статус requested или approved, ключа часов pause_start нет, маркера переноса нет | 02 П.7; В2, В3 |
| Окно переноса сейчас | от заявки до 00:00 старта (меньше 24 ч): API ставит начало всегда на ближайшие 00:00. Факт показан Автору 07.12, решено делать по канону | routers/pause.py@d9ec102 _bounds; 02 П.1, П.3 |
| Лимит Этапа | не тратит | 02 YAML consumes_limit: false |
| Бюджет 14 дней | длина та же → дни не меняются; бюджет применяет проектор, не API | pause_ops.py@d9ec102 docstring |
| Проверки при старте | после переноса часы заново вызывают start_refusal: gap_24h, stage_taken, no_budget, годовщина roll_cycle | pause_ops.py@d9ec102 _plan_start |
| Перенос через границу Этапа | пауза относится к Этапу старта | R-2026-11-15 §2 А3 |
| Алерт Автору | обязателен (П.7); получатель — Автор, как алерты П.2; канал и текст — не проверено (API не пишет outbox) | 02 П.2, П.7; routers/pause.py docstring «Права» |

## 3. (б) П.9 без Панели
- Делаем сейчас (В4 = Б): пауза Этапа потрачена (GET /pause отдаёт refusal = stage_taken, routers/pause.py@d9ec102 read_status) → экран-заглушка «пауза потрачена — напишите в Помощь». API не меняется; текст — заглушка до 0-Б.
- Ядро Панели (PLAN §5 п.16–18): кнопка «Запросить дополнительную» с эндпоинтом, событием и алертом Автору; выдача /pause_grant; атрибут extra у pause_start (Р-C5.2); обход stage_taken; вопрос, касается ли П.9 исчерпания 14 дней (no_budget). Миграция, если нужна, — там.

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
- Б2. Один перенос (В2 = А) — маркер pause_reschedule:{pid}:{pause_id} в idempotency_keys, миграции нет.
- Б3. CHECK на participant_events.kind и idempotency_keys.kind — не проверено (миграции не читались).
- Б4. Путь алерта Автору (бот, #259) — не проверено.

## 5. (г) Задачи до 18.12
| id | Область | Что | Файлы (сверить в окне КАРТОЧКИ) | БД |
|---|---|---|---|---|
| pause-move-1a | api + проектор, Opus | POST /pause/reschedule {pause_id, start_date}, X-Client-Op-Id; шаги как у cancel: замок → ключ pause_op (action reschedule + дата) → статус requested или approved → нет ключа часов pause_start → нет маркера pause_reschedule → новая дата = дата начала +1 или +2 → маркер → событие pause_rescheduled {pause_id, start_at, planned_end_at} → алерт; проектор сдвигает start_at и planned_end_at | routers/pause.py, day_keys.py, projector.py, тесты pause, projector, day_keys | нет |
| pause-move-1b | miniapp, Sonnet, после мержа 1a | кнопка «Перенести» (+1 / +2 дня; видна только до начала паузы и пока маркера переноса нет); вид операции reschedule в очереди; экран-заглушка при stage_taken | pause.ts, pauseQueue.ts, pauseQueueStore.ts, pauseSend.ts, api/client.ts, экран паузы | нет |
Задетые тесты (правило Т, искать в окне КАРТОЧКИ): apps/api/tests/test_day_current.py::test_kinds_and_ttl (новый вид ключа); тесты списка kinds и PROJECTOR_VERSION проектора; tests/test_pause_ops.py (константы событий).
Как Mini App узнает, что маркер уже есть (поле в GET /pause), — решить в карточке 1a.

## 6. (д) Ответы
Метка К-6: [решил ШТАБ К-5, Автор ОК 07.12]. Вопросов к Автору нет.
1. В1 = А: перенос только вперёд, на +1 или +2 дня от даты начала в заявке; длина паузы та же.
2. В2 = А: одну паузу можно перенести один раз. Защита — маркер pause_reschedule:{pid}:{pause_id}, без миграции.
3. В3 = А: переносить можно только паузу, которая ещё не началась (нет ключа часов pause_start). Идущую паузу не переносить: для неё есть «Продолжить» и «Отменить».
4. В4 = Б: если пауза Этапа потрачена (refusal = stage_taken), участник видит экран-заглушку «пауза потрачена — напишите в Помощь». Кнопку «Запросить дополнительную» и /pause_grant делаем вместе с ядром Панели (PLAN §5 п.16–18). Задача pause-move-1c убрана.

## 7. Надо дочитать (окно КАРТОЧКИ)
- apps/api/app/projector.py — ветки пауз, список kinds, PROJECTOR_VERSION (Б1).
- apps/api/app/day_keys.py — TTL_BY_KIND, ключи pause_* (общий список).
- миграции 0018_pauses и 0007 — CHECK на kind (Б3); если CHECK есть и требует миграцию — сказать ШТАБу до карточки.
- бот: путь алерта заявки паузы, #259 (Б4); канал и текст алерта П.7 — заглушка; если пути алерта нет, сказать ШТАБу до карточки.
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
Итого ≈ 202 КБ: лимит 200 КБ превышен на ≈ 2 КБ из-за файла по необходимости (ШТАБ принял, К-5). З2: новых файлов не читалось.
