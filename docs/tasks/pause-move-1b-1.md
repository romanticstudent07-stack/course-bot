# pause-move-1b-1 — Mini App: очередь, отправка и клиент API для «Перенести паузу»

## 1. Паспорт
- id: pause-move-1b-1 · заголовок PR: «pause-move-1b-1: вид операции reschedule в очереди пауз (miniapp)» · ветка: feat/pause-move-1b-1.
- Исполнитель: Агент Sonnet 5 (Р1) или КОДЕР — выбирает ШТАБ. Ветка карточки: docs/tasks-pause-move-1b. Hash main: 9b29d61.
- Зависит от: pause-move-1a1 (в main). Миграций нет. Следующая: pause-move-1b-2 (кнопка и экран) — начинать после мержа этой.
- Основание: docs/research/pause-move-1.md §3, §5, §6; docs/tasks/pause-move-1a1.md §7, §15. Правило К — docs/process/CANON-CHECK.md.
  Сначала прочитай docs/decisions/DECISIONS.md целиком.
- Метки К-6: [канон §] · [Автор ОК 07.12, решил ШТАБ К-5] · [решил ШТАБ К-5] · [по коду @9b29d61] · [ШТАБ-тех].

## 2. Цель
Очередь пауз Mini App получает четвёртый вид операции — reschedule (тело {pause_id, shift_days}, X-Client-Op-Id), по образцу cancel.
Клиент API получает postPauseReschedule и поле can_reschedule в типе ответа GET /pause. Два новых бизнес-409 очищают слот
и дают исход business. Кнопки и экрана здесь нет — это 1b-2.

## 3. Решения Автора (дословно, research §6; [Автор ОК 07.12, решил ШТАБ К-5])
- В1 = А: «перенос только вперёд, на +1 или +2 дня от даты начала в заявке; длина паузы та же».
- В2 = А: «одну паузу можно перенести один раз. Защита — маркер pause_reschedule:{pid}:{pause_id}, без миграции».
- В3 = А: «переносить можно только паузу, которая ещё не началась (нет ключа часов pause_start)».
- R-2026-11-26 §1: пауза — только в Mini App; «Перенести» — отдельная задача api + miniapp.

## 4. Выдержки и что уже в main
- 02 П.7 (через research §1): «отменить или перенести паузу самостоятельно в любое время. Перенос — максимум на 2 дня,
  с алертом Автору. Перенос — это правка уже взятой паузы (доп.опция), он НЕ добавляет новую паузу».
- 02 YAML pause.reschedule: allowed_shift_max: 2; consumes_limit: false; alerts_author: true.
- Контракт: docs/architecture/build/miniapp-api-contract.yaml:395 — can_reschedule в required ответа GET /pause;
  :470 — /miniapp/v1/pause/reschedule. Последний sync — bc1d24a. [канон, сверил ШТАБ]
- В main [по коду @9b29d61, Git Bash ШТАБа]: POST /miniapp/v1/pause/reschedule и поле can_reschedule в GET /pause
  (apps/api/app/routers/pause.py:24, 255, 468, 503); проектор v10 применяет pause_rescheduled; бот шлёт Автору алерт moved (#374).
- Коды 409 [по коду @9b29d61, сверил ШТАБ]: pause.py:308 PAUSE_NOT_RESCHEDULABLE «Паузу уже нельзя перенести.»;
  :314 PAUSE_ALREADY_RESCHEDULED «Паузу уже переносили.»; :967–968 — PAUSE_NOT_RESCHEDULABLE / PAUSE_ALREADY_RESCHEDULED /
  IDEMPOTENCY_CONFLICT. apps/api/** не открывать.
- Контракт 1a1 §7: тело {pause_id: int ≥ 1, shift_days: 1..2}, заголовок X-Client-Op-Id (UUID4); 202 {"status":"accepted"} —
  принят или повтор того же op с тем же телом; 404 PARTICIPANT_NOT_FOUND; 422 VALIDATION_ERROR; 401, 429 + Retry-After, 503.

Канон и решения: (а) 02 П.7, YAML pause.reschedule; contract :395, :470; I4 R339 (коллизия op-id — как сейчас в pauseQueue.ts).
(б) Противоречий с DECISIONS.md нет. (в) Правок DOCS нет — контракт уже в main (sync bc1d24a). (г) Правок канона нет.

## 5. ЧТО ПРОЧИТАТЬ
AGENT-BRIEF.md 17,1 КБ; docs/decisions/DECISIONS.md 8,2; docs/process/CANON-CHECK.md 4,9; эта карточка ≈ 9;
apps/miniapp/src/api/client.ts 31,6; apps/miniapp/src/components/pauseQueueStore.ts 10,2;
apps/miniapp/src/components/pauseQueue.ts 11,3; apps/miniapp/src/components/pauseSend.ts 2,3;
тесты (раздел 9): pauseSend.test.ts, pauseQueue.test.ts, pauseQueueStore.test.ts — размеры даёт ШТАБ в промпте.
Чтение ≈ 95 КБ + три тест-файла. docs/architecture/**, apps/api/**, pause.ts, pausedScreen.ts, PausedPage.tsx не открывать.

## 6. Файлы
Изменить: apps/miniapp/src/api/client.ts; apps/miniapp/src/components/pauseQueueStore.ts;
apps/miniapp/src/components/pauseQueue.ts; apps/miniapp/src/components/pauseSend.ts;
apps/miniapp/src/components/pauseSend.test.ts; apps/miniapp/src/components/pauseQueue.test.ts;
apps/miniapp/src/components/pauseQueueStore.test.ts. Пути тестов сверяет ШТАБ. Создать и удалить — нет.

## 7. Правки кода
client.ts, раздел «Паузы»:
- В PauseStatus после refusal/start_date добавить
      /** Перенос паузы возможен (pause-move-1a1). Контракт держит поле обязательным (contract :395);
       *  клиент читает терпимо: нет поля = false, чтобы не зависеть от порядка выката. */
      can_reschedule?: boolean;
  [решил ШТАБ К-5]
- Новый тип рядом с PauseTargetBody:
      export interface PauseRescheduleBody {
        pause_id: number;
        /** 1 или 2 (В1 = А). */
        shift_days: 1 | 2;
      }
- Новая функция после postPauseResume, по её образцу:
      export const postPauseReschedule = (body: PauseRescheduleBody, clientOpId: string) =>
        apiRequest<PauseAcceptedOut>('/miniapp/v1/pause/reschedule', { method: 'POST', body, clientOpId });
  Docstring: «Перенос не начавшейся паузы на +1 или +2 дня → 202 {"status":"accepted"}. Ошибки: 404 PARTICIPANT_NOT_FOUND;
  409 PAUSE_NOT_RESCHEDULABLE / PAUSE_ALREADY_RESCHEDULED / IDEMPOTENCY_CONFLICT; 422 VALIDATION_ERROR; 401, 429 + Retry-After, 503.»
- В шапке раздела «Три POST вызывает только…» заменить на «Четыре POST (request, cancel, resume, reschedule) вызывает только…».
pauseQueueStore.ts:
- PauseOpKind = 'request' | 'cancel' | 'resume' | 'reschedule'.
- PauseOpArgs: добавить вариант { pause_id: number; shift_days: 1 | 2 }.
- KINDS: добавить 'reschedule'.
- parseArgs: ветка kind === 'reschedule' ДО общей ветки pause_id. Она проходит, только если pause_id — number и
  Number.isSafeInteger, и shift_days === 1 или shift_days === 2 (строгое сравнение: '1', 1.5, 0, 3 → null).
  Возвращает { pause_id, shift_days }, лишние поля отбрасывает.
- PAUSE_DB_VERSION не менять: формат слота тот же, добавился только вид. Шапку файла дополнить строкой о reschedule.
pauseQueue.ts:
- BUSINESS_409 дополнить: 'PAUSE_NOT_RESCHEDULABLE', 'PAUSE_ALREADY_RESCHEDULED'. Без этого коды уйдут в stopped.
- IDEMPOTENCY_CONFLICT в BUSINESS_409 НЕ добавлять: его уже разбирает ветка conflict (setWipePending, отправка закрыта).
pauseSend.ts:
- Импорт postPauseReschedule и type PauseRescheduleBody; в switch новая ветка
      case 'reschedule':
        return postPauseReschedule(slot.args as PauseRescheduleBody, slot.opId);
- Шапка: «Единственное место вызова четырёх POST /pause/*: request, cancel, resume, reschedule».
tsc: если ошибка указывает на ещё одно место, где перебираются виды PauseOpKind, — открой только этот файл
и перечисли его в PR (AGENT-BRIEF §1).

## 8. БД
Нет.

## 9. Тесты
Задетые (правило «Т»; git grep ШТАБа + прочитаны ШТАБом целиком @9b29d61). Существующие проверки при необязательном поле не падают.
1. pauseSend.test.ts:
   - в фабрику vi.mock('../api/client.ts') добавить postPauseReschedule: vi.fn(async () => ({ status: 'accepted' }));
   - новый тест: слот reschedule {pause_id: 9, shift_days: 2} → postPauseReschedule вызван с [{pause_id: 9, shift_days: 2}, opId слота];
   - тест «по исходнику»: регэксп postPause(Request|Cancel|Resume) → postPause(Request|Cancel|Resume|Reschedule);
     ожидание то же: ['api/client.ts', 'components/pauseSend.ts'].
2. pauseQueue.test.ts: в it.each бизнес-409 (сейчас 4 кода) добавить PAUSE_NOT_RESCHEDULABLE и PAUSE_ALREADY_RESCHEDULED;
   ожидание то же — слот очищен, исход business.
3. pauseQueueStore.test.ts: новый тест parseArgs для reschedule — shift_days 1 и 2 проходят; 0, 3, '1', 1.5 и pause_id
   не безопасное целое → слот отброшен (null). По образцу проверок файла; точные строки даёт ШТАБ до промпта.
Не задеты: nav.test.ts:60, pauseMenu.test.ts:91 (not.toContain('postPause') — новый вызов только в client.ts и pauseSend.ts),
pauseMenu.test.ts:46. Упал тест вне списка → не чинить, «тест X вне списка» в ИТОГ, стоп.
Цель: bash tools/check.sh miniapp (цель сверит ШТАБ). CI не ждать.

## 10. Живые проверки
До мержа — ничего. После выката 1a1 + 0023 + 1a2 + bot-pause-move-1 + 1b одним шагом (PLAN §4) — по карточке 1b-2 §10, аккаунт А2.

## 11. Запреты
AGENT-BRIEF §3. Не трогать: apps/api/**, apps/bot/**, docs/architecture/**, pause.ts, pausedScreen.ts, PausedPage.tsx,
pauseMenu.ts, drafts.ts, версию БД очереди, обработку IDEMPOTENCY_CONFLICT, backoff, гейт и lock.
Новых зависимостей нет. В лог и тексты — без реальных ID. День 6, ban_mod и Панель не трогать.

## 12. Критерии готовности
Правки раздела 7 сделаны; задетые тесты 1–3 исправлены, новые добавлены; check miniapp зелёный; в PR — прочитанные файлы
и каждое отличие от карточки.

## 13. Оценка
Ставит ШТАБ.

## 14. РЕВЬЮЕР
Нет: initData, 18+, согласия, rate-limit, роли/GRANT и оплату задача не трогает.
