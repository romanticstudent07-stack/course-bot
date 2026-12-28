# panel-core-reg — реестр команд Панели и тест-сверка с каноном
Основа: docs/research/panel-1.md §0, §1, §3, §7 окно 1 (@26a9f96). Канон сверен @9962615.
Правило К — docs/process/CANON-CHECK.md. Сначала прочитай docs/decisions/DECISIONS.md целиком.

## 1. Паспорт
- id: panel-core-reg · ветка: feat/panel-core-reg · режим: Р0+ · исполнитель: КОДЕР (2 новых файла, без БД).
- Заголовок PR: panel-core-reg: реестр команд Панели и сверка с каноном
- Зависит от: кода — ни от чего. До старта смержен PR #465 (panel-1.md) и закрыты пункты «до старта» раздела 15.
- Следующая задача: panel-core-bot берёт имена команд только отсюда.

## 2. Цель
Один модуль бота со списком команд Панели: имя, роли, вид подтверждения, состояние. Тест сверяет его с реестром канона, чтобы код и канон не разошлись.
Поведение бота не меняется: модуль пока никто не импортирует.

## 3. Решения
- В1 = А [Автор 27.12 → R-2026-12-27]: «В Панели работает только owner; moderator — позже, отдельной задачей».
- В2 = Б [Автор 27.12 → R-2026-12-27]: «Пауза сверх 14 дней — только через Панель, /pause_grant с hard-confirm и записью в аудит».
- Р-3 [DECISIONS]: /view_photos нет.
- [предложение окна] Роли канона в модуль не переносим: у всех команд roles = ("owner",). Иначе moderator из реестра случайно заработает.
- [предложение окна] Реестр — модуль Python, а не чтение YAML при запуске: docs/ в образ бота может не попадать.

## 4. Канон и решения
Используется: docs/architecture/build/bot-commands-registry.yaml (исполняемый реестр), 17/17-01, 17/17-99, 17/17-06.
Выдержки:
- 17-01 (36 имён): pause_author, unpause_author, unpause_user, set_shadow, unset_shadow, life, approve, revert, complete_stage, publish_stage, withdraw_stage, publish_checkup_config, refund, refund_rollback, finance_summary, override_baseline, export, view_change_map, erasure_initiate, erasure_finalize_before_cooling_off, block, unblock, support_inbox, red_zone_review, red_flags_review, whitelist_change, panic_maintenance, unpanic, dlq_view, dlq_replay, unfreeze_piracy, bind_topic, audit, legal, access_grant, access_deny.
- 17-99 commands: «pause_grant: {… button: "➕ Доп.пауза", params: [grant_no, reason], irreversible: true, two_step: true, scope: participant, role: owner_only, expected: [pause_state]}».
- 17-99 removed_forever: «place: {status: removed_v3_1, router_policy: hard_reject}»; 17-06 NR-17.5: «/place не восстанавливается ни при каких условиях».
- 17-99 audit.privacy_152fz: «views: [card_owner, card_reduced, card_financial, legal, graph, full_change_map]».
- 17-06 NR-17.6 — двухшаг обязателен: refund, refund_rollback, block, unblock, erasure_*, panic_maintenance, unpanic, revert при рисках, publish_stage, withdraw_stage, whitelist_change, bind_topic, unfreeze_piracy, dlq_replay.
- panel-1 §3: реестр различает hard_confirm и hard_confirm_phrase (ввод фразы); у /revive, /revert, /life фраза не указана — нужен двухшаг.
Противоречия:
- Роли moderator и finance в каноне против В1 → действует В1. Тело 17-99 не правим.
- /pause_grant в 17-01 нет (по panel-1 §1 — и в реестре), в 17-99 есть. Правка — panel-docs (panel-1 §8 п.1). Тест допускает оба состояния, поэтому эту карточку правка не держит.
Своих правок канона карточка не требует.

## 5. ЧТО ПРОЧИТАТЬ (КОДЕР)
- База: docs/process/CODER.md (размер даст ШТАБ), docs/process/PACK.md 12,9 КБ, AGENT-BRIEF.md 17,3 КБ, docs/process/CANON-CHECK.md 5,1 КБ.
- docs/decisions/DECISIONS.md 8,2 КБ, docs/decisions/R-2026-12-27.md 2,0 КБ, эта карточка.
- docs/architecture/build/bot-commands-registry.yaml ≈ 9,3 КБ — только как данные для сверки, не править. Исключение из правила «КОДЕР архитектуру не читает» подтверждает ШТАБ (раздел 15).
- apps/bot/requirements.txt и apps/bot/requirements-dev.txt — есть ли PyYAML.
Чтение КОДЕРА ≈ 60 КБ + CODER.md + requirements.

## 6. Файлы (2)
- создать: apps/bot/bot/panel_registry.py
- создать: apps/bot/tests/test_panel_registry.py

## 7. Контракт apps/bot/bot/panel_registry.py
Только стандартная библиотека; aiogram, psycopg и другие модули бота не импортировать.
    LEGACY, STUB = "legacy", "stub"
    CONFIRM_NONE, CONFIRM_TWO_STEP, CONFIRM_PHRASE = "none", "two_step", "phrase"

    @dataclass(frozen=True)
    class PanelCommand:
        name: str                  # без «/», строчными
        confirm: str               # CONFIRM_*
        status: str                # LEGACY | STUB
        roles: tuple[str, ...] = ("owner",)
        privacy_view: bool = False
- COMMANDS: dict[str, PanelCommand], только для чтения (MappingProxyType). Порядок — как в реестре канона, pause_grant последней.
- REMOVED = ("place",) — в COMMANDS не входит.
- SERVICE_CMD = "panel_dialog" — служебное имя для аудита, когда команда неизвестна (panel-core-bot §7). В COMMANDS не входит.
- get(name: str) -> PanelCommand | None: точное совпадение, без «/» и без смены регистра.
Заполнение:
- name и confirm — из реестра канона: hard_confirm_phrase → CONFIRM_PHRASE; hard_confirm → CONFIRM_TWO_STEP; ни того ни другого → CONFIRM_NONE.
- Исключение: life, revive, revert и pause_grant — всегда CONFIRM_TWO_STEP (panel-1 §3, В2).
- status = LEGACY: access_grant, access_deny, life, revive, card — уже работают в боте (panel-1 §1). У остальных STUB.
- privacy_view = True: card, legal, view_change_map.
- Команда из NR-17.6 в реестре без подтверждения → не исправлять молча: поставить CONFIRM_TWO_STEP и написать имя в ИТОГ.
- В реестре есть view_photos → стоп, вопрос ШТАБу (Р-3).

## 8. БД
Нет. Миграций нет.

## 9. Тесты
Новый apps/bot/tests/test_panel_registry.py. Корень репо — Path(__file__).resolve().parents[3].
1. Файл реестра канона есть. Нет файла → тест падает, а не пропускается.
2. Все имена канона есть в COMMANDS; лишние имена COMMANDS — только из {"pause_grant"}. Сообщение об ошибке перечисляет разницу в обе стороны.
3. confirm каждой команды равен значению канона по правилам раздела 7; исключения и найденные по NR-17.6 имена — явным списком в тесте.
4. roles у всех ровно ("owner",).
5. Имена: ключ словаря равен name, только [a-z0-9_], длина 1–64 (ck_panel_audit_cmd).
6. place и panel_dialog не входят в COMMANDS; get("place"), get("/life"), get("LIFE") → None.
7. LEGACY — ровно 5 имён раздела 7; privacy_view — ровно 3.
8. COMMANDS нельзя изменить: присваивание даёт TypeError.
Чтение YAML: PyYAML — только если он уже есть в requirements бота. Нет → разбор строк регулярным выражением в самом тесте. Новую зависимость не добавлять.
Цель: bash tools/check.sh bot. Только в CI ничего не остаётся: БД не нужна.

### Задетые тесты
Не ожидается: задача только добавляет два файла, существующие модули не меняются.
Тест вне списка упал → не чинить, написать в ИТОГ.

## 10. Сервер
Действий нет: поведение не меняется. Выкат — вместе с panel-core-bot.

## 11. Запреты
AGENT-BRIEF §3. Не менять: docs/architecture/**, apps/api/**, существующие файлы apps/bot/**, requirements. Обработчики команд и меню команд Telegram не добавлять.

## 12. Готово, когда
2 файла раздела 6; check bot зелёный; CI зелёный; расхождения реестра с NR-17.6 перечислены в ИТОГЕ или написано «нет».

## 13. Оценка
Кредиты — 0 (Р0+). Часы Автора — не оценено: данных в прочитанном нет.

## 14. РЕВЬЮЕР: нет
Нет initData, согласий, rate-limit, ролей БД и оплаты.

## Основание
- Задача и исполнитель — panel-1 §7 окно 1. Состав и статусы — panel-1 §1, 17-01, 17-99.
- Роли — R-2026-12-27 В1. pause_grant — R-2026-12-27 В2 и 17-99 commands.
- Поля модуля, SERVICE_CMD и правило сверки — [предложение окна], подтверждает ШТАБ.

## 15. Не проверено — сверяет ШТАБ
До старта КОДЕРА:
- Реестр yaml окно не читало: его не было в списке. Формат полей и состав взяты из panel-1.
- Счёт не сходится: в 17-01 — 36 имён без card и revive; panel-1 §1 даёт реестру 37 вместе с revive, access_grant и access_deny, а §3 называет в нём и /card. Значит, хотя бы одного имени из 17-01 в реестре может не быть. Сверить списки.
- Разрешить КОДЕРУ читать реестр yaml либо вставить его выдержку в промпт.
- Доступна ли docs/architecture/build/ в CI-задаче bot (полный checkout).
- view_change_map соответствует виду full_change_map из 17-99 — трактовка окна.
