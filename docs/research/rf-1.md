# rf-1 — факты: Red Flags (Д-11) и author_pause
Hash 9371567052511ded97d3456b5f8ae9cf876622e1. Окно: Super Agent Standard (28.11). Только факты, без выводов. Приёмка ШТАБа 28.11 по SUPER-AGENT.md §3.
Колонка «сверено»: ✅ — ШТАБ по hash (чтение в окне ШТАБа или вывод Git Bash Автора @9371567); ✅¹ — сверено начало строки (sed обрезал на 150–200 символов); «—» — не сверял.
Правило К — docs/process/CANON-CHECK.md. PLAN §5 п.21.

## 1. Т1 Решения Автора
| № | цитата | путь:строка | сверено |
|---|---|---|---|
| 1 | «author_pause и тайная пауза бюджет не тратят.» | docs/decisions/R-2026-11-15.md:41 | ✅ |
Решений по Red Flags в DECISIONS.md нет (grep окна и Git Bash Автора @9371567 — 0 совпадений).

## 2. Т2 Канон
— Триггер и сканер лемм
1. «Сканер работает по любому пользовательскому тексту (рефлексии, обращения в поддержку, ввод из Mini App), использует лемма-матчер с весами и версионируемый источник лемм из `legal_pack`.» — I3-wave-c.md:115 — ✅
2. «Цель по задержке — не более 60 секунд от приёма сообщения, и он вынесен в отдельный сервис так, чтобы его падение не блокировало основной поток.» — I3-wave-c.md:115 — ✅
3. «scope: any user-generated message (reflections, support, mini_app inputs)» — I3-wave-c.md:600 — ✅
4. «algorithm: lemma_matcher with weighted scoring» — I3-wave-c.md:601 — ✅
5. «lemma_source: legal_pack.red_flags_lemmas (versioned)» — I3-wave-c.md:602 — ✅
6. «latency_target: ≤60s from message ingest» — I3-wave-c.md:603 — ✅
7. «isolation: separate microservice; failure does NOT block main flow» — I3-wave-c.md:604 — ✅
8. «scan_targets: [reflections, checkup_answers, support_messages]» — 99-03-yaml-v2ext.md:122 — —
9. «- suicide_self_harm» — 99-03-yaml-v2ext.md:124; «- oncology» — :125; «- eating_disorder» — :126; «- domestic_violence» — :127; «- pregnancy_or_planning» — :128; «- acute_pain» — :129 — —
10. «Протокол Red Flags работает по механике «мгновенный автомат + человеческая реакция в разумный срок»: при срабатывании триггер-леммы в рефлексии или Чек-Апе (суицид/самоповреждение, острая боль, домашнее насилие, онкология, анорексия/булимия, беременность/планирование)» (фрагмент строки) — 99-01-patch-v2.md:15 — —
11. «Отдельным правилом запрещено автоматическое связывание двух разных механизмов: красная зона — это аномалия Чек-Апа, а Red Flags — лемма-скрининг сообщений; эскалация из одного в другое возможна только вручную владельцем.» — I3-wave-c.md:111 — ✅
12. «rule: "red zone == Чек-Ап аномалия; Red Flags == лемма-скрининг. НЕ смешивать автоматически."» — I3-wave-c.md:591; «manual_escalation_only_via_owner: true» — :592 — ✅
— Действия за 60 секунд
13. «При срабатывании в течение 60 секунд происходит четыре вещи: участник переводится в `sleeping` через `author_pause` с причиной `red_flag`, отправляется одобренный юристом текст экстренной помощи, поднимается алерт обоим владельцам, и всё это фиксируется в append-only `red_flag_event` с перечнем сработавших лемм и весом.» — I3-wave-c.md:117 — ✅
14. «- transition participant: → sleeping (via author_pause, reason=red_flag)» — I3-wave-c.md:608; «- send message: red_flags_emergency_text (Legal-approved)» — :609; «- alert admin_topic (both owners)» — :610; «- append-only log: red_flag_event(pid, message_id, matched_lemmas, weight, at)» — :611 — ✅
15. «on_trigger_within_seconds: 60» — 99-03-yaml-v2ext.md:130; «simultaneous_actions:                       # ключевое: одновременно, не последовательно» — :131; «- set_course_state: sleeping» — :133; «- send_emergency_template» — :134 — —
16. «бот в течение не более 60 секунд одновременно (а) переводит курс участника в состояние sleeping, (б) отправляет участнику шаблон экстренных контактов (112, «Ясное утро» 8-800-100-0191, Телефон доверия 8-800-2000-122, рекомендация к профильному специалисту), (в) отправляет алерт Автору в выделенную тему Telegram-группы Автора с контекстом сработки; Автор реагирует» (фрагмент строки) — 99-01-patch-v2.md:15 — —
17. «active → sleeping: {trigger: any_of[user_pause, author_pause, pause_shadow, no_life, red_flag], actor: system_or_owner}» — I2-wave-b.md:301 — —
18. «INV-L-21: "Red Flags: auto-pause+emergency template ≤60сек; алерт Автору в тему Telegram-группы; append-only лог; человеческая реакция в разумный срок"» — 99-03-yaml-v2ext.md:325 — —
— sleeping и author_pause
19. «Авто-пауза в Д-27 и в Red Flags ставится как `author_pause`, но в И2 `author_pause` определена как ручное действие владельца, а `reason_code`/`reason` требуют расширения перечисления, иначе срабатывает чек `no_free_text_shadow_reason`.» — I3-wave-c.md:163 — ✅¹
20. «При этом правило `no_auto_escalation_to_red_flags` объявляет ручную эскалацию единственной, тогда как сам протокол Red Flags действует автоматически — противоречие внутри одного файла.» — I3-wave-c.md:163 — —
21. «author_pause:» — I2-wave-b.md:407; «fields: [author_pause_at, author_pause_until, author_pause_reason_code]» — :408; «command: /pause_author {pid} {duration} {reason_code}» — :410; «actor: owner_only» — :411; «quota: none» — :412; «hard_confirm_required: false  # обратимая операция» — :413 — —
22. «`sleeping` + `author_pause` + owner-review; «бан навсегда» становится отдельной» — I2-wave-b.md:43 — ✅
23. «4. **Red Flags Protocol** (Б5 + И3, авто-эскалация за 60 сек в `sleeping` + `author_pause(reason_class=red_flag)`» — build-order.md:52; «+ шаблон экстренных контактов). **Не нарушает NR-17.14** («бот никогда не банит»),» — :53; «удалены из FSM (Р477, И2). См. оригинал Архитектуры, стр. 293–294, 350.» — :55 — —
24. «| R477_TARGET | `B17.commands.block.target_state` | Р477 (И2) | `sleeping + author_pause(reason_class=block) + owner_review` | closed |» — OVERRIDES.md:49 — —
— Экстренный текст и контакты
25. «Он обязан содержать круглосуточный телефон доверия, чат-линии психологической помощи, короткую инструкцию что делать, прямое раскрытие факта, что бот поставлен на паузу, и подсказку о самостоятельном действии.» — I3-wave-c.md:119 — ✅
26. «Ему запрещены медицинские советы, диагнозы и упоминания лекарств, а также обещания вида «мы Вам ответим», «ждите», «скоро» — то есть всё, что заставляет человека в остром состоянии пассивно ожидать ответа.» — I3-wave-c.md:119 — ✅
27. «Текст помечен `pre-legal-review`, и отдельным пунктом зафиксировано, что Legal начинает его готовить с самого старта И3, чтобы к интеграции кода в И4 он был одобрен.» — I3-wave-c.md:119 — ✅
28. «- phone: телефон доверия (единый, круглосуточный)» — I3-wave-c.md:621; «- text_helpline: чат-линии психологической помощи» — :622; «- guidance: короткая инструкция что делать» — :623; «forbidden_content: медицинские советы, диагнозы, лекарства» — :624; «legal_status: pre-legal-review  # F2 равен по критичности» — :619 — ✅
29. «must_include: [phone_24_7, explicit_bot_pause_disclosure, self_action_hint]» — I3-wave-c.md:794; «must_not_include: ["мы Вам ответим", "ждите", "скоро"]» — :795 — ✅
30. «- "112"» — 99-03-yaml-v2ext.md:148; «- "Ясное утро (онко): 8-800-100-0191"» — :149; «- "Телефон доверия: 8-800-2000-122"» — :150; «- "Профильный специалист (для беременности — акушер-гинеколог)"» — :151 — —
31. «red_flags_emergency_text:» — I4-wave-d.md:361; «text_key: B5.red_flags_emergency» — :362; «legal_status: pre-legal-review  # BLOCKING PROD, Legal drafts NOW (from И3)» — :363 — —
32. «Два текста помечены как блокирующие прод: экстренный текст Red Flags (Д-11) и уведомление о завершении стирания (F2). Оба остаются в статусе `pre-legal-review`.» — I4-wave-d.md:291 — —
33. «X-DEBT-17: "red_flags_emergency_text — И3/И4 legal-gate"» — errata-unified.md:624; «"red_flags_emergency_text (Д-11) Legal-approved"» — :667 — —
— Журнал red_flag_event
34. «source: red_flag_event WHERE decision IS NULL» — B17-admin-panel-patch.md:587; «sla_reference: 24h from event.at» — :589 — —
35. «| `red_flags_log` | Б9 (Red Flags Protocol) / Б14 | Триггеры Red Flags и действия (60 сек, sleeping) |» — db-tables-index.md:58 — ✅
36. «trigger_log: append_only» — 99-03-yaml-v2ext.md:144; «author_reaction_log: append_only» — :145 — —
— Разбор владельцем и SLA
37. «Срок реакции владельца — 24 часа; при ложном срабатывании — снятие паузы и отметка `false_positive`, при подтверждении — эскалация по правовому протоколу.» — I3-wave-c.md:117 — ✅
38. «sla_owner_response: 24h» — I3-wave-c.md:612; «false_positive: /unpause_author + log false_positive» — :614; «confirmed: escalation path per Legal protocol» — :615 — ✅
39. «- name: /red_flags_review» — B17-admin-panel-patch.md:386; «params_schema: {event_id, decision, note}» — :389; «decision_enum: [false_positive, confirmed_escalate, needs_more_info]» — :390; «sla_owner_response: 24h» — :391; «covers: [Д-11]» — :394 — —
40. «| SLA-2 | Ответ владельца на алерт Red Flags | 60 сек авто-эскалация в `sleeping` | И3 |» — C-registries.md:151 — —
41. «Автор реагирует в разумный срок (ориентир — 24 часа, не как жёсткое обязательство, а как индустриальная норма разумного срока), решение Автора фиксируется append-only; бот не оценивает степень угрозы, только эскалирует» (фрагмент строки) — 99-01-patch-v2.md:15 — —
42. «sla_hours_reference: 24              # ориентир, не жёсткая гарантия» — 99-03-yaml-v2ext.md:139; «formulation_in_offer: "в разумный срок"» — :140; «escalation_on_miss: none_configured_solo_operator   # ← Автор один» — :141; «author_decisions: [resume, keep_paused, initiate_refund_art32, escalate_to_specialist]» — :142; «bot_scope: escalate_only_no_severity_assessment» — :146 — —
43. «| `/red_flags_review`             | OK     | OK       | OK           | OK          | WARN        | WARN        | WARN            | —      |» — 17-07-matrix-command-state.md:52; «| `/red_flags_review`             | Y     | Y         | —       | —      |» — 17-08-matrix-command-role.md:43; «`/red_flags_review` — Б9.» (фрагмент) — 17-01-command-catalog.md:20 — —
44а. «- {role: owner, capability: red_flags_review, allow: true, sla: 24h}» — I3-wave-c.md:693 — ✅
44б. «реакции на пересмотр красной зоны и на Red Flags имеют SLA 24 часа.» (фрагмент строки) — I3-wave-c.md:137 — — (исправил ШТАБ: в блоке окна склейка через «…»)
— Метрики и риски
45. «Доля ложных срабатываний измеряется метрикой `red_flags_false_positive_rate` и раз в месяц пересматривается Legal для калибровки лемм.» — I3-wave-c.md:119 — ✅
46. «name: red_flags_false_positive_rate» — I3-wave-c.md:627; «formula: false_positives / total_triggers» — :628; «review: monthly by Legal (calibrate lemmas)» — :629 — ✅
47. «RISK-L-14:» — I3-wave-c.md:846; «title: "Red Flags SLA 24ч vs ночные срабатывания"» — :847; «mitigation: "emergency_text содержит 24/7 helpline + explicit bot pause disclosure"» — :848; «severity: high  # безопасность участника» — :849; «monitored_metric: red_flags_response_latency (p95)» — :850 — ✅
48. «RISK-L-14:» — I4-wave-d.md:957; «title: "Red Flags SLA 24h vs nighttime triggers"» — :958; «status: CLOSED via texts_from_prior_waves.red_flags_emergency_text» — :961; «monitored_metric: red_flags_response_latency (p95)» — :962 — —
49. «ночные срабатывания Red Flags против SLA 24 часа (высокая критичность — закрывается круглосуточной линией и прямым раскрытием паузы в тексте)» (фрагмент строки) — I3-wave-c.md:145 — ✅
50. «Попытка оставить только RISK-L-01…05 отклонена: среди выпадавших есть риск уровня high (RISK-L-14, Red Flags ночью) и безопасность-критичный RISK-L-06 (потеря ключей владельцами).» — errata-unified.md:44 — —
51. «| RISK-L-02 | Отсутствие медицинской вычитки врачом | Оператор | Принят оператором; красная зона / Red Flags идут на pre-legal-review | Accepted |» — C-registries.md:52 — —
— Права и роли, Д-12
52. «Рядом стоит терминологический запрет по ФЗ-323 (Д-12): версионируемый список диагнозов по МКБ-10, названий лекарств и врачебных назначений, которым проверяются все исходящие тексты Чек-Апа, красной зоны, Red Flags и рефлексий; попадание в список блокирует релиз.» — I3-wave-c.md:121 — ✅
53. «Проверяется на всех текстах Чек-Апа + красной зоны + Red Flags + рефлексий (out-going).» — I3-wave-c.md:637; «ci_check: pre-release scan against blacklist → block if hit» — :638; «covers: [Д-12]» — :639 — ✅
54. «INV-L-09: "нет free-form генерации в красной зоне/Red Flags — только шаблоны"» — 99-03-yaml-v2ext.md:317; «INV-L-33: "Red Flags: бот не оценивает степень угрозы, только эскалирует"» — :334 — —
55. «Три несовместимости патча Б17 с И3 (`/erasure_finalize_before_cooling_off` против отсрочки 14 дн., автоэскалация в Red Zone за 60 сек, роли `finance`/`moderator`) единым ERRATA-слоем **не рассмотрены** и остаются решением Автора; до него действуют более строгие требования И3.» (фрагмент строки) — I3-wave-c.md:17 — ✅
— Блокеры прода
56. «- CRITICAL: red_flags_emergency_text (Д-11) Legal-approved» — I4-wave-d.md:1042 — —
57. «- name: red_flags_text_pre_legal_review_blocks_release» — I4-wave-d.md:854; «config_validation: legal_status must be approved» — :855; «covers: [Д-11 gate]» — :856 — —
58. «1. Каждый обязательный клиентский текст помечен `verified_by: legal_block` (12 текстов из юрблока + Д-25…Д-28 + F1 + `red_flags_emergency_text` + Ш21 из И3» (фрагмент строки) — C-registries.md:165 — ✅¹ (исправил ШТАБ: обрезано до сверенной части; в блоке окна хвост через «…»)
59. «шаблон Red Flags с экстренными контактами» (фрагмент строки) — 99-01-patch-v2.md:15 — —; «Приоритет boot_gate: курс не стартует, если хотя бы один из обязательных текстов не оформлен и не помечен verified_by: legal_block» (фрагмент строки) — 99-01-patch-v2.md:15 — — (исправил ШТАБ: в блоке окна склейка «Правовой контур настраивается… ; шаблон…»)
— Добавил ШТАБ (пропущено окном, С2)
60. «red_flags_protocol» (фрагмент строки contains) — I3-wave-c.md:10 — ✅
61. «Безопасность участника: сканер Red Flags изолирован — его падение не блокирует основной поток, но и его срабатывание не зависит от готовности остальной системы.» — I3-wave-c.md:153 — ✅
62. «Текст экстренной помощи ограничен с двух сторон: обязателен круглосуточный контакт и раскрытие факта паузы, запрещены медицинские советы и любые формулировки, побуждающие пассивно ждать ответа.» — I3-wave-c.md:153 — ✅

## 3. Т3 Рабочие файлы
1. «21. Red Flags (60 с в sleeping, author_pause, экстренные контакты). А 1, Р 1.» — docs/process/PLAN.md:78 — —
2. «Запас: PLAN §5 п.21 Red Flags или п.24 session_jwt — сначала окно ИССЛЕДОВАНИЕ, потом карточка.» — docs/process/SHTAB-DEBTS.md:40 — —
3. «/support_inbox с подменю open_tickets, red_zone_reviews, red_flags_reviews, refund_appeals (I4 §8 E2).» (фрагмент строки) — docs/process/SHTAB-DEBTS.md:44 — —
4. «П.21 (Red Flags) не в пачке — только пересечения (§5).» — docs/research/pause-1.md:3 — ✅
5. «| Флаги пауз | BLOCKING_FLAGS: pause_user, pause_shadow, author_pause, block_lives, ban_mod, freeze_unpaid; плюс author_pause_reason IS NULL — «часы» и лестница пропускают | life_ops.py@2ca16c9 |» — docs/research/pause-1.md:20 — ✅¹
6. «Red Flags (п.21): author_pause — kind author в participant_pauses, флаг author_pause уже в BLOCKING_FLAGS; CHECK kind заложить в T1 сразу. «60 с в sleeping» — тот же переход, что у /block: одно общее событие.» — docs/research/pause-1.md:50 — ✅¹
7. «нужна причина sleeping (lives / block / red_flag), иначе возврат жизни «разбудит» заблокированного.» (фрагмент строки) — docs/research/pause-1.md:49 — ✅¹
8. «I2 fsm — active → sleeping по any_of [user_pause, author_pause, pause_shadow, no_life, red_flag].» (фрагмент строки) — docs/research/pause-2.md:8 — ✅
9. «| — | author_pause без квоты (17-04: «обёртка pause_shadow») | kind author; команда — Панель |» — docs/research/pause-2.md:23 — ✅
10. «Канон: I2 — sleeping по user_pause, author_pause, pause_shadow, no_life, red_flag; выход — pause_removed_and_lives_ok.» (фрагмент строки) — docs/research/pause-2.md:32 — ✅
11. «фаза производная: sleeping, если есть флаг из {pause_user, author_pause, pause_shadow, block_lives, ban_mod, флаг Red Flags}, иначе active.» (фрагмент строки) — docs/research/pause-2.md:33 — ✅¹
12. «author_pause и тайная бюджет не тратят.» (фрагмент строки) — docs/research/pause-2.md:70 — —
13. «Р2 SLEEP_FLAGS = pause_user, author_pause, pause_shadow, block_lives, ban_mod (Red Flags добавят позже) [канон I2 через pause-2 §4];» (фрагмент строки) — docs/research/sleep-1.md:18 — ✅
14. «при флаге из BLOCKING_FLAGS (pause_user, pause_shadow, author_pause, block_lives, ban_mod, freeze_unpaid) участник полностью пропускается;» (фрагмент строки) — docs/research/sleep-1.md:9 — ✅

## 4. Т4 Код как сейчас (со слов окна, ШТАБом не сверено)
1. migration 0001 — status_flags | 2026_09_23_1700-0001_init_init.py:56 | «status_flags        text[] NOT NULL DEFAULT '{}',  -- модификаторы: pause_user, pause_shadow, author_pause, block_lives, ban_mod, freeze_unpaid» — —
2. migration 0001 — author_pause_reason | 2026_09_23_1700-0001_init_init.py:57 | «author_pause_reason text,                   -- Р477: reason_class при sleeping+author_pause (block, red_flag, etc.)» — —
3. migration 0013 — права app_bot | 2026_11_06_1200-0013_bot_card_bot_card.py:32 | «author_pause_reason, updated_at, projector_version, last_seen_publish_epoch,» — —
4. BLOCKING_FLAGS | apps/api/app/life_ops.py:75 (строки 74–76) | «    "pause_user", "pause_shadow", "author_pause", "block_lives", "ban_mod", "freeze_unpaid"» — —
5. SLEEP_FLAGS | apps/api/app/projector.py:235 | «SLEEP_FLAGS = ("pause_user", "author_pause", "pause_shadow", "block_lives", "ban_mod")» — —
6. PAUSE_FLAGS | apps/api/app/pause_rules.py:36 | «PAUSE_FLAGS = ("pause_user", "author_pause", "pause_shadow")» — —

## 5. Расхождения
1. А: «      actor: owner_only» — I2-wave-b.md:411 (—) — Б: «- transition participant: → sleeping (via author_pause, reason=red_flag)» — I3-wave-c.md:608 (✅)
2. А: «При этом правило `no_auto_escalation_to_red_flags` объявляет ручную эскалацию единственной, тогда как сам протокол Red Flags действует автоматически — противоречие внутри одного файла.» — I3-wave-c.md:163 (—) — Б: «- transition participant: → sleeping (via author_pause, reason=red_flag)» — I3-wave-c.md:608 (✅)
3. А: «sla_hours_reference: 24              # ориентир, не жёсткая гарантия» — 99-03-yaml-v2ext.md:139 (—) — Б: «sla_owner_response: 24h» — I3-wave-c.md:612 (✅)
4. А: «scan_targets: [reflections, checkup_answers, support_messages]» — 99-03-yaml-v2ext.md:122 (—) — Б: «scope: any user-generated message (reflections, support, mini_app inputs)» — I3-wave-c.md:600 (✅)
5. А: «Автор реагирует в разумный срок (ориентир — 24 часа, не как жёсткое обязательство, а как индустриальная норма разумного срока)» — 99-01-patch-v2.md:15 (—) — Б: «Срок реакции владельца — 24 часа» — I3-wave-c.md:117 (✅)
6. А: «**D-21.** Автоматизация vs ручное управление: запрет авто-эскалации в Red Zone противоречит протоколу `red_flags`, автоматически переводящему в `sleeping` за 60 сек.» — appendix/D-source-defects.md:52 (—) — Б: «manual_escalation_only_via_owner: true» — I3-wave-c.md:592 (✅)

## 6. Не нашёл (со слов окна, ШТАБом не сверено)
- red_flag_event в apps/api/app; red_flag_event, red_flags в apps/bot/bot; red_flags_response_latency в apps/**; reason=red_flag в apps/**; red_flags_false_positive_rate в apps/**, docs/process/**; экстренн в apps/**; helpline в docs/process/**, apps/**.
- Red Flags, red_flag, author_pause, лемм, 60 секунд, Д-11, Д-12 в docs/decisions/DECISIONS.md (подтверждено Git Bash Автора @9371567: grep red / RF / author_pause / экстренн — пусто).
- Red Flags, red_flag, red_flag_event, 60 секунд в docs/architecture/02-access-lives-pause.md.
- Д-11 в docs/process/PLAN.md, docs/process/SHTAB-DEBTS.md; Д-12 в docs/process/PLAN.md.
- сокращено окном: попарные отсутствия остальных слов темы в остальных дополнительных файлах.
- Не сверено (добавил ШТАБ): I3-wave-c.md:143 — по grep Автора строка про перенос в И4 содержит слово темы; цитата не выписана. Строки I3 :762 «- red_flags_emergency_text (pre-legal-review → Legal)», :774 «- alerts routing for red_flags/red_zone_review», :818–819 «red_flags_text_early_start:» / «action: Legal begins drafting red_flags_emergency_text at И3 start» — ✅ по выводу Автора, окно их не выписало.

## 7. Прочитано
- Окном: DECISIONS.md целиком 1–33; R-2026-11-15.md целиком 1–118; I3-wave-c.md целиком 1–879 (со слов окна). Остальное — по grep ± 5 строк: I4 (287–293, 359–373, 852–866, 954–964, 1040–1044 из 1072); B17 (384–396, 583–590 из 823); errata (42–46, 198–202, 622–626, 665–669 из 675); I2 (293–305, 405–415, 435–442 из 739); I1 (98–102, 551–555 из 580); OVERRIDES (47–51 из 76); 02, 05, 07, 00-glossary, 17/, 99-01, 99-03 (118–160, 300–335 из 352), C-registries (50–54, 149–153, 163–167 из 183), D-source (50–54 из 79), build/, PLAN (76–80), SHTAB-DEBTS (38–46), pause-1, pause-2, sleep-1, apps/api/app, миграции 0001 и 0013, apps/bot/bot.
- ШТАБом 28.11: I3-wave-c.md по hash — до раздела Fail-safe (C.8–C.12 и :153; чтение обрезано на 10 000 токенов); Git Bash Автора @9371567 — sed I3 :10, :17, :111, :115, :117, :119, :121, :137, :143, :145, :153, :163 (до 150 симв.), :590–639, :693, :762, :774, :793–795, :818–819, :846–850; R-2026-11-15:41; I2:43; db-tables-index:58; 17-01:20 (до 200 симв., фрагмент №43 не виден); C-registries:165 (до 260 симв.); 99-01 grep «Правовой контур…»; pause-1 :3, :20, :49, :50; pause-2 :8, :23, :32, :33, :70 (до 200 симв.); sleep-1 :9, :18.
- Самопроверка окна: «С1 ✅ кругов 1 · С2 ✅ добавлено 0 · С3 ✅ исправлено 0, удалено 0 · С4 ✅ · С5 ✅ · С6 ✅ · С7 ✅ удалено 0 · С8 ✅». При приёмке найдено: С2 — пропущены I3 :10, :143, :153; С3 — склейки в Т2 №44, №58, №59.

КОНЕЦ rf-1.md
