# docs-cycle-1 — канон бота: правки DOCS (ИССЛЕДОВАНИЕ, окно 1)
Hash main: 852ec63e6b62764f7985c46947555cd1a1b6abb4 (далее @852ec63). Ветка research/docs-cycle-1. Правило К — docs/process/CANON-CHECK.md.
Пункты взяты из старта ШТАБа: SHTAB-DEBTS-2 §8 и DEFECTS D-47, D-48 в список чтения не входили. Пути DOCS — architecture/… (зеркало docs/architecture/…@852ec63).
Формат правки: файл · найди · замени. Знак ⏎ — перенос строки внутри «найди». Normative (I2, I4) — врезка в шапку + OVERRIDES.yaml, тело не переписываем. Файлы 02, 09, 14-data, I2, I4, OVERRIDES.yaml больше 20 КБ — Автор правит их кусками в Codespace DOCS.

## а) Р-20: рестарт по промокоду
а1. 02 §2.4 · найди: «Разблокировка — повторная оплата (платный рестарт). Рестарт = всё с начала: возврат на день 1 первого модуля Этапа (Этап 1 / модуль 1 / день 1), полные 3 жизни заново, все счётчики и прогресс обнуляются. Оплата и журнал замеров при этом не теряются (см. 2.9, Блок 14).» · замени: «Разблокировка — рестарт по промокоду (Р-20: повторный доступ лично выдаёт Автор, деньги — в личке, Р-1/Р-2) или revive_by_author (debt/02-C3). Рестарт: день 1 модуля 1 текущего Этапа, 3 жизни; счётчики, позиция и лимиты пауз обнуляются; день начинается в 00:00 по поясу участника. Прошлые Этапы, данные доступа и журнал замеров сохраняются (см. 2.9, Блок 14). Событие — restart_paid (имя не меняется).» [Автор против канона → DECISIONS Р-20]
а2. 02 §2.9 · найди: «в т.ч. при откате и платном рестарте» · замени: «в т.ч. при откате и рестарте по промокоду (Р-20)». [Автор против канона → DECISIONS Р-20]
а3. 02 П.8 · найди: «Лимит обновляется на новом Этапе; при платном рестарте — с нуля.» · замени: «Лимит обновляется на новом Этапе; при рестарте по промокоду (Р-20) — с нуля. Поверх лимита — годовой бюджет 14 дней (шапка, Р-6а).» [Автор против канона → DECISIONS Р-6а, Р-20]
а4. 02 YAML, по одной строке. [Автор против канона → DECISIONS Р-20]; строки resets и preserves — сверх списка ШТАБа, основание то же.
- «    unblock: paid_restart» → «    unblock: [restart_paid, revive_by_author]   # Р-20: рестарт по промокоду или revive»
- «    resets: [position_to_1_1, lives_to_3, counters, progress]» → «    resets: [position_to_current_stage_day_1, lives_to_3, counters, progress, pause_quota]   # Р-20»
- «    preserves: [payment_history, measurements_journal]   # 2.9» → «    preserves: [access_grants, past_stages, measurements_journal]   # 2.9, Р-20»
- «    renews: [new_stage, paid_restart]» → «    renews: [new_stage, restart_paid]   # Р-20: рестарт по промокоду»
- «  survives: [revert, paid_restart]» → «  survives: [revert, restart_paid]   # Р-20»
а5. debt/02-C3 · найди: «сохранение payment+measurements)» · замени: «сохранение данных доступа+measurements; рестарт по промокоду, Р-20)». · найди: «    preserve: [payment, measurements_journal]» · замени: «    preserve: [access_grants, past_stages, measurements_journal]   # Р-20: денег в боте нет». Имя restart_paid не трогаем. [Автор против канона → DECISIONS Р-20]

## б) Р-6а: шапка 02
б1. 02, шапка · найди: «(E1 ERRATA). См. [normative/I2-wave-b.md](normative/I2-wave-b.md), [normative/I4-wave-d.md](normative/I4-wave-d.md), [normative/errata-unified.md](normative/errata-unified.md).» · замени: тот же текст, затем пустая строка и врезка:
    > **Уточнено решениями Автора Р-6а и Р-20 (course-bot DECISIONS; R-2026-11-15 §2 А3).** «Год» квоты пауз И2 — годовой цикл, не скользящее окно: начало — 00:00 первого дня задания по поясу участника (после онбординга; после рестарта — заново); бюджет снова 14 дней в годовщину в 00:00 (для цикла с 29.02 — 28.02). Поверх: одна пауза на Этап (П.8 снова в силе), не дольше 7 дней, между паузами ≥ 24 ч. author_pause и тайная пауза бюджет не тратят. «Платный рестарт» в блоке = рестарт по промокоду (Р-20). Реестр: OVERRIDES AD-08.
[Автор против канона → DECISIONS Р-6а]
б2. I2, врезка в шапку: «Врезка AD-08 (Р-6а, Р-20): квота user_pause — годовой цикл с 00:00 первого дня задания и 1 пауза на Этап ≤ 7 дн.; рестарт обнуляет оба лимита. Значения — OVERRIDES.yaml AD-08.» Место в шапке — не проверено: нужен I2-wave-b.md, строки шапки 1–25. [Автор, канон молчит — у I2 quota.cycle_start_at нет правила начала]

## в) 06
в1. 06 §6.2 · найди: «- По параметру /card #000123 или /card @username (когда нет reply/кнопки).» · замени: «- По параметру /card #000123 (когда нет reply/кнопки). По @username не ищем: username не берём (Р-15).» [Автор против канона → DECISIONS Р-15]
в2. 06 YAML · найди: «    - {mode: parameter, examples: ["/card #000123", "/card @username"]}» · замени: «    - {mode: parameter, examples: ["/card #000123"]}   # Р-15: без @username» [Автор против канона → DECISIONS Р-15]
в3. 06 §6.5 и YAML strategy (one_card_per_participant: true, auto_delete_after: 24h) уже задают одну карточку и автоудаление через 24 ч — правок нет. [канон 06 §6.5] Как это сделано в коде — не проверено.

## г) RG — build/bot-commands-registry.yaml
г1. /card · найди: «    - name: "/card"⏎      role: [owner, moderator]» · замени: те же две строки и новая строка «      open_question: "роль moderator не определена — OVERRIDES OPEN_B, шапка 06; до решения Автора не разграничивать"». moderator не убираю: решение Автора ещё открыто. [канон OVERRIDES OPEN_B]
г2. /revive · найди: «      params: ["+N | -N"]» (эта строка есть только у /life) · замени: ту же строку, а после неё запись:
    - name: "/revive"
      role: owner
      hard_confirm: true
      audit_layer: base
      surface: work_group_reply
      note: "Р-20, R-2026-11-15 §2 А2: выход из block_lives — жизнь + откат одной транзакцией (debt/02-C3 Р-C3.3); жизни min(3, 1 + возврат 02 §2.6); двухшаг; позже — Панель"
Имя «/revive» взято из R-2026-11-15; как команда записана в apps/bot — не проверено. [Автор против канона → DECISIONS Р-20]
г3. Счёт 34 → 35:
- «реестр 34 команд бота (Б17; было 35, −/view_photos — Р-3)» → «реестр 35 команд бота (Б17; −/view_photos Р-3, +/revive Р-20)»
- «# Каноническое число — 34 (было 35; −/view_photos, Р-3)» → «# Каноническое число — 35 (−/view_photos Р-3; +/revive Р-20)»
- «total_declared: 34   # было 35; −/view_photos, Р-3 (17.10.2026)» → «total_declared: 35   # −/view_photos Р-3 (17.10); +/revive Р-20 (15.11.2026)»
- «5.1. Жизненный цикл (8)» → «5.1. Жизненный цикл (9)»
- «# Итого: 8 + 5 + 3 + 6 + 3 + 9 = 34 (было 35; −/view_photos, Р-3)» → «# Итого: 9 + 5 + 3 + 6 + 3 + 9 = 35 (−/view_photos Р-3; +/revive Р-20)»
Не проверено: нужны appendix/C-registries.md, раздел 5 (там число 34), и tools/checks.sh в DOCS (сверяет ли он число).
г4. /pause_author. В I2 pause_semantics.author_pause.activation: «hard_confirm_required: false  # обратимая операция», а в hard_confirm_phrases фразы для этой операции нет. В RG стоит true. По К-2 I2 стоит выше RG. · найди: «    - name: "/pause_author"⏎      role: owner⏎      hard_confirm: true» · замени: две первые строки как есть + «      hard_confirm: false   # I2 author_pause: обратимая операция». [канон I2 pause_semantics.author_pause] /unpause_author: в I2 removal про hard_confirm ничего нет — не трогаю.
г5. Сверх задания: для /block и /unblock в I2 есть фразы «ЗАБЛОКИРОВАТЬ» и «СНЯТЬ БЛОКИРОВКУ», а в RG у них нет hard_confirm_phrase. Предлагаю в обеих записях после «      hard_confirm: true» добавить «      hard_confirm_phrase: true   # I2 hard_confirm_phrases». [канон I2 hard_confirm_phrases] У erasure_finalize и refund_rollback всё совпадает.

## д) bot-i3-3 §8 (в)
д1. 04 §4.6 · найди: «## 4.6. Кнопка «Поддержка» на каждом шаге» · замени: «## 4.6. Помощь (Р-19)». · найди: «На любом шаге онбординга — кнопка «Поддержка/Вопросы». При нажатии: Бот шлёт обращение в тему «Поддержка» Рабочей группы (с кликабельным именем + кнопкой «Карточка») + предлагает Участнику написать вопрос текстом (пересылается в ту же тему).» · замени: «Р-19, R-2026-11-26: «Помощь» — в Mini App после 18+ и согласий, только в «Меню». Участник выбирает тему кнопкой (8 тем: «Поддержка 1…7», «Другое»; названия — заглушки) → пишет вопрос (черновик хранится) → «Отправить» → пост в тему Рабочей группы с этой темой, подпись Р-15 «Участник #NNNNNN (ID N) → написать» (имя и username не берём), кнопка «Карточка». Ответ Автора: ✉️ → предпросмотр → «Отправить»; ветка — цепочка ответов; отдельной темы на участника нет.» [Автор против канона → DECISIONS Р-19, Р-15] Отличие от bot-i3-3 п.1: там написано «Тема одна», но по Р-19 тем 8. «Одна» верно в другом смысле: одна общая тема на тему вопроса, а не тема на каждого участника.
д2. 04 YAML support_button — не проверено: нужны строки YAML 04-onboarding.md с support_button (в моём чтении их не было).
д3. 09 · найди: «канонический формат обращения (8.5): Имя (@username · ID 12345) → [написать] с кликабельной ссылкой через tg://user?id=…;» · замени: «канонический формат обращения (8.5, Р-15): Участник #NNNNNN (ID 12345) → [написать] со ссылкой tg://user?id=… (имя и username не берём);» [Автор против канона → DECISIONS Р-15]
д4. 09 · найди: «  address_line_format: "<b>{name}</b> (@{username} · ID {tg_user_id}) → [написать]"  # canon 8.5» · замени: «  address_line_format: "Участник #{short_no} (ID {tg_user_id}) → [написать]"  # Р-15» [Автор против канона → DECISIONS Р-15]
д5. I4, врезка в шапку: «Врезка AD-09 (Р-19): §8 E2_support.routing перекрыт. «Помощь» есть только в «Меню» Mini App после 18+ и согласий, /support в боте нет. Отдельной темы на участника нет: пост идёт в тему группы с выбранной темой (8 тем), ветка — цепочка ответов. Ответ Автора: ✉️ → предпросмотр → «Отправить». Значения — OVERRIDES.yaml AD-09.» Место в шапке — не проверено: нужен I4-wave-d.md, строки шапки 1–25. [Автор против канона → DECISIONS Р-19]
д6. Строка для Р-15 — в разделе «Для ШТАБА».

## е) D-47, D-48 — предложения ШТАБу (К-5)
е1. D-47. В I4 §5 write_via_bot_flow: «trigger: participant taps "написать" on A1-* alert», затем sanitize → preview → «participant confirms». Другие места канона говорят иначе. 06 §6.6: «✉️ Написать участнику через Бота — Автор пишет текст в группе → Бот доставляет Участнику». 09: «кнопка «написать» реализуется потоком write_via_bot (8.8)» — это канал Автора. Р-19: Автор отвечает через ✉️ → предпросмотр. Значит, канон противоречит сам себе. Предложение: правка канона врезкой AD-11 в I4: «write_via_bot_flow §5 = поток Автора (Автор → бот → участник, с предпросмотром; 06 §6.6, 09, Р-19). Участник пишет только через «Помощь» (Р-19, AD-09). Прямого чата участник↔владелец нет». Не проверено: нужен 08-*.md §8.8 (его нет в списке). Пока он не прочитан, правка не готова. [ШТАБ-тех, предложение]
е2. D-48. В I4 §5 topic_bindings_contract: таблица topic_bindings и команда «/bind_topic {alias} {thread_id}». В RG команды /bind_topic нет. По bot-i3-3 §9 темы в коде заданы через env (bot-group-1); по К-2 код описывает только то, как есть сейчас. Предложение: «в задачу Панели» (PLAN §5 п.16). Канон не правим, D-48 остаётся открытым со ссылкой на Панель. Сам код (env) не проверен. [ШТАБ-тех, предложение]

## ж) OVERRIDES
ж1. OVERRIDES.md: после строки таблицы «| AD-02 |…» вставить строки AD-03…AD-05, а после строки «| AD-07 |…» — строки AD-08, AD-09, AD-10 (поля — как в ж4). [ШТАБ-тех: OVERRIDES.md «Что делать…» п.2]
    | AD-03 | `I2.idempotency_keys.ttl_by_kind` | course-bot pause-api-a2 (#286), врезка AD-03 в И2 | + `pause_request: 3650 days` | closed |
    | AD-04 | `I2.idempotency_keys.stable_key_recipes.user_pause_grant` | pause-api-a2 (#286), врезка AD-03 в И2 | `pause_request:{pid}:{client_op_id}` | closed |
    | AD-05 | `I4.mini_app_client.R370_R371_silent_reauth` | Автор R-2026-11-29 §1, §2 | без periodic; продление до exp и перед действием; 401 → POST /auth и один повтор | closed |
    | AD-08 | `I2.pause_semantics.user_pause.quota` | Автор Р-6а, Р-20, врезка AD-08 в И2 | годовой цикл с 00:00 первого дня задания; 1 пауза на Этап; сброс при restart_paid | closed |
    | AD-09 | `I4.onboarding_finalization.E2_support.routing` | Автор Р-19, врезка AD-09 в И4 | «Помощь» в «Меню»; без темы на участника; ответ ✉️ | closed |
    | AD-10 | `I4.mini_app_client.csp_header.covers` | Автор R-2026-12-03, врезка AD-10 в И4 | `[R372]` | closed |
ж2. Заголовок «## Что сейчас в реестре (12 записей)» уже не совпадает: в таблице 14 строк, после ж1 будет 20. Сколько записей в YAML — не проверено: нужен OVERRIDES.yaml, строки 1–208.
ж3. AD-05 · найди: «      keeps: "never_silent_fail; RISK-L-18"» · замени: ту же строку и «    status: closed». У AD-05 нет и поля rationale; текст для него — нужен R-2026-11-29 (не прочитан).
ж4. AD-07: old_value «'self' https://{s3-domain-ru} data: blob:» дословно совпадает с img_src в I4:673. Сверка с E2 — не проверено: нужны блок E2 (CSP) в errata-unified.md и запись E2 в OVERRIDES.yaml.
ж5. OVERRIDES.yaml · найди: «# ============================================================⏎# КОНЕЦ РЕЕСТРА» · вставь перед этими строками записи ниже (отступы — как у AD-07):
    - id: AD-08
      source: "normative/I2-wave-b.md, врезка AD-08; course-bot DECISIONS Р-6а, Р-20; R-2026-11-15 §2 А3"
      path: I2.pause_semantics.user_pause.quota
      old_value: "annual_budget_default: 14; cycle_start_at без правила начала; лимита на Этап и сброса при рестарте нет"
      canonical:
        cycle_start_at: "00:00 первого дня задания по поясу участника; после рестарта — заново"
        renews_at: "годовщина в 00:00; для цикла с 29.02 — 28.02"
        per_stage: "1 пауза на Этап, не дольше 7 дней (02 П.8)"
        reset_on: restart_paid
        not_consumed_by: [author_pause, pause_shadow]
      rationale: "Р-6а (уточнено Р-20): годовой цикл, не скользящее окно; П.8 снова в силе; рестарт по промокоду обнуляет оба лимита (debt/02-C3 reset_pause_quota)."
      status: closed
    - id: AD-09
      source: "normative/I4-wave-d.md, врезка AD-09; course-bot DECISIONS Р-19; R-2026-11-26"
      path: I4.onboarding_finalization.E2_support.routing
      old_value:
        participant_entry: '/support command in bot OR "Помощь" in Mini App'
        thread_creation: dedicated support_thread per participant
      canonical:
        participant_entry: "«Помощь» только в «Меню» Mini App, после 18+ и согласий; /support в боте нет"
        thread_creation: "темы на участника нет: пост в тему группы выбранной темы (8 тем), ветка — цепочка ответов"
        owner_reply: "✉️ → предпросмотр → «Отправить»"
      rationale: "Р-19. О bot_human_handoff, antispam и owner_ui Р-19 молчит; support-2 отложена (PLAN §5 п.32)."
      status: closed
    - id: AD-10
      source: "normative/I4-wave-d.md, врезка AD-10; course-bot docs/decisions/R-2026-12-03.md"
      path: I4.mini_app_client.csp_header.covers
      old_value: "[R372, R344]"
      canonical: "[R372]"
      rationale: "R344 закрыт и не реализуется: подмену user и query_id отсекает HMAC initData по всем полям (R-2026-12-03 §1, §3)."
      status: closed

## з) R344 закрыт (R-2026-12-03 §5)
з1. 14-data:279 · найди: «  R344: "utility-проверка initData.user.id vs query_id origin; логирование несоответствий в security-audit"» · замени: «  R344: "ЗАКРЫТ, не реализуется (course-bot R-2026-12-03): подмену user и query_id отсекает HMAC initData по всем полям"» [Автор, канон противоречил себе → R-2026-12-03]
з2. I4:680 «    covers: [R372, R344]» — тело normative не правим. Нужна запись AD-10 (ж5) и строка во врезку шапки I4: «AD-10: csp_header.covers — R344 закрыт (R-2026-12-03), читать [R372].» Место — то же, что в д5. [Автор → R-2026-12-03]

## Для ШТАБА
- DECISIONS Р-15: «Устарело: 08 §8.5, YAML clickable_name.» → «Устарело: 08 §8.5, YAML clickable_name, 04 §4.6, 09 author_channel.» Это ≈ +30 Б: было 8 077, станет ≈ 8 107 из 8 192 (больше 85 %).
- DEFECTS:68 (R344): закрыть ссылкой на R-2026-12-03 §5. Закрыт ли уже — не проверено.
- D-47, D-48: статус — по решению К-5 (раздел е).

## Итог
| пункт | файл DOCS | правка |
|---|---|---|
| а Р-20 | 02 §2.4, §2.9, П.8, YAML; debt/02-C3 | готова |
| б Р-6а | шапка 02 | готова |
| б Р-6а | I2 врезка AD-08 + OVERRIDES | текст готов; место в шапке не проверено |
| в | 06 §6.2, YAML invocation | готова |
| в | 06 §6.5 | правок нет |
| г /card, /revive, /pause_author, /block | RG | готова |
| г счёт 35 | RG; C-registries §5 | RG готов; C-registries и checks.sh не проверены |
| д | 04 §4.6, 09 ×2 | готова |
| д | 04 YAML support_button | не проверено |
| д E2 | I4 врезка AD-09 + OVERRIDES | текст готов; место в шапке не проверено |
| е D-47 | I4 врезка AD-11 | не проверено: нужен 08 §8.8 |
| е D-48 | — | в задачу Панели (предложение) |
| ж AD-03…05, AD-05 status | OVERRIDES.md, .yaml | готова |
| ж счёт записей, AD-07 против E2 | OVERRIDES, errata | не проверено |
| з R344 | 14-data:279; I4 AD-10 | готова (место врезки — как в д5) |

## Вопросы Автору
Нет. Пункты закрыты решениями Р-6а, Р-15, Р-19, Р-20, R-2026-12-03 или переданы ШТАБу по К-5. OPEN_B (роль moderator) — уже открытое решение, не новый вопрос.

## Надо дочитать
I2 и I4, строки шапки 1–25 — куда ставить врезки. 08-*.md §8.8 — для D-47. Строки YAML 04 с support_button — д2. C-registries.md раздел 5 и checks.sh в DOCS — г3. OVERRIDES.yaml строки 1–208 и блок E2 в errata-unified.md — ж2, ж4. R-2026-11-29 — rationale для AD-05.

## Прочитано (@852ec63)
- DESIGNER.md 21,9 КБ — правки normative: врезка + AD-xx. PACK.md 12,9 — формат пакета. STATE.md 16,8 — R344 закрыт, AD-06 и AD-07 есть. AGENT-BRIEF.md 17,5 — запреты.
- DECISIONS.md 8,1 — Р-6а, Р-15, Р-19, Р-20. CANON-CHECK.md 4,9 — К-4, К-6. DOCS-CANON.md 5,2 — новые id AD-xx. R-2026-12-03 3,0 — R344 закрыт. R-2026-11-15 15,5 — рестарт, revive, паузы.
- 02 20,4 — «платный рестарт» в §2.4, §2.9, П.8, YAML. debt/02-C3 4,5 — preserve payment. 06 9,7 — /card @username. RG 7,5 — 34 команды, /pause_author hard_confirm true. 04 13,4 — текст §4.6. OVERRIDES.md 6,2 — в таблице нет AD-03…05.
- Выдержки Автора 26,9 КБ: I2, I4, 09, 14-data, OVERRIDES.yaml, bot-i3-3.
- В З2 повторно перечитаны 02 и DESIGNER.md: в контексте окна они оказались усечены.
