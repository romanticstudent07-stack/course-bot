# pause-move-1a1 — API «Перенести паузу» (без проектора)

## 1. Паспорт
- id: pause-move-1a1 · заголовок PR: «pause-move-1a1: POST /pause/reschedule и can_reschedule (api)» · ветка Агента: feat/pause-move-1a1.
- Режим Р1, Агент — Opus 5.5 (research §5). Ветка карточки: docs/tasks-pause-move-1a1. Hash main: 5b5e650.
- Зависит от: правки DOCS-контракта и sync (раздел 4, (в)) — до промпта Агенту. Миграции нет.
- Следующая: pause-move-1a2 (проектор + миграция GRANT) — начинать после мержа этой. Выкат — только вместе (раздел 10).
- Основание: docs/research/pause-move-1.md §2, §5, §6. Правило К — docs/process/CANON-CHECK.md. Сначала прочитай docs/decisions/DECISIONS.md целиком.
- Метки К-6: [канон §] · [Автор ОК 07.12, решил ШТАБ К-5] · [решил ШТАБ К-5] · [по коду @5b5e650] · [решение окна].

## 2. Цель
Участник в Mini App переносит ещё не начавшуюся паузу вперёд на 1 или 2 дня. api проверяет правила и одним commit
пишет событие pause_rescheduled, маркер pause_reschedule и ключ pause_op. Даты в participant_pauses меняет проектор
(задача 1a2). GET /pause получает поле can_reschedule для кнопки Mini App (задача 1b).

## 3. Решения Автора (дословно, research §6; метка [Автор ОК 07.12, решил ШТАБ К-5])
- В1 = А: «перенос только вперёд, на +1 или +2 дня от даты начала в заявке; длина паузы та же».
- В2 = А: «одну паузу можно перенести один раз. Защита — маркер pause_reschedule:{pid}:{pause_id}, без миграции».
- В3 = А: «переносить можно только паузу, которая ещё не началась (нет ключа часов pause_start)».
- Р-6а (DECISIONS): «одна на Этап, не дольше 7 дн.; не больше 14 дн. за годовой цикл; между паузами ≥ 24 ч» — перенос не меняет.

## 4. Выдержки архитектуры (через research §1; docs/architecture в этом окне не открывались)
- 02 П.7: «отменить или перенести паузу самостоятельно в любое время. Перенос — максимум на 2 дня, с алертом Автору.
  Перенос — это правка уже взятой паузы (доп.опция), он НЕ добавляет новую паузу».
- 02 П.3: пауза начинается в 00:00 по поясу участника. 02 П.8: лимит тратится в момент запуска паузы.
- 02 YAML pause.reschedule: allowed_shift_max: 2; consumes_limit: false; alerts_author: true.
- debt/02-C5-forward-events.md Р-C5.2: pause_reschedule — правка атрибутов, не новый переход; идемпотентно, гонка → silent_noop.
Канон и решения: (а) 02 П.3, П.7, П.8, YAML pause.reschedule, Р-C5.2; build/miniapp-api-contract.yaml /pause/cancel (стр. 437),
/pause/resume (стр. 470). (б) Противоречий с DECISIONS.md нет. «silent_noop» на гонку заменён явными 409 (раздел 7) —
решил ШТАБ К-5 по образцу cancel/resume (AD-03/AD-04). (в) Добавить /miniapp/v1/pause/reschedule и поле can_reschedule
в ответ GET /pause по образцу cancel; точный текст правки DOCS готовит ШТАБ (DOCS-PR + sync) до промпта Агенту.
(г) Других правок канона нет. Алерт П.7 (alerts_author) — задача бота, раздел 15.

## 5. ЧТО ПРОЧИТАТЬ (Агент)
AGENT-BRIEF.md 17,1 КБ; docs/decisions/DECISIONS.md 8,2; docs/process/CANON-CHECK.md 4,9; эта карточка;
apps/api/app/routers/pause.py 32,4; apps/api/app/day_keys.py 9,0; apps/api/app/pause_rules.py 7,2;
apps/api/tests/test_pause_api_db.py 23,8; apps/api/tests/test_pause_api.py 4,5; apps/api/tests/test_day_current.py — размер не проверен.
Чтение Агента ≈ 107 КБ + карточка + test_day_current.py. projector.py, pause_ops.py, миграции, apps/bot не открывать.

## 6. Файлы
Изменить: apps/api/app/routers/pause.py; apps/api/app/day_keys.py; apps/api/tests/test_pause_api_db.py;
apps/api/tests/test_pause_api.py; apps/api/tests/test_day_current.py. Создать и удалить — нет.

## 7. Контракт
POST /miniapp/v1/pause/reschedule — роутер тот же, вход и rate_limit общие (main.py), своих лимитов нет.
Заголовок X-Client-Op-Id (UUID4, Annotated[UUID4, Header(alias=CLIENT_OP_ID_HEADER)], как у cancel).
Тело PauseRescheduleIn: pause_id: int = Field(ge=1); shift_days: int = Field(ge=1, le=2). Лишние поля отбрасываются.
Ответы [решил ШТАБ К-5, Ш1–Ш2]:
- 202 AcceptedOut {"status": "accepted"} — принят или повтор того же op с тем же телом;
- 404 PARTICIPANT_NOT_FOUND; 422 VALIDATION_ERROR (нет заголовка, не UUID4, shift_days вне 1..2, pause_id < 1); 503 — как у всех;
- 409 IDEMPOTENCY_CONFLICT — ключ pause_op этого op с другим хешем; security_events с op_kind "pause_reschedule";
- 409 PAUSE_NOT_RESCHEDULABLE — паузы нет / чужая / kind не user / статус не requested|approved / есть ключ pause_start /
  start_at <= now; без аудита, ответ одинаковый (чужие паузы не раскрываются); сообщение: «Паузу уже нельзя перенести.»;
- 409 PAUSE_ALREADY_RESCHEDULED — есть маркер pause_reschedule:{pid}:{pause_id}; без аудита; сообщение: «Паузу уже переносили.».
Тексты сообщений — заглушки до 0-Б; формат detail — _error(...) как у _not_cancellable.
В responses маршрута: 409 «PAUSE_NOT_RESCHEDULABLE / PAUSE_ALREADY_RESCHEDULED / IDEMPOTENCY_CONFLICT», 422, **_COMMON.

Алгоритм reschedule_pause(session, tg_user_id, op_id, pause_id, shift_days, now) → "accepted" | "repeat".
Своя функция: _finish_pause на маркере даёт «repeat», здесь нужен 409. Всё под замком participant:pid, одна транзакция, через _run:
1) pid = active_pid_locked; нет → _released(404).
2) h = _reschedule_hash(pause_id, shift_days): sha256 каноничного JSON {"action": "reschedule", "pause_id", "shift_days"}
   (sort_keys, separators как у _target_hash). _target_hash и _params_hash НЕ менять: старые ключи дадут ложные коллизии.
3) _KEY_HASH_SQL по key_pause_op(pid, op): ключ есть и params_hash == h → commit, "repeat" без проверок;
   != h (в том числе NULL) → raise _OpIdConflict(pid, op, OP_KIND_RESCHEDULE).
4) Новый _RESCHEDULE_TARGET_SQL: SELECT id, status, start_at, planned_end_at WHERE pid AND id AND kind = 'user'.
   Нет или status не в CANCELLABLE → _released(_not_reschedulable()).
5) _KEY_EXISTS_SQL по key_pause_start(pid, id) → есть → тот же 409.
6) _utc(start_at) <= _utc(now) → тот же 409 [решил ШТАБ К-5, Ш3].
7) Новые даты (пояс — _state(pid).tz, как в request_pause): n = pause_rules.pause_days(start_at, planned_end_at, tz);
   new_start = 00:00 местной даты start_at + shift_days; new_end = 00:00 местной даты planned_end_at + shift_days
   (datetime.combine(..., time(0, 0), tzinfo=day_clock.zone(tz)) → UTC, как _bounds). pause_days(new_start, new_end, tz) == n.
   ValueError на любом шаге (например, пояс сменился после заявки) → logger.warning с именем класса, тот же 409 PAUSE_NOT_RESCHEDULABLE.
8) Маркер: _INSERT_KEY_SQL (ON CONFLICT DO NOTHING RETURNING key), key_pause_reschedule(pid, id), kind KIND_PAUSE_RESCHEDULE,
   ttl TTL_BY_KIND[...], ref = new_start ISO UTC [решил ШТАБ К-5, Ш4]; пусто → _released(_already_rescheduled()).
9) _INSERT_EVENT_SQL: kind EVENT_RESCHEDULED = "pause_rescheduled", at = now, payload — ниже.
10) _insert_op_key(session, pid, op, id, h); commit → "accepted". Маркер, событие и ключ — один commit.
Порядок 4 → 5 → 6 → 7 → 8 фиксирован: начавшаяся пауза с маркером даёт NOT_RESCHEDULABLE.
Константы рядом с прежними: OP_KIND_RESCHEDULE = "pause_reschedule", ACTION_RESCHEDULE = "reschedule", EVENT_RESCHEDULED.
Лог — как у cancel: "pause/reschedule: tg_user_id=%s status=%s"; pid, pause_id, op, tz и даты в лог не писать.
Docstring роутера: дописать маршрут в список и блок «POST /pause/reschedule» с шагами 1–10.

Событие pause_rescheduled — контракт для 1a2 [ШТАБ п.2–3, решение окна]:
payload {"pause_id": <int>, "shift_days": 1|2, "start_at": "<ISO UTC>", "planned_end_at": "<ISO UTC>"};
даты — _utc(x).isoformat() (вид 2026-12-09T21:00:00+00:00); payload.start_at — та же строка, что result_ref маркера.
Применение в 1a2 (здесь НЕ делается): UPDATE participant_pauses SET start_at, planned_end_at WHERE id = pause_id AND pid = pid
события AND kind = 'user' AND status IN ('requested', 'approved'); иначе _skip. app_projector сейчас UPDATE только
(status, stage_no, restart_no, ended_at) (0018_pauses:36, :163) → в 1a2 миграция GRANT UPDATE (start_at, planned_end_at), номер даёт ШТАБ.
Старт по старой дате не грозит: часы пропускают pid, пока проектор не догнал события (pause_ops.plan, life_ops._PENDING_EVENT) [по коду].
До применения 1a2 GET /pause отдаёт старые даты и can_reschedule = false (маркер есть).

GET /pause [решение окна, ШТАБ п.2]: PauseStatusOut + can_reschedule: bool (после can_request). True только если open_row
есть, status в CANCELLABLE, _utc(start_at) > _utc(now), нет ключа key_pause_start и нет маркера key_pause_reschedule;
иначе false. GET по-прежнему без записи и без замка; остальные поля не меняются.

day_keys.py (правило «Общие списки»): KIND_PAUSE_RESCHEDULE = "pause_reschedule"; TTL_PAUSE_RESCHEDULE = "3650 days";
запись в TTL_BY_KIND; key_pause_reschedule(pid, pause_id) → "pause_reschedule:{pid}:{pause_id}"; строка docstring:
«pause_reschedule:{pid}:{pause_id} — пауза перенесена, pause_rescheduled записан; result_ref — новая start_at ISO UTC
(kind pause_reschedule, ttl 3650 days, pause-move-1a1; пишет routers/pause)». В docstring pause_op: «cancel, resume или reschedule».

## 8. БД
Миграции нет [решил ШТАБ, факты @5b5e650]: CHECK на participant_events.kind нет (0005); у idempotency_keys только
key <> '' и ttl > 0 (0007:118–119); security_events.op_kind — «IS NOT NULL AND char_length BETWEEN 1 AND 64» (0022:45–46).
Права app_api хватает: INSERT participant_events, SELECT/INSERT idempotency_keys, INSERT security_events. expected_tables.txt не трогать.

## 9. Тесты
Задетые (правило «Т»; сверено ШТАБом @5b5e650; test_pause_api_db.py прочитан ШТАБом целиком, остальное — git grep):
1. apps/api/tests/test_day_current.py::test_kinds_and_ttl (стр. 84) — TTL_BY_KIND целиком (==): добавить
   "pause_reschedule": "3650 days" с комментарием # pause-move-1a1.
2. apps/api/tests/test_pause_api_db.py::test_get_without_budget_row — тело GET целиком (==): добавить "can_reschedule": False.
3. Не ожидается: test_pause_api.py :81–91, test_get_open_request и др. в test_pause_api_db.py, test_clocks_1, test_day_clock,
   test_notify_*, test_pause_ops, apps/bot/tests. Упал тест вне списка → не чинить, «тест X вне списка» в ИТОГ, стоп.
Новые — test_pause_api_db.py тем же стилем: фикстура client с NOW, _participant, _request, _key, _events, _key_exists,
_security_events; хелпер _reschedule по образцу _cancel; tg_user_id 8850–8869 (8811–8849 заняты). Проектор в тестах
не работает: проверять событие, маркер, ключ pause_op и коды, не даты строки.
 a) requested, shift 1 → 202; одно событие pause_rescheduled, даты payload = старые + 1 сутки (местные), длина та же;
    маркер с result_ref = payload.start_at; ключ pause_op с ref = pause_id.
 b) approved (статус — способом, который уже есть в файле), shift 2 → 202, даты + 2 суток.
 c) повтор: тот же op и тело → 202, событие одно; d) тот же op, другой shift_days → 409 IDEMPOTENCY_CONFLICT,
    security_events op_kind "pause_reschedule", нового события нет; e) op уже использован для cancel → 409 IDEMPOTENCY_CONFLICT.
 f) второй перенос новым op → 409 PAUSE_ALREADY_RESCHEDULED, security_events не растёт.
 g) чужая пауза и несуществующий id → 409 PAUSE_NOT_RESCHEDULABLE, без аудита; h) есть ключ pause_start → тот же 409.
 i) start_at <= now → тот же 409 (подмена get_now, как в фикстуре; иначе описать способ в PR).
 j) shift_days 0 и 3, нет заголовка → 422; нет участника → 404.
 k) GET: после заявки can_reschedule true; после переноса false; с ключом pause_start false.
Новые — test_pause_api.py без БД: key_pause_reschedule, KIND_PAUSE_RESCHEDULE, TTL_BY_KIND["pause_reschedule"].
Цель: bash tools/check.sh api. Тесты с БД — только CI (REQUIRE_DB_TESTS=1). CI не ждать.

## 10. Живые проверки и выкат [решил ШТАБ К-5, Ш5]
Незнакомый kind проектор пропускает: _apply_event → _skip(event_id, kind, "unknown kind"), False (projector.py:1453–1507).
Двигается ли checkpoint — не проверено. Поэтому: мерж 1a1 без 1a2 допустим, выкат — только вместе с 1a2, одним шагом.
Живые проверки — в карточке 1a2 (после выката обеих). До мержа — ничего.

## 11. Запреты
AGENT-BRIEF §3. Не трогать: projector.py, pause_ops.py, миграции, apps/bot, apps/miniapp, packages, docs/architecture/**,
обработчики request / cancel / resume и их хеши. UPDATE participant_pauses и запись в outbox у api нет — не добавлять.
Тексты — заглушки. Новых зависимостей нет.

## 12. Критерии готовности
Маршрут и поле — по разделу 7; day_keys дополнен; задетые тесты 1–2 исправлены; новые тесты a–k и без БД добавлены;
check api зелёный; в PR — прочитанные файлы и каждое отличие от карточки.

## 13. Оценка
Оценку ставит ШТАБ (кредиты и часы Автора).

## 14. РЕВЬЮЕР
Нет: initData, 18+, согласия, rate-limit, роли/GRANT и оплату задача не трогает.

## 15. Следующие задачи (описание, без кода)
- pause-move-1a2 (проектор): применить pause_rescheduled по разделу 7, PROJECTOR_VERSION + 1, миграция GRANT UPDATE
  (start_at, planned_end_at) для app_projector; задетые тесты — список kinds и PROJECTOR_VERSION.
- bot-pause-move-1 (алерт Автору П.7, обязателен): api в outbox не пишет, а участник событие не читает (права app_bot —
  bot/pause.py docstring). Бот видит маркер (SELECT key, result_ref): WATCH добавляет результат маркера pause_reschedule
  (LEFT JOIN idempotency_keys по ключу); новая метка MOVED, если маркер есть и row.start_at == result_ref (проектор уже применил).
  Ключ pause_note:{pid}:{pause_id}:moved не даст отправить дважды (KEY_TTL, как у меток). Отправка — как AUTO: WORK_GROUP_ID,
  тема ACCESS_ADMIN_TOPIC_ID, без кнопок; текст texts.PAUSE_MOVED_ALERT (кто, новые первый и последний день) — заглушка до 0-Б.
  Миграции нет. Начинать после 1a2.
- pause-move-1b (miniapp, Sonnet): кнопка «Перенести» (+1 / +2) по can_reschedule; вид операции reschedule в очереди;
  тексты 409 — заглушки; экран-заглушка при stage_taken (research §3). Начинать после мержа 1a1.
