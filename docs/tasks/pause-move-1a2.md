# pause-move-1a2 — проектор: событие pause_rescheduled (v10) + миграция 0023

## 1. Паспорт
- id: pause-move-1a2 · ветка: feat/pause-move-1a2 · режим: Р1 · Агент: Opus 5.5
- Заголовок PR: feat(projector): pause_rescheduled v10 + grant 0023 (pause-move-1a2)
- Зависит от: pause-move-1a1 (#367, в main; пишет событие). Начинать после мержа 1a1. Выкат — только вместе с 1a1, одним шагом.
- Миграция: revision 0023_pause_reschedule_grant, down_revision 0022_security_events (последняя в main @a3a2a88) [решил ШТАБ К-5].

## 2. Цель
Проектор применяет событие pause_rescheduled: сдвигает start_at и planned_end_at у заявки на паузу, которая ещё не началась.
Миграция 0023 выдаёт роли app_projector право UPDATE (start_at, planned_end_at) ON participant_pauses. Таблиц не добавляет.
participant_state, pause_budgets, флаги и фаза этим событием не меняются.

## 3. Решения Автора (К-6)
- Р-6а (DECISIONS.md, через docs/research/pause-move-1.md §1): одна пауза на Этап, не дольше 7 дн.; не больше 14 дн. за годовой цикл; между паузами не меньше 24 ч.
- В1 = А (pause-move-1.md §6): «перенос только вперёд, на +1 или +2 дня от даты начала в заявке; длина паузы та же». [решил ШТАБ К-5, Автор ОК 07.12]
- В2 = А (там же): «одну паузу можно перенести один раз. Защита — маркер pause_reschedule:{pid}:{pause_id}, без миграции». Маркер ставит API (1a1), проектор его не читает. Миграция 0023 — это право роли, а не маркер: с В2 не расходится. [решил ШТАБ К-5]
- В3 = А: переносить можно только паузу, которая ещё не началась, то есть со статусом requested или approved. [решил ШТАБ К-5]

## 4. Канон и решения
(а) Канон: 02-access-lives-pause.md П.7 («Перенести паузу») и П.1 (уточнение 21.11: дата сама не сдвигается); YAML pause.reschedule — по docs/research/pause-move-1.md §1–2.
(б) Противоречий с DECISIONS.md нет. (г) Правок канона нет.
Контракт события (pause-move-1a1 §7, в main с #367): kind "pause_rescheduled"; payload {"pause_id": int, "shift_days": 1|2, "start_at": "<ISO UTC>", "planned_end_at": "<ISO UTC>"}. Даты пишутся как _utc(x).isoformat(), то есть с «+00:00».
Часы (по коду @a3a2a88, life_ops._PENDING_EVENT): если у pid есть событие с id больше checkpoint, тик пропускается, и пауза не стартует по старой дате, пока проектор не догнал pid. pause_ops и life_ops не менять.

## 5. ЧТО ПРОЧИТАТЬ
- AGENT-BRIEF.md — 17,1 КБ; docs/decisions/DECISIONS.md — 8,2 КБ; эта карточка — ≈10 КБ.
- apps/api/app/projector.py — 74,8 КБ, целиком (правка).
- apps/api/tests/test_projector_pause.py — 17,8 КБ, целиком (правка, новые тесты).
- Образцы: apps/api/migrations/versions/2026_11_22_1200-0022_security_events_security_events.py — 4,2 КБ; apps/api/tests/test_db_roles_0022.py — 7,0 КБ.
- 7 файлов из §6 «правка скриптом» НЕ читать.
- Чтение КОДЕРА ≈ 139 КБ.

## 6. Файлы
Создать:
- apps/api/migrations/versions/2026_12_12_1200-0023_pause_reschedule_grant_pause_reschedule_grant.py
- apps/api/tests/test_db_roles_0023.py
Изменить:
- apps/api/app/projector.py
- apps/api/tests/test_projector_pause.py: P13–P18; хелпер _pause_row дополнить колонками start_at и planned_end_at; :174 «assert state.projector_version == 9» → 10.
Правка скриптом (правило Т, сверено ШТАБом git grep @a3a2a88). Один скрипт python в .tmp/ точными заменами: строка «найти» должна встретиться в файле ровно 1 раз, иначе скрипт падает и ничего не пишет. Скрипт в PR не входит.
- tests/test_projector_day_entered.py:84, test_projector_sleep.py:80, test_projector_tz.py:100, test_projector_v3.py:32: «assert PROJECTOR_VERSION == 9» → «== 10».
- test_projector_restart.py:182, test_projector_revive.py:183: «assert state.projector_version == 9» → «== 10».
- test_projector_sleep.py:211 и :324: та же замена дважды, по номерам строк. Перед заменой скрипт проверяет, что в каждой из двух строк есть «projector_version == 9».
- Не задеты: строки «== PROJECTOR_VERSION» (day_entered:107, tz:116, v3:143), conftest.py:139, test_db_roles.py:240, test_db_models.py, expected_tables.txt, TABLES_*, test_db_roles_0018.py, test_pause_ops.py, test_projector.py:133, test_projector_static.py.

## 7. Проектор (projector.py)
- PROJECTOR_VERSION = 10. Константа EVENT_KIND_PAUSE_RESCHEDULED = "pause_rescheduled" — в projector.py, рядом с другими видами пауз; из routers не импортировать.
- Новый SQL _RESCHEDULE_PAUSE: UPDATE participant_pauses SET start_at = :s, planned_end_at = :e WHERE id = :id AND pid = :pid AND kind = 'user' AND status IN ('requested', 'approved') RETURNING id.
- Новая функция pause_reschedule_from_payload(payload) → (pause_id, shift_days, start_at, planned_end_at) или None:
  - pause_id — через pause_id_from_payload;
  - shift_days — через _int_value, значение 1 или 2 (bool не проходит);
  - start_at и planned_end_at — непустые строки (_str_value), datetime.fromisoformat без ValueError, tzinfo не None;
  - planned_end_at > start_at.
- Новая функция _apply_pause_rescheduled(conn, event_id, pid, kind, payload) → bool. at не читает. Проверки строго в этом порядке:
  1. Разбор payload; None → _skip «bad payload».
  2. row = _SELECT_PAUSE; None → _skip «pause: not found».
  3. Повтор: _utc(row.start_at) == _utc(new_start) и _utc(row.planned_end_at) == _utc(new_end) → logger.info «projector: %s пропущен: already rescheduled, event id=%s», return False, без WARNING (как Д5).
  4. row.status не requested и не approved → _skip «pause: status not allowed».
  5. state = _SELECT_PAUSE_STATE; None → _skip «no state». tz = state.tz.
  6. Сдвиг: местная дата new_start (day_clock.zone(tz)) должна равняться местной дате row.start_at + timedelta(days=shift_days); иначе _skip «bad payload».
  7. Длина: pause_rules.pause_days(row.start_at, row.planned_end_at, tz) == pause_rules.pause_days(new_start, new_end, tz); ValueError или неравенство → _skip «bad payload».
  8. _RESCHEDULE_PAUSE; None → _skip «pause: status not allowed»; иначе return True.
- В _apply_event — ветка EVENT_KIND_PAUSE_RESCHEDULED перед финальным «unknown kind». Применение — в SAVEPOINT события (_apply_in_savepoint без изменений).
- В лог не идут ни payload, ни pid, ни даты. participant_state, pause_budgets и outbox не трогаются.
- Docstring модуля:
  - «PROJECTOR_VERSION 9, api-pause-3b» → «PROJECTOR_VERSION 10, pause-move-1a2»;
  - в «паузы участника» — пункт pause_rescheduled {pause_id, shift_days, start_at, planned_end_at}: requested | approved → даты сдвинуты, статус тот же; проверки п.1–7; повтор — INFO;
  - строка «participant_pauses (0018) — SELECT и UPDATE (status, stage_no, restart_no, ended_at)» дополняется «; start_at, planned_end_at — 0023»;
  - в «at и payload читаются для …» — pause_rescheduled в список «payload».

## 8. БД: миграция 0023
- Файл из §6; revision "0023_pause_reschedule_grant", down_revision "0022_security_events". Стиль — как 0022: docstring с перечнем прав, кортеж PRIVILEGES, роль создаётся, если её нет, GRANT одним циклом.
- PRIVILEGES = (("UPDATE (start_at, planned_end_at)", "TABLE participant_pauses", "app_projector"),).
- upgrade: f"GRANT {privilege} ON {target} TO {role}" для каждого. downgrade: f"REVOKE {privilege} ON {target} FROM {role}" — снимаются только эти две колонки; права 0018 (status, stage_no, restart_no, ended_at) остаются.
- Без ALTER DEFAULT PRIVILEGES и PUBLIC. Таблиц, колонок, CHECK и индексов нет; таблиц после миграции — 24, expected_tables.txt не меняется.
- По коду 0018: у app_projector на participant_pauses SELECT (PP) + UPDATE (status, stage_no, restart_no, ended_at).

## 9. Тесты
test_db_roles_0023.py — по образцу test_db_roles_0022.py; с БД — только CI.
- S1, без БД: файл находится маской *0023_pause_reschedule_grant*.py; revision и down_revision верны; PRIVILEGES равен ожидаемому кортежу; в тексте есть REVOKE; нет «DEFAULT PRIVILEGES» и «PUBLIC».
- R1: has_column_privilege('app_projector', 'participant_pauses', col, 'UPDATE') — True для start_at, planned_end_at, status, stage_no, restart_no, ended_at; False для pid и kind.
- R2: has_column_privilege UPDATE start_at и planned_end_at у app_api и app_bot — False.
- R3: SET LOCAL ROLE app_projector; «UPDATE participant_pauses SET start_at = start_at, planned_end_at = planned_end_at WHERE id = -1» проходит; «UPDATE participant_pauses SET kind = kind WHERE id = -1» → DBAPIError с SQLSTATE 42501.
- R4, последним в файле: downgrade до "0022_security_events" → start_at False, status True; upgrade head → start_at True; в finally — upgrade head.
test_projector_pause.py — стиль файла (_active, _pause, _event, _state, _budget, _warnings, run_once). Хелпер _resched(pause_id, shift, start, end) даёт dict с _u(x).isoformat(). Каждый тест — новый pid (номер после 4812).
- P13: requested, shift 1 → start_at = START + 1 дн., planned_end_at = END + 1 дн.; статус requested; status_flags, lifecycle_phase, позиция и day_started_at те же; _budget тот же, что до события.
- P14: approved (через pause_approved, как P3), shift 2 → даты +2 дн., статус approved.
- P15 (parametrize): active (pause_started), cancelled (pause_cancel), ended (started + ended expired), пауза другого pid → skipped=1; даты строки не изменились; WARNING «pause: status not allowed» или «pause: not found».
- P16 (parametrize, битый payload) → skipped=1, WARNING «bad payload», даты целы. Случаи: payload не dict; нет pause_id; pause_id True; shift_days 3, True и "1"; start_at "x"; start_at без пояса; planned_end_at ≤ start_at; shift 1 при датах +2 дн.; start +1 дн. при end +2 дн.
- P17: перенос +1, затем pause_started → active, остаток 14 − 3, start_at строки = START + 1 дн.
- P18: одно и то же событие дважды → второе skipped, INFO «already rescheduled», _warnings пуст, даты = +1 дн. (не +2).
- Локально: cd apps/api && python -m pytest -q (AGENT-BRIEF §4). Тесты с БД — только CI.

## 10. Живые проверки (после выката 1a1 + 1a2 одним шагом; команды выката выдаёт ШТАБ по infra/SERVER-IRONCLAD.md)
- До миграции: ручной pg_dump -Fc, файл before-0023.
- Ж1: alembic current = 0023_pause_reschedule_grant.
- Ж2: в psql «SELECT has_column_privilege('app_projector','participant_pauses','start_at','UPDATE'), has_column_privilege('app_projector','participant_pauses','planned_end_at','UPDATE');» → t | t.
- Ж3: после перезапуска проектора в логе есть «lock acquired» и нет «skip … kind=pause_rescheduled (unknown kind)».
- Ж4 (на А2/А3, А1 не трогать): если есть заявка requested или approved тестового участника Автора — перенос через 1a1 (+1). Затем SELECT start_at, planned_end_at из participant_pauses по id → сдвиг на 1 сутки, статус тот же. Заявки нет — Ж4 отложена до pause-move-1b.

## 11. Запреты
- AGENT-BRIEF §3. Не править docs/architecture/**, .github/**, life_ops.py, pause_ops.py, pause_rules.py, routers/*.
- Не писать в participant_state и pause_budgets из нового кода.
- Не логировать payload, pid и даты.
- Тест-файлы из §6 «правка скриптом» целиком не читать и вручную не править.
- Новых зависимостей нет. CI не ждать.

## 12. Критерии готовности
- PROJECTOR_VERSION 10. pause_rescheduled применяется по п.1–8 §7. Миграция 0023 с GRANT и REVOKE.
- 9 строк в 7 файлах заменены (§6). Новые тесты S1, R1–R4, P13–P18. Локальный pytest зелёный.
- В описании PR: список заменённых строк и вывод скрипта.

## 13. Оценка
Оценку ставит ШТАБ.

## 14. РЕВЬЮЕР
Да: задача меняет GRANT роли БД (B-3).
