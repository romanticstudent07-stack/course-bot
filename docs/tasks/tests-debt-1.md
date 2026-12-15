# tests-debt-1a — тесты-долги ревью #284 (security_events, 0022)

## 1. Паспорт
- id: tests-debt-1a. Заголовок PR: «tests-debt-1a: тесты-долги ревью #284 (security_events, 0022)».
- Ветка: test/tests-debt-1a. Режим: Р1, Агент Sonnet 5 (SHTAB-DEBTS §0, 27.11: мелочи кода — Sonnet, пока кредиты сгорают 18-го).
- Зависит от: нет. Часть b (A2, a4: test_pause_api_db.py, test_pause_api.py) — отдельная задача через ПРОЕКТИРОВЩИКА (SHTAB.md 3-Б: test_pause_api_db.py не читается за раз).

## 2. Цель
Закрыть долг A1 из SHTAB-DEBTS-2 §7 (ревью #284): caplog на пути нарушения CHECK; права TRUNCATE у app_bot и app_projector, UPDATE/DELETE/TRUNCATE у audit_reader; граница 64, op_kind 65 символов, pid NULL. Код приложения не меняется.

## 3. Решения Автора
- 14.12: tests-debt-1 — Агент Sonnet, «да» (ПЕРЕДАЧА ШТАБа 14.12).

## 4. Выдержки (по коду @10afa90; К-2 п.5 — «как сейчас»)
- apps/api/app/security_events.py: отказ записи → logger.error("security_event_write_failed (%s)", type(exc).__name__), return False; pid, op_kind, client_op_id в лог не идут.
- migrations 0022: CHECK op_kind и client_op_id — «IS NOT NULL AND char_length BETWEEN 1 AND 64»; pid NOT NULL; app_api — INSERT 4 колонок + USAGE seq; audit_reader — SELECT; UPDATE, DELETE, TRUNCATE не выданы никому.

## 5. ЧТО ПРОЧИТАТЬ
- apps/api/tests/test_db_roles_0022.py — 7 005 Б (правка)
- apps/api/tests/test_security_events.py — 2 571 Б (правка)
- AGENT-BRIEF.md, docs/decisions/DECISIONS.md, docs/process/CANON-CHECK.md — размеры ШТАБ даёт в промпте.

## 6. Файлы
Изменить: apps/api/tests/test_db_roles_0022.py, apps/api/tests/test_security_events.py. Создать, удалить: нет.

## 7. Контракт
Не меняется.

## 8. БД
Миграций нет.

## 9. Тесты (код готов, вставлять как есть; отступы — как в файле)
9.1 test_db_roles_0022.py, PRIVILEGE_CHECKS_0022 — сразу после строки ("audit-insert", _any("audit_reader", "INSERT"), False), добавить:

        ("audit-update", _any("audit_reader", "UPDATE"), False),
        ("audit-delete", _table("audit_reader", "DELETE"), False),
        ("audit-truncate", _table("audit_reader", "TRUNCATE"), False),

9.2 Там же строку
    *((f"{r}-delete", _table(r, "DELETE"), False) for r in ("app_bot", "app_projector")),
заменить на:

        *(
            (f"{r}-{v.lower()}", _table(r, v), False)
            for r in ("app_bot", "app_projector")
            for v in ("DELETE", "TRUNCATE")
        ),

9.3 BAD_VALUES — сразу после строки ("op-kind-empty", "op_kind", ""), добавить:

        ("op-kind-65", "op_kind", "x" * 65),
        ("pid-null", "pid", None),

9.4 Сразу после функции test_checks_0022, до комментария «# 5. ПОСЛЕДНИМ», добавить:

    def test_bounds_64_accepted_0022(db_engine):
        pid = uuid.uuid4()
        params = {**GOOD, "pid": pid, "op_kind": "k" * 64, "client_op_id": "o" * 64}
        with db_engine.begin() as conn:
            conn.execute(OWNER_INSERT, params)
        assert _count(db_engine, pid) == 1

9.5 test_security_events.py — дописать в конец:

    def test_record_check_violation_logs_class_only(db_engine, caplog):
        caplog.set_level(logging.ERROR, logger="app.security_events")
        pid = uuid.uuid4()
        op = "y" * 65
        assert _record(db_engine, pid, op=op) is False
        errors = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
        assert "security_event_write_failed (IntegrityError)" in errors
        assert str(pid) not in caplog.text
        assert "pause_start" not in caplog.text
        assert op not in caplog.text

Проверка: bash tools/check.sh api — 1 прогон. Тесты с БД — только CI.
Задетые тесты (правило «Т»): только эти 2 файла; test_downgrade_0022 остаётся последним в файле.

## 10. Живые проверки
Нет (только тесты).

## 11. Запреты
AGENT-BRIEF §3; apps/api/app/**, миграции, остальные тесты, apps/bot/**, apps/miniapp/**, docs/**, infra/**, .github/**, зависимости; реальные ID и имена; heredoc.

## 12. Критерии готовности
Правки 9.1–9.5 без отличий; check.sh api зелёный; изменены только 2 файла §6.

## 13. Оценка
Часы Автора — промпт и мерж. Кредиты — оценку и стоп даёт ШТАБ в промпте по STATE «Оценка / факт» (аналог minor-4 #316 — Sonnet / 172).

## 14. РЕВЬЮЕР
Нет: права БД не меняются, только тесты (решил ШТАБ, К-5).

## Канон и решения
(а) Канон по К-2 не сверялся, основание — код 0022 и security_events.py («как сейчас»). (г) Правок канона нет.
