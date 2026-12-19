---
file: normative/OVERRIDES.md
title: "Реестр ERRATA-переопределений: как читать патчи с оговорками"
status: активный
doc_version: "overrides v1.0"
contains: [навигация по OVERRIDES.yaml, правило чтения, примеры]
---

# OVERRIDES.md — как правильно читать патчи

Этот файл — навигатор к машиночитаемому реестру
[OVERRIDES.yaml](OVERRIDES.yaml). Он объясняет, зачем реестр нужен и как им
пользоваться.

## Зачем этот реестр существует

В патчах И1/И2/И4 и в патче Б17 YAML-блоки перенесены **вместе с уже
отменёнными значениями**. Прозаическая врезка сверху говорит правду
(«Переопределено ERRATA-UNIFIED»), но сам YAML остаётся «историческим
снимком» — так требует оригинал Архитектуры.

Проблема: **человек, читающий врезку, знает правду; агент, парсящий YAML
напрямую, — не знает.** Он получает 6 устаревших значений (`materialized_view`,
`default_src: 'none'`, `publish_epoch.owner_block: B10`,
`risk_registry_total: 19`, дубль `db_role` в И2, `banned_*` как целевое
состояние `/block`).

Файл [OVERRIDES.yaml](OVERRIDES.yaml) закрывает этот пробел: он
собирает все переопределения в один машиночитаемый список.

## Правило чтения (обязательное)

1. Прочитать YAML из целевого патча (И1/И2/И4/Б17).
2. Применить поверх все записи из `OVERRIDES.yaml`, у которых
   совпадает поле `path`.
3. Итоговое значение — из `OVERRIDES.yaml`, не из патча.
4. Если пути нет в `OVERRIDES.yaml` — значение из патча каноническое.

## Что сейчас в реестре (21 запись)

| id | Путь | Отменено чем | Каноническое значение | Статус |
|---|---|---|---|---|
| E1 | `I2.participant_state_contract.storage.projection.kind` | ERRATA E1 | `regular_table_populated_by_projector` | closed |
| E2 | `I4.mini_app_client.csp_header.default_src` | ERRATA E2 | `'self'` + allowlist | closed |
| E3 | `B17.hard_confirm.paste_blocked` | ERRATA E3 + И2 п.15 | `true` (UX-слой) + `risk_status: mitigated_by_multilayer` | mitigated_by_multilayer |
| E4 | `I4.totals.risk_registry_total` | ERRATA E4 NOTE1 | `22` | closed |
| FIX1 | `I1.glossary_patch.new_entities_v3_5.publish_epoch.owner_block` | ERRATA FIX1 | `B14` | closed |
| N02 | `I2.read_only_enforcement` | нормализация | `db_roles: [...]` (список из 2 записей) | closed |
| R477_TARGET | `B17.commands.block.target_state` | Р477 (И2) | `sleeping + author_pause(reason_class=block) + owner_review` | closed |
| OPEN_A | `B17.commands.erasure_finalize_before_cooling_off` | И3 (не рассмотрено ERRATA) | недоступна до решения Автора | open_author_decision |
| OPEN_B | `B17.roles.moderator.card_visibility` | роль не определена | не разграничивать до решения Автора | open_author_decision |
| OPEN_C | `I3.red_zone.auto_escalation_60s` | разъяснение | разрешена (эскалация в sleeping, не banned) | closed |
| AD-01 | `I4.mini_app_client.R339_indexeddb_cache.conflict_ux.on_server_409` | Автор 21.11.2026, врезка AD-01 в И4 | очистка и аудит только при доказанной коллизии op-id; бизнес-409 не удаляет черновики | closed |
| AD-02 | `I4.mini_app_client.R339_indexeddb_cache.write_queue` | Автор 21.11.2026, врезка AD-02 в И4 | минимальные метаданные очереди пауз; удаление при завершении и полный wipe при смене пользователя; остальные требования R380 сохранены | closed |
| AD-03 | `I2.idempotency_keys.ttl_by_kind` | course-bot pause-api-a2 (#286), врезка AD-03 в И2 | + `pause_request: 3650 days` | closed |
| AD-04 | `I2.idempotency_keys.stable_key_recipes.user_pause_grant` | pause-api-a2 (#286), врезка AD-03 в И2 | `pause_request:{pid}:{client_op_id}` | closed |
| AD-05 | `I4.mini_app_client.R370_R371_silent_reauth` | Автор R-2026-11-29 §1, §2 | без periodic; продление до exp и перед действием; 401 → POST /auth и один повтор | closed |
| AD-06 | `I2.life_ops.transaction_pattern.sql` | course-bot lock-1a (#353), врезка AD-06 в И2 | `hashtext('participant:' || pid)` вместо `'life:'`; один замок участника | closed |
| AD-07 | `I4.mini_app_client.csp_header.img_src` | Автор R-2026-11-26 §6, врезка AD-07 в ERRATA (t5n-1e) | E2 img-src + `https://t.me https://*.telesco.pe` (аватар заставки) | closed |
| AD-08 | `I2.pause_semantics.user_pause.quota` | Автор Р-6а, Р-20, врезка AD-08 в И2 | годовой цикл с 00:00 первого дня задания; 1 пауза на Этап; сброс при restart_paid | closed |
| AD-09 | `I4.onboarding_finalization.E2_support.routing` | Автор Р-19, врезка AD-09 в И4 | «Помощь» в «Меню»; без темы на участника; ответ ✉️ | closed |
| AD-10 | `I4.mini_app_client.csp_header.covers` | Автор R-2026-12-03, врезка AD-10 в И4 | `[R372]` | closed |
| AD-11 | `I4.telegram_topics.write_via_bot_flow` | Автор Р-19; 08 §8.8; врезка AD-11 в И4 | поток Автора: ✉️ → предпросмотр → «Отправить»; участник — только «Помощь» | closed |

## Как связано с другими файлами

- [CANONICAL-SOURCES.md](../CANONICAL-SOURCES.md) — общий арбитр источников
  (верхний файл vs подпапка). Теперь ссылается на этот реестр.
- [E-yaml-normalizations.md](../appendix/E-yaml-normalizations.md) — реестр
  синтаксических нормализаций (N-01 удаление дубля `forbidden_auto_transitions_to`,
  N-02 нормализация дубля `db_role`).
- [D-source-defects.md](../appendix/D-source-defects.md) — дефекты источника
  (D-01…D-31), не являющиеся ERRATA-переопределениями.

## Что делать, если нашли новое переопределение

1. Добавить запись в [OVERRIDES.yaml](OVERRIDES.yaml) с новым `id`.
2. Обновить таблицу выше.
3. Прогнать `bash tools/checks.sh` — должен пройти чек `overrides_registry_present`.

## CI-защита

Проверка `overrides_registry_present` в `tools/checks.sh` гарантирует, что
файл `OVERRIDES.yaml` существует и содержит записи `E1`, `E2`, `E4`, `FIX1`,
`R477_TARGET`, `N02`. При отсутствии — релиз блокируется.
