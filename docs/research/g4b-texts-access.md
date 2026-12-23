# g4b-texts-access - D-34 (остаток 34.1) и D-35 (ИССЛЕДОВАНИЕ)
З1: hash 551f85f, контракт - разрез @303d72c (3 части). З2: hash 924673e, Git Bash Б5-Б8 (Автор), 17-07@924673e.
Правило К - docs/process/CANON-CHECK.md; К-2: DECISIONS -> build/, 17/ -> код «как сейчас».
Правки - DOCS-course-bot, пути architecture/ (зеркало docs/architecture/). Normative не задет -> врезок и OVERRIDES нет.
Формат: файл · найди (дословно) · замени; «+» - новые строки после найденной, отступ как у найденной.
JSON и таблицы прочитаны в markdown-виде: пробелы сверить в Codespace (Ctrl+F по «найди»).

## 1. Уже внесено (зеркало @551f85f против docs-cycle-3@951a36e)
34.2 summary /texts/{key}; 34.3 dry в enum схемы; 34.4 «из четырёх»; 35.1 строка access_grants; 35.2 счёт 33/25 - есть в зеркале, не повторять.
Не внесено: 34.1 (§2), 35.3 команды (§4).

## 2. D-34 · шаблон ключа [Р-8]
- Контракт (зеркало около :667): pattern "^[a-z0-9_]+\\.[a-z0-9_]+$" - B4.*, B9.*, legal.* не проходят.
- Схема, $defs.entry.key: ^(B2|B4|B5|B7|B9|B10|B14|B15|B16|legal)\.[a-z][a-z0-9_]*$
- Р-8 (R-2026-10-1.md): «KEY_PATTERN в texts.py совпадает со схемой». По коду (Б5): texts.py:51 KEY_PATTERN = pattern схемы.
34.1 architecture/build/miniapp-api-contract.yaml
найди: pattern: "^[a-z0-9_]+\\.[a-z0-9_]+$"
замени: pattern: "^(B2|B4|B5|B7|B9|B10|B14|B15|B16|legal)\\.[a-z][a-z0-9_]*$"
(в YAML в двойных кавычках два обратных слэша = один, как в исходнике; «найди» уникально)
34.5 architecture/build/config-schemas/text_registry.schema.json
найди: (B2, B4, B7, B9, B10, B14, B15, B16 или legal)
замени: (B2, B4, B5, B7, B9, B10, B14, B15, B16 или legal; Р-8)
34.6 там же · найди: strict — обязывающий.
замени: dry — сухой (поздние напоминания, Р-8), strict — обязывающий (legal.*, Р-8).
34.7 architecture/build/db-tables-index.md
найди: Единый источник текстов (три тона, `{домен}.{имя}`), И4
замени: Единый источник текстов (четыре тона soft/neutral/dry/strict, `{Раздел}.{имя}` — Р-8), И4

## 3. D-35 · таблица access_grants [ШТАБ, К-5]
По коду (0010): PK tg_user_id; status pending/granted/denied; deny_count, locked_until; admin_message_id (UNIQUE WHERE NOT NULL); кодовое слово, имя, username не хранятся; DELETE не выдан никому. Владелец Б4 - [ШТАБ-тех], принято.
35.4 architecture/build/db-tables-index.md
найди: флажок по tg_user_id; granted — гейт first-launch |
замени: флажок по tg_user_id (pending / granted / denied; кодовое слово, имя, username не хранятся — course-bot 0010); granted — гейт first-launch, иначе onboarding/status → no_access |

## 4. D-35 · команды /access_grant, /access_deny
Канон: в реестре 35 команд, группы доступа нет; в 17-01, 17-07, 17-08 их нет. Р-2: команда Панели «новая, в реестре 35 команд её нет»; имена - карточки (bot-access-1).
По коду (Б6, access_handlers.py:172, :176): Command("access_grant") и Command("access_deny"), только в чатах group/supergroup; обе ведут в _on_command (access.GRANT / access.DENY).
По коду (Б7, is_admin_context): решать можно только при access_enabled, в чате work_group_id, в теме access_admin_topic_id (ACCESS_ADMIN_TOPIC_ID) и при user_id из access_admin_ids (белый список).
По коду (0010, docstring): /access_grant находит пользователя по reply на сообщение заявки (admin_message_id).
Отказ (Б7, deny_result): deny_count >= ACCESS_MAX_DENIES -> locked_until = сейчас + ACCESS_LOCK_HOURS.
role owner - по варианту А вопроса В-1 (§6); hard_confirm false - Р-2 (кнопка -> решение, без двухшага); audit_layer base - [ШТАБ-тех, канон молчит].
35.5 architecture/build/bot-commands-registry.yaml
найди: реестр 35 команд бота (Б17; −/view_photos Р-3, +/revive Р-20)
замени: реестр 37 команд бота (Б17; −/view_photos Р-3, +/revive Р-20, +/access_grant +/access_deny Р-2)
35.6 там же · найди: # Каноническое число — 35 (−/view_photos Р-3; +/revive Р-20)
замени: # Каноническое число — 37 (−/view_photos Р-3; +/revive Р-20; +/access_grant, /access_deny Р-2)
35.7 там же · найди: total_declared: 35   # −/view_photos Р-3 (17.10); +/revive Р-20 (15.11.2026)
замени: total_declared: 37   # −/view_photos Р-3 (17.10); +/revive Р-20 (15.11.2026); +/access_grant, /access_deny Р-2 (17.10)
35.8 там же · найди: 5.1. Жизненный цикл (8) · замени: 5.1. Жизненный цикл (9)
(в группе 9 записей; строка «Итого» уже считает 9)
35.9 там же · найди: # Итого: 9 + 5 + 3 + 6 + 3 + 9 = 35 (−/view_photos Р-3; +/revive Р-20)
замени на строки (группа - отступ 2 пробела, как у других групп; «# Итого» - с колонки 0):
      # ---------------- 5.7. Доступ (2; Р-2, course-bot D-35) ----------------
      access:
        - name: "/access_grant"
          role: owner
          hard_confirm: false
          audit_layer: base
          surface: work_group_reply
          note: "Р-2: reply на заявку в админ-теме Рабочей группы (ACCESS_ADMIN_TOPIC_ID); только белый список ACCESS_ADMIN_IDS; status → granted. Кнопка [Выдать доступ] — то же действие"
        - name: "/access_deny"
          role: owner
          hard_confirm: false
          audit_layer: base
          surface: work_group_reply
          note: "Р-2: reply на заявку в админ-теме; белый список; status → denied, deny_count + 1; при deny_count ≥ ACCESS_MAX_DENIES — пауза ACCESS_LOCK_HOURS. Кнопка [Запретить] — то же действие"

    # Итого: 9 + 5 + 3 + 6 + 3 + 9 + 2 = 37 (−/view_photos Р-3; +/revive Р-20; +2 доступа Р-2)
35.10 architecture/17/17-01-command-catalog.md
найди: путь только через кнопку-ярлык `📎 Legal` (см. NR-17.10).
замени: путь только через кнопку-ярлык `📎 Legal` (см. NR-17.10). `/access_grant`, `/access_deny` — Б4 (SEAM-1, Р-2): решение по заявке на доступ — reply на заявку в админ-теме Рабочей группы или кнопки [Выдать доступ] / [Запретить]; решать может только белый список; таблица access_grants (course-bot D-35).
35.11 architecture/17/17-08-matrix-command-role.md
найди: строка матрицы `/legal` (Y — — —); + | `/access_grant` / `/access_deny` | Y | — | — | — |
35.12 architecture/17/17-07-matrix-command-state.md
найди: *«`/block` из `banned_soft` в `banned_hard` — OK*» — эскалация внутри бана; см. NR-17.14.
+ (пустая строка, затем)
`/access_grant` / `/access_deny` в матрицу не входят: решают заявку до создания участника (pid нет) по `tg_user_id` (access_grants, Р-2); существующих участников гейт не трогает (Р-2). Course-bot D-35.
(почему не строка: оси матрицы - состояния участника, а у заявки участника ещё нет)
35.13 architecture/appendix/C-registries.md (строки - из Б8, :72, :76, :177)
:72 найди: каноническое число — 35 (−/view_photos Р-3; +/revive Р-20)
замени: каноническое число — 37 (−/view_photos Р-3; +/revive Р-20; +/access_grant, /access_deny Р-2)
:76 найди: **Каноническое число — 35 команд (−/view_photos Р-3; +/revive Р-20)** (пересчёт по каталогу: 9+5+3+6+3+9 = 35)
замени: **Каноническое число — 37 команд (−/view_photos Р-3; +/revive Р-20; +/access_grant, /access_deny Р-2)** (пересчёт по каталогу: 9+5+3+6+3+9+2 = 37)
:177 найди: RISK-L-22 (25 vs 35 команд; −/view_photos Р-3, +/revive Р-20).
замени: RISK-L-22 (25 vs 37 команд; −/view_photos Р-3, +/revive Р-20, +/access_grant, /access_deny Р-2).
(найди :72 и :76 различаются: «каноническое» с маленькой буквы против «**Каноническое … команд»)
Наблюдение (не в этой пачке): в 17-07 осталась строка `/view_photos`, убранной по Р-3 - ШТАБ решит (К-5).

## 5. Git Bash
Б1-Б5 (З1) и Б6-Б8 (З2) - выводы у ШТАБа. Новых блоков нет.

## 6. Вопрос Автору (К-4 б)
В-1. Кто решает заявку на доступ?
Канон: проверено DECISIONS Р-2 - молчит («админ-тема [Выдать доступ]/[Запретить]», кто нажимает - не сказано); 17-08 - команд доступа нет. Противоречит: STATE (решения Автора 24.10, цитата по З1 - ШТАБ сверить) «Заявки Р-2 решает только Автор» против кода is_admin_context (Б7): «Решать может только whitelist и только из админ-темы Рабочей группы» … user_id in config.access_admin_ids - в списке может быть несколько id.
А - решает только Автор: в ACCESS_ADMIN_IDS один id Автора, в каноне role owner (как в 35.9-35.11).
Б - решают Автор и помощники из списка: в 35.9 role owner + note «и белый список», в 35.11 колонка moderator - Y; список id - только в .env сервера.
Код при любом ответе не меняется.

## 7. Итог
| D | Правки | Статус | В ARCHIVE после sync |
|---|---|---|---|
| D-34 | 34.1; 34.5-34.7 | готово | да |
| D-35 таблица | 35.4 | готово | - |
| D-35 команды | 35.5-35.13 | готово (роль - по В-1, по умолчанию А) | да |

## 8. Надо дочитать
Нет. Н1 закрыт 35.12; Н2 закрыт 35.13; Н3 не нужен - реестр проверит CI DOCS при PR (ШТАБ, К-5).

## 9. Прочитано
З1 (@551f85f; контракт @303d72c): DESIGNER.md, PACK.md, docs/STATE.md, AGENT-BRIEF.md, DECISIONS.md, CANON-CHECK.md, contract .0/.1/.2.txt, text_registry.schema.json, docs-cycle-3.md, db-tables-index.md, bot-commands-registry.yaml, 17-01, migration 0010, 17-08 (по необходимости); сверх списка - DEFECTS-FOUND.md, R-2026-10-1.md, R-2026-11-15.md.
З2 (@924673e): PACK.md - метка конца есть; 17/17-07-matrix-command-state.md 7,3 - оси = состояния участника, команд доступа нет, есть `/view_photos`. Код - только Git Bash Б5-Б8.
