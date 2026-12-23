# g4b-texts-access - D-34 (остаток 34.1) и D-35 (ИССЛЕДОВАНИЕ)
Hash main 551f85f; контракт - разрез @303d72c (docs/split/miniapp-api-contract.yaml.0-2.txt, 3 части подряд).
Правило К - docs/process/CANON-CHECK.md; К-2: DECISIONS -> build/, 17/ -> код «как сейчас».
Правки - DOCS-course-bot, пути architecture/ (зеркало docs/architecture/@551f85f). Normative не задет -> врезок и OVERRIDES нет.
Формат: файл · найди (дословно) · замени; «+» - новые строки после найденной, отступ как у найденной.
JSON и таблицы прочитаны в markdown-виде: пробелы сверить в Codespace (Ctrl+F по «найди»).
Код бота не открывался (указание ШТАБа п.4): факты - Git Bash Б1-Б5 (§5); до ответа правки §4 - черновик.

## 1. Что уже внесено (зеркало @551f85f против docs-cycle-3@951a36e)
| Пункт | Файл | Состояние |
|---|---|---|
| 34.2 summary /texts/{key} | контракт | внесено: «{Раздел}.{имя} (Р-8; шаблон - config-schemas/...)» |
| 34.3 dry в enum | schema.json | внесено: soft/neutral/dry/strict |
| 34.4 «из четырёх» | schema.json | внесено |
| 34.1 pattern /texts/{key} | контракт | НЕ внесено - §2 |
| 35.1 строка access_grants | db-tables-index | внесено: Б4 (SEAM-1, Р-2) / Б14 |
| 35.2 счёт 33 / 25 | db-tables-index | внесено |
| 35.3 команды | registry, 17-01 | НЕ внесено - §4 |

## 2. D-34 · шаблон ключа [Автор против канона -> DECISIONS Р-8]
- Контракт @303d72c, часть 2 (зеркало около :667 - D-34): pattern "^[a-z0-9_]+\\.[a-z0-9_]+$" - только маленькие; B4.*, B9.*, legal.* не проходят.
- Схема @551f85f, $defs.entry.key: ^(B2|B4|B5|B7|B9|B10|B14|B15|B16|legal)\.[a-z][a-z0-9_]*$
- Р-8 (R-2026-10-1.md): разделы с большой буквы (B2…B16, legal), имя маленькими; «контракт поправить»; «KEY_PATTERN в texts.py совпадает со схемой». Значит B2…B16 - перечень схемы, не диапазон (Н5 docs-cycle-3 закрыт). Код сейчас - Б5 (только сверка).
34.1 architecture/build/miniapp-api-contract.yaml
найди: pattern: "^[a-z0-9_]+\\.[a-z0-9_]+$"
замени: pattern: "^(B2|B4|B5|B7|B9|B10|B14|B15|B16|legal)\\.[a-z][a-z0-9_]*$"
(YAML в двойных кавычках: два обратных слэша = один, как в исходнике; «найди» уникально - другой pattern контракта ^[a-z0-9_]{1,32}$.)
Сопутствующие (тот же PR DOCS, Р-8):
34.5 architecture/build/config-schemas/text_registry.schema.json
найди: (B2, B4, B7, B9, B10, B14, B15, B16 или legal)
замени: (B2, B4, B5, B7, B9, B10, B14, B15, B16 или legal; Р-8)
(описание расходится с pattern той же схемы: B5 есть в pattern)
34.6 там же · найди: strict — обязывающий.
замени: dry — сухой (поздние напоминания, Р-8), strict — обязывающий (legal.*, Р-8).
34.7 architecture/build/db-tables-index.md
найди: Единый источник текстов (три тона, `{домен}.{имя}`), И4
замени: Единый источник текстов (четыре тона soft/neutral/dry/strict, `{Раздел}.{имя}` — Р-8), И4
После sync 34.1, 34.5-34.7 D-34 закрыт целиком -> ARCHIVE.

## 3. D-35 · таблица access_grants
По коду (миграция 0010@551f85f): PK tg_user_id bigint (> 0); status pending/granted/denied; deny_count >= 0; locked_until; admin_message_id (UNIQUE WHERE NOT NULL; при pending обязателен); requested_at, decided_at, decided_by; created_via bot_promo/backfill_0010; кодовое слово, имя, username не хранятся; app_bot - колоночные SELECT/INSERT/UPDATE, app_api - SELECT (tg_user_id, status); DELETE не выдан никому.
Строка в db-tables-index уже есть (§1), обязательной правки нет. Уточнение по коду - если ШТАБ решит (К-5):
35.4 architecture/build/db-tables-index.md
найди: флажок по tg_user_id; granted — гейт first-launch |
замени: флажок по tg_user_id (pending / granted / denied; кодовое слово, имя, username не хранятся — course-bot 0010); granted — гейт first-launch, иначе onboarding/status → no_access |
Владелец Б4 - [ШТАБ-тех] (канон молчит), подтверждает ШТАБ.

## 4. D-35 · команды /access_grant, /access_deny
Канон: в bot-commands-registry.yaml 35 команд, группы доступа нет; в 17/17-01 и 17/17-08 команд доступа нет.
Р-2: «команда Панели Автора для выдачи/запрета - новая, в реестре 35 команд её нет (правки Панели - в DOCS). Имя команды - позже, в карточках». Имена - D-35 (bot-access-1).
Роль owner: STATE, решения Автора 24.10: «Заявки Р-2 решает только Автор». hard_confirm false: Р-2 п.6-7 (кнопка -> доступ, без двухшага). audit_layer base - [ШТАБ-тех, канон молчит].
По коду (только docstring 0010): «по reply на него /access_grant находит пользователя»; решение - условный UPDATE (status = pending AND admin_message_id). Есть ли /access_deny командой, проверка роли, тема - Б1-Б4.
35.5 architecture/build/bot-commands-registry.yaml
найди: реестр 35 команд бота (Б17; −/view_photos Р-3, +/revive Р-20)
замени: реестр 37 команд бота (Б17; −/view_photos Р-3, +/revive Р-20, +/access_grant +/access_deny Р-2)
35.6 там же · найди: # Каноническое число — 35 (−/view_photos Р-3; +/revive Р-20)
замени: # Каноническое число — 37 (−/view_photos Р-3; +/revive Р-20; +/access_grant, /access_deny Р-2)
35.7 там же · найди: total_declared: 35   # −/view_photos Р-3 (17.10); +/revive Р-20 (15.11.2026)
замени: total_declared: 37   # −/view_photos Р-3 (17.10); +/revive Р-20 (15.11.2026); +/access_grant, /access_deny Р-2 (17.10)
35.8 сопутствующая · найди: 5.1. Жизненный цикл (8) · замени: 5.1. Жизненный цикл (9) (в группе 9 записей, «Итого» файла уже считает 9)
35.9 там же · найди: # Итого: 9 + 5 + 3 + 6 + 3 + 9 = 35 (−/view_photos Р-3; +/revive Р-20)
замени на строки:
      # ---------------- 5.7. Доступ (2; Р-2, course-bot D-35) ----------------
      access:
        - name: "/access_grant"
          role: owner
          hard_confirm: false
          audit_layer: base
          surface: work_group_reply
          note: "Р-2: заявка в админ-теме Рабочей группы; кнопка [Выдать доступ] или reply; access_grants.status → granted; решает только Автор"
        - name: "/access_deny"
          role: owner
          hard_confirm: false
          audit_layer: base
          surface: work_group_reply
          note: "Р-2: кнопка [Запретить] или reply; status → denied, deny_count + 1"

    # Итого: 9 + 5 + 3 + 6 + 3 + 9 + 2 = 37 (−/view_photos Р-3; +/revive Р-20; +2 доступа Р-2)
(в файле DOCS: строки группы - с отступом 2 пробела, как у групп; «# Итого» - с колонки 0.)
35.10 architecture/17/17-01-command-catalog.md
найди: путь только через кнопку-ярлык `📎 Legal` (см. NR-17.10).
замени: путь только через кнопку-ярлык `📎 Legal` (см. NR-17.10). `/access_grant`, `/access_deny` — Б4 (SEAM-1, Р-2): доступ по промокоду, заявка в админ-теме Рабочей группы, решение — кнопки [Выдать доступ] / [Запретить] или reply на заявку; решает только Автор; таблица access_grants (course-bot D-35).
35.11 architecture/17/17-08-matrix-command-role.md
найди строку матрицы `/legal` (Y — — —); + | `/access_grant` / `/access_deny` | Y | — | — | — |
Поля «reply», «/access_deny командой», note - подтвердить Б1-Б3; иначе З2 правит 35.9-35.11.

## 5. Git Bash (Автор; вывод -> З2)
Б1 access_grant / access_deny в apps/bot; Б2 регистрация команд и кнопок (access.py); Б3 кто решает; Б4 тема «Доступ» (env); Б5 KEY_PATTERN и pattern в texts.py, routers/texts.py. Блок - в ответе окна.

## 6. Вопросы Автору (К-4)
Нет. Канон: проверено контракт /texts/{key}, text_registry.schema.json, db-tables-index, bot-commands-registry, 17-01, 17-08 - противоречия закрыты Р-8 и Р-2; владелец и audit_layer - К-5.
Если Б3 покажет, что заявку решает не только Автор (код против STATE 24.10), - вопрос К-4 (б) в З2 с цитатой кода.

## 7. Итог
| D | Правки | Статус | ARCHIVE после sync |
|---|---|---|---|
| D-34 | 34.1; 34.5-34.7 | готово | да |
| D-35 таблица | внесено; 35.4 по желанию | готово | - |
| D-35 команды | 35.5-35.11 | черновик до Б1-Б4 | да, после З2 |

## 8. Надо дочитать
Н1 docs/architecture/17/17-07-matrix-command-state.md (7,3) - строка команд доступа (до pid).
Н2 architecture/appendix/C-registries.md §5 - там «35»; после 35.5-35.7 будет 37 против 35.
Н3 DOCS tools/checks.sh - сверяет ли реестр команд (DOCS приватный - Автор вставляет).

## 9. Прочитано (@551f85f, контракт @303d72c; КБ - из старта)
- DESIGNER.md 21,5 - ИССЛЕДОВАНИЕ: файл до 15 КБ, сверх списка до 3.
- PACK.md 12,6 - метка конца есть; формат пакета, §5 шаги.
- docs/STATE.md 18,3 - «Заявки Р-2 решает только Автор» (24.10).
- AGENT-BRIEF.md 17,1 - бот: access_grants (0010).
- docs/decisions/DECISIONS.md 8,0 - Р-2, Р-8.
- docs/process/CANON-CHECK.md 5,0 - К-4 (б), К-6.
- miniapp-api-contract.yaml.0/.1/.2.txt 19,4+19,5+13,2 - pattern /texts/{key} старый, summary новый.
- text_registry.schema.json 3,5 - pattern с B5; dry есть; описание без B5.
- docs/research/docs-cycle-3.md 13,0 - 34.1-34.4, 35.1-35.3.
- db-tables-index.md 6,1 - access_grants есть, 33 таблицы; «три тона».
- bot-commands-registry.yaml 8,3 - 35; доступа нет; «(8)» у 9 записей.
- 17/17-01-command-catalog.md 2,5 - доступа нет.
- миграция 0010 7,3 - схема, права, reply /access_grant.
- 17/17-08-matrix-command-role.md 3,9 (по необходимости) - доступа нет.
- сверх списка: docs/DEFECTS-FOUND.md (размер не дан) - текст D-34, D-35.
- сверх списка: docs/decisions/R-2026-10-1.md (размер не дан) - Р-8 «KEY_PATTERN = схема»; Р-2 «новая команда».
- сверх списка: docs/decisions/R-2026-11-15.md (размер не дан) - для D-34/35 фактов нет.
