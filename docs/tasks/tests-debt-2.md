# tests-debt-2 — тест-долги ревью #258 (миграция 0021, права app_bot на idempotency_keys)

## 1. Паспорт
- id: tests-debt-2. Заголовок PR Агента: «tests-debt-2: тест-долги ревью #258 (0021, idempotency_keys)».
- Ветка Агента: test/tests-debt-2. Режим: Р1, Агент Sonnet 5 (старт ШТАБа 16.12).
- Зависит от: нет. Хэш сверки: main ad02561.

## 2. Цель
Закрыть тест-долги из комментария ШТАБа в PR #258 (дословно): «3) downgrade: INSERT (kind, result_ref) и SELECT (key, result_ref) — тест-долг в «мелочи». Тест-долги — в «мелочи»: п.3; отказ app_bot на INSERT в прочие колонки idempotency_keys; тест границы ttl (когда будет CHECK).»
- Долг «отказ INSERT в прочие колонки» — тест 9.1.
- Долг п.3 (downgrade не снимает права 0018) — тест 9.2.
- Тест границы ttl не делаем: CHECK верхней границы ttl нет (SHTAB-DEBTS §2).
Код приложения, миграции, conftest.py и существующие тесты не меняются.

## 3. Решения
- Исполнитель — Агент Sonnet 5, Р1, только тесты [ШТАБ-тех, старт 16.12].
- Тест отказа — перед якорем «# 5. ПОСЛЕДНИМ», тест downgrade — в конец файла: один скрипт, две вставки [ШТАБ-тех, К-5, З2 Ш1].
- Колонки idempotency_keys — из information_schema.columns под владельцем, без списка в коде [ШТАБ-тех, К-5, З2 Ш2].
- Отказы — существующим _assert_denied(engine, sql) этого файла, новый помощник не нужен [ШТАБ-тех, З2 п.4].
- tg_user_id не нужны: строк tg_user_registry нет [ШТАБ-тех, З2 п.3].

## 4. Выдержки (по коду @ad02561; К-2 п.5 — «как сейчас»)
- Миграция 0021, PRIVILEGES: «("SELECT (id, pid, kind, status, start_at, planned_end_at, created_at)", "TABLE participant_pauses", "app_bot")», «("INSERT (ttl)", "TABLE idempotency_keys", "app_bot")».
- 0021 downgrade: «for privilege, target, role in reversed(PRIVILEGES):» → «op.execute(f"REVOKE {privilege} ON {target} FROM {role}")». Docstring: «SELECT (key, result_ref) и INSERT (key, kind, result_ref) на idempotency_keys у app_bot уже есть (0018) и здесь не выдаются».
- test_db_roles_0021.py: помощники _col(table, column, verb), _table(table, verb); импорт «from tests.test_db_roles import _assert_denied» (вызов в файле: «_assert_denied(bot_engine, "SELECT pid FROM pause_budgets")»); фикстуры тестов — bot_engine, migrated_db; create_engine, text, _alembic_config уже импортированы.
- Сейчас test_downgrade_0021 из прав 0018 проверяет только «keys_key» (INSERT key). На idempotency_keys отказ проверен только для UPDATE (bot-keys-update).
- Важно: information_schema.columns показывает только колонки, на которые у текущей роли есть права. Поэтому список колонок читает владелец (create_engine(migrated_db)), не bot_engine.
- Права Postgres проверяет до NOT NULL и CHECK, поэтому INSERT в колонку без права даёт 42501 при любых значениях.

## 5. ЧТО ПРОЧИТАТЬ
- Эта карточка, AGENT-BRIEF.md, docs/decisions/DECISIONS.md, docs/process/CANON-CHECK.md, apps/api/tests/test_db_roles_0021.py (10 748 Б). Чтение Агента ≈ 45 КБ.
- Сигнатура _assert_denied не (engine, sql) → стоп, вопрос в ИТОГ; tests/test_db_roles.py целиком не читать.

## 6. Файлы
- Изменить: apps/api/tests/test_db_roles_0021.py (только добавление).
- Скрипт вне репо: /home/user/webapp/.tmp/tests_debt_2.py (создать редактором, не heredoc).

## 7. Контракт и 8. БД — не меняются, миграций нет.

## 9. Тесты
Скрипт: прочитать apps/api/tests/test_db_roles_0021.py. Проверки, до любой записи:
- (а) n = число строк, равных якорю целиком; n != 1 → print(n), выход с кодом 1, файл не менять;
- (б) файл кончается ровно одним "\n" (endswith("\n") и не endswith("\n\n")); иначе print(0), выход с кодом 1, файл не менять.
Затем:
- перед строкой якоря вставить блок 9.1 (строки между рамками, без рамок) и после него две пустые строки;
- в конец файла дописать две пустые строки и блок 9.2, файл кончается одним "\n";
- записать файл; print("вставлено: 2").
Запуск: python3 /home/user/webapp/.tmp/tests_debt_2.py.
Якорь — строка целиком (1 раз, прочитано по файлу @ad02561; ШТАБ сверяет Git Bash до промпта):
# 5. ПОСЛЕДНИМ: downgrade до 0020 — права 0021 сняты, права 0018 и 0020 целы.
----- БЛОК 9.1 НАЧАЛО -----
# 4б. Долг #258: INSERT app_bot только в key, kind, result_ref (0018) и ttl (0021).
def test_bot_keys_insert_other_columns_denied_0021(migrated_db, bot_engine):
    granted = ("key", "kind", "result_ref", "ttl")
    engine = create_engine(migrated_db)
    try:
        with engine.connect() as conn:
            cols = (
                conn.execute(
                    text(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = current_schema() "
                        "AND table_name = 'idempotency_keys' ORDER BY ordinal_position"
                    )
                )
                .scalars()
                .all()
            )
            for c in granted:
                assert c in cols, c
                ok = conn.execute(text(f"SELECT {_col('idempotency_keys', c, 'INSERT')}"))
                assert ok.scalar_one() is True, c
            other = [c for c in cols if c not in granted]
            assert other
            for c in other:
                ok = conn.execute(text(f"SELECT {_col('idempotency_keys', c, 'INSERT')}"))
                assert ok.scalar_one() is False, c
            whole = conn.execute(text(f"SELECT {_table('idempotency_keys', 'INSERT')}"))
            assert whole.scalar_one() is False
    finally:
        engine.dispose()
    for c in other:
        _assert_denied(
            bot_engine,
            f"INSERT INTO idempotency_keys (key, kind, result_ref, {c}) "
            "VALUES ('t-0021-deny', 'test', 'x', DEFAULT)",
        )
----- БЛОК 9.1 КОНЕЦ -----
----- БЛОК 9.2 НАЧАЛО -----
# 6. После теста 5: долг #258 п.3 — downgrade 0021 не снимает права 0018 на idempotency_keys.
def test_downgrade_0021_keeps_keys_0018(migrated_db):
    from alembic import command

    cfg = _alembic_config()
    keys_ttl = text(f"SELECT {_col('idempotency_keys', 'ttl', 'INSERT')}")
    checks = (
        ("kind", "INSERT"),
        ("result_ref", "INSERT"),
        ("key", "SELECT"),
        ("result_ref", "SELECT"),
    )
    engine = create_engine(migrated_db)
    try:
        command.downgrade(cfg, "0020_bot_events_select")
        with engine.connect() as conn:
            assert conn.execute(keys_ttl).scalar_one() is False  # 0021 снята
            for column, verb in checks:
                q = text(f"SELECT {_col('idempotency_keys', column, verb)}")
                assert conn.execute(q).scalar_one() is True, (column, verb)
    finally:
        command.upgrade(cfg, "head")
        engine.dispose()
----- БЛОК 9.2 КОНЕЦ -----
Что закрывает: отказ INSERT в прочие колонки — test_bot_keys_insert_other_columns_denied_0021; п.3 downgrade — test_downgrade_0021_keeps_keys_0018.
Цели: bash tools/check.sh api. Только CI: оба теста (нужен DATABASE_URL); CI Агент не ждёт (А-CI).
Стоп (в ИТОГ, не чинить): скрипт напечатал число и вышел с кодом 1; тест блока упал — код и миграции не трогать, тест не подгонять; ruff или формат ругается на блок — стоп, вопрос ШТАБу; одна ошибка дважды — стоп.

## Задетые тесты (правило «Т»)
- Не ожидается: только добавление двух тестов в apps/api/tests/test_db_roles_0021.py. Схема и права не меняются; тест 9.2 в finally возвращает схему на head, как test_downgrade_0021 (проверено по коду, ШТАБ сверяет по свежему main).

## 10. Живые проверки — нет: только тесты, выкат не нужен.

## 11. Запреты
- Код приложения (apps/api/app/**), миграции, conftest.py, существующие тесты и строки файла; новый помощник отказа; sleep и потоки; реальные ID; heredoc; ожидание CI.

## 12. Критерии готовности
- Скрипт напечатал «вставлено: 2»; check.sh api зелёный; в diff только добавленные строки test_db_roles_0021.py; файл кончается одним "\n".

## 13. Оценка
- Sonnet 5: 120–200 кредитов, стоп 250. Основание: §9 ≈ 60 строк кода; факт похожих задач — tests-debt-1a #380 150–250 / 168, 1b/1c #382 250–400 / 238 (урок У12).
- Часы Автора — промпт и мерж.

## 14. РЕВЬЮЕР
- Нет: только тесты; роли и GRANT не меняются (старт ШТАБа, К-5).

## Канон и решения
- (а) Канон по К-2 не используется: права app_bot — по коду 0018 и 0021 («как сейчас»), DECISIONS.md о правах БД молчит. (б), (в) — нет. (г) Правок канона нет.
