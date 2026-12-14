# pause-move-1b-2 — Mini App: кнопка «Перенести» и экран «пауза потрачена»

## 1. Паспорт
- id: pause-move-1b-2 · заголовок PR: «pause-move-1b-2: кнопка Перенести и текст stage_taken (miniapp)» · ветка: feat/pause-move-1b-2.
- Исполнитель: Агент Sonnet 5 (Р1) или КОДЕР — выбирает ШТАБ. Ветка карточки: docs/tasks-pause-move-1b. Hash main: 9b29d61.
- Зависит от: pause-move-1b-1 — начинать после её мержа (тип 'reschedule', PauseOpArgs, can_reschedule). Миграций нет.
- Основание: docs/research/pause-move-1.md §3, §6 (В4); docs/tasks/pause-move-1a1.md §7, §15. Правило К — docs/process/CANON-CHECK.md.
  Сначала прочитай docs/decisions/DECISIONS.md целиком.
- Метки К-6: [канон §] · [Автор ОК 07.12, решил ШТАБ К-5] · [Автор, канон проверен] · [решил ШТАБ К-5] · [по коду @9b29d61] · [ШТАБ-тех].

## 2. Цель
На экране /paused у заявленной, ещё не начавшейся паузы две кнопки: «Перенести на 1 день» и «Перенести на 2 дня».
Они видны только при can_reschedule === true. Нажатие ставит операцию reschedule через координатор pause.ts.
При refusal = stage_taken экран говорит, что пауза Этапа потрачена, и отправляет в «Помощь» через «Меню».

## 3. Решения Автора
- В1–В3 (research §6, [Автор ОК 07.12, решил ШТАБ К-5]): «перенос только вперёд, на +1 или +2 дня от даты начала в заявке;
  длина паузы та же»; «одну паузу можно перенести один раз»; «переносить можно только паузу, которая ещё не началась».
- В4 = Б: «если пауза Этапа потрачена (refusal = stage_taken), участник видит экран-заглушку «пауза потрачена — напишите в Помощь».
  Кнопку «Запросить дополнительную» и /pause_grant делаем вместе с ядром Панели».
- «Помощь» — только в «Меню», кнопки на экране паузы нет, только текст «Меню → Помощь»
  [Автор, канон проверен: R-2026-11-26.md:66–70 §4, DECISIONS.md:7 и :31].

## 4. Выдержки и что уже в main
- 02 П.7 (через research §1): «Перенос — максимум на 2 дня, с алертом Автору… НЕ добавляет новую паузу».
- 02 П.9: после израсходования лимита сообщить «пауза потрачена» и предложить запросить доп. (запрос — с ядром Панели).
- Контракт: miniapp-api-contract.yaml:395 (can_reschedule в required GET /pause), :470 (/pause/reschedule); sync bc1d24a.
- По коду @9b29d61: отдельного экрана «пауза потрачена» нет. pausedView при pause = null и !can_request даёт вид refused
  с текстом REFUSAL_TEXTS[refusal], для stage_taken — «Пауза на этом Этапе уже была.». Экран не нужен — меняется текст.
- 1a1 §7: до применения проектором GET /pause отдаёт старые даты и can_reschedule = false (маркер есть).
  Поэтому после принятого переноса нужно сообщение, иначе участник не поймёт, что перенос принят.
- Коды 409 (сверил ШТАБ, pause.py:308, :314): PAUSE_NOT_RESCHEDULABLE «Паузу уже нельзя перенести.»;
  PAUSE_ALREADY_RESCHEDULED «Паузу уже переносили.». В очереди это бизнес-409 (1b-1), исход business.
Канон и решения: (а) 02 П.7, П.9; contract :395, :470; R-2026-11-26 §1, §4. (б) Противоречий с DECISIONS.md нет.
(в) Правок DOCS нет. (г) Правок канона нет.

## 5. ЧТО ПРОЧИТАТЬ
AGENT-BRIEF.md 17,1 КБ; docs/decisions/DECISIONS.md 8,2; docs/process/CANON-CHECK.md 4,9; эта карточка ≈ 9;
apps/miniapp/src/components/pause.ts 10,2; apps/miniapp/src/components/pausedScreen.ts 7,6;
apps/miniapp/src/pages/PausedPage/PausedPage.tsx 9,7; тесты: pausedScreen.test.ts, pause.test.ts — размеры даёт ШТАБ.
Чтение ≈ 67 КБ + два тест-файла. Тип PauseStatus.can_reschedule?: boolean и вид 'reschedule' с аргументами
{pause_id: number; shift_days: 1 | 2} уже в main после 1b-1 — client.ts и pauseQueueStore.ts не открывать.

## 6. Файлы
Изменить: apps/miniapp/src/components/pause.ts; apps/miniapp/src/components/pausedScreen.ts;
apps/miniapp/src/pages/PausedPage/PausedPage.tsx; apps/miniapp/src/components/pausedScreen.test.ts;
apps/miniapp/src/components/pause.test.ts. Пути тестов сверяет ШТАБ. Создать и удалить — нет.

## 7. Правки кода
pause.ts:
- PAUSE_BUSINESS_TEXTS дополнить [ШТАБ-тех]:
  PAUSE_NOT_RESCHEDULABLE: '[заглушка] Паузу уже нельзя перенести.',
  PAUSE_ALREADY_RESCHEDULED: '[заглушка] Паузу уже переносили.'.
- Новая константа: PAUSE_RESCHEDULE_DONE_TEXT = '[заглушка] Перенос принят. Новые даты появятся на экране чуть позже.'.
- Интерфейс PauseCoordinator: reschedule(pauseId: number, shiftDays: 1 | 2): Promise<boolean>.
- Функция reschedule по образцу request: аргументы есть, только если data !== null, data.can_reschedule === true,
  data.pause !== null, data.pause.id === pauseId и shiftDays равен 1 или 2. Тогда startOp('reschedule', {pause_id, shift_days}),
  иначе startOp('reschedule', null) → false, enqueue нет. Вернуть в объекте координатора.
- onOutcome, ветка done: message = event.kind === 'reschedule' ? PAUSE_RESCHEDULE_DONE_TEXT : null; дальше как сейчас
  (emit, reread). Для request, cancel, resume — как сейчас (null).
- Шапка: «Четыре POST здесь не вызываются…»; строка о reschedule (1b-2).
pausedScreen.ts:
- PausedButton = 'request' | 'cancel' | 'resume' | 'reschedule'.
- Ветка cancellable: buttons = data.can_reschedule === true ? ['cancel', 'reschedule'] : ['cancel']. Нет поля → как false.
  Вид active и прочие — как сейчас (у active переноса нет, В3).
- REFUSAL_TEXTS.stage_taken = '[заглушка] Пауза на этом Этапе потрачена. Напишите в Помощь: Меню → Помощь'.
  Остальные тексты не менять. Docstring pausedView дополнить: «cancellable и can_reschedule === true → cancel и reschedule».
PausedPage.tsx:
- PAUSED_PAGE_TEXT: reschedule1: '[заглушка] Перенести на 1 день', reschedule2: '[заглушка] Перенести на 2 дня'.
- onReschedule = useCallback((pauseId: number, shiftDays: 1 | 2) => { coord !== null → void coord.reschedule(pauseId, shiftDays).catch(ignore) }, []).
- В блоке cancellable после кнопки «Отменить паузу»: если model.buttons.includes('reschedule') — две кнопки
  disabled={busy}, onClick → onReschedule(pause.id, 1) и onReschedule(pause.id, 2).
- ЗАПРЕТ: новых setTimeout и setInterval не добавлять (тест «нет setInterval, setTimeout ровно 2 раза»).
  Новых импортов из '@/api/client.ts' не добавлять. Ссылки и кнопки «Помощь» не добавлять (R-2026-11-26 §4).
- Шапка: «Четыре POST экран не вызывает: операции ставит координатор (request, cancel, resume, reschedule)».

## 8. БД
Нет.

## 9. Тесты
Задетые (правило «Т»; git grep ШТАБа, pausedScreen.test.ts прочитан ШТАБом целиком @9b29d61):
1. pausedScreen.test.ts:
   - тест «requested и approved → cancel» НЕ менять (pauseStatus без поля → ['cancel']);
   - новый тест: requested с can_reschedule: true → ['cancel', 'reschedule']; active с can_reschedule: true → ['resume'];
   - в списке banned теста «PausedPage.tsx: три POST… напрямую не вызываются» добавить 'postPauseReschedule';
   - тест «PausedPage.tsx: нет setInterval, setTimeout ровно 2 раза» — не менять, правку под него не делать (запрет раздела 7);
   - тест «gap_24h, stage_taken, no_budget → refused со своим текстом» берёт REFUSAL_TEXTS[code] — правки нет.
2. pause.test.ts: новые тесты reschedule():
   - can_reschedule true и pause.id совпадает → enqueue('reschedule', {pause_id, shift_days}) и tick;
   - can_reschedule false, поля нет, другой pause_id, данных нет → false, enqueue нет;
   - исход done с kind 'reschedule' → message = PAUSE_RESCHEDULE_DONE_TEXT; done с kind 'cancel' → message null;
   - business с PAUSE_ALREADY_RESCHEDULED → свой текст из PAUSE_BUSINESS_TEXTS.
   Существующие строки (по grep ШТАБа 10, 13, 55, 59) правки не требуют; полную сверку делает ШТАБ до промпта.
Не задеты: nav.test.ts:60, pauseMenu.test.ts:91, pauseMenu.test.ts:46. Упал тест вне списка → не чинить, «тест X вне списка» в ИТОГ, стоп.
Цель: bash tools/check.sh miniapp (цель сверит ШТАБ). CI не ждать.

## 10. Живые проверки (после выката 1a1 + 0023 + 1a2 + bot-pause-move-1 + 1b одним шагом, PLAN §4; аккаунт А2)
1. А2: Меню → Пауза → взять паузу на 1 день → видны «Отменить паузу», «Перенести на 1 день», «Перенести на 2 дня».
2. Нажать «Перенести на 2 дня» → текст PAUSE_RESCHEDULE_DONE_TEXT; кнопок переноса нет (can_reschedule false).
3. После проектора (переоткрыть экран) даты начала и конца сдвинуты на 2 дня, длина та же; Автору пришёл алерт moved (бот).
4. Повторно кнопок переноса нет; отмена работает как раньше.
5. Аккаунт с потраченной паузой Этапа (stage_taken), если есть среди А1–А4: текст «[заглушка] Пауза на этом Этапе потрачена…».
   Подходящего нет — пункт «не проверено», вписать в SHTAB-DEBTS.

## 11. Запреты
AGENT-BRIEF §3. Не трогать: apps/api/**, apps/bot/**, docs/architecture/**, client.ts, pauseQueue*.ts, pauseSend.ts,
pauseMenu.ts (HIDDEN_REFUSALS), серию старта и readSeq в pause.ts, тексты, кроме названных. Кнопку «Запросить дополнительную»
не делать (Панель). Тексты — только «[заглушка] …». Метки аккаунтов — А1–А4. День 6, ban_mod и Панель не трогать.

## 12. Критерии готовности
Правки раздела 7 сделаны; задетые тесты исправлены, новые добавлены; новых setTimeout нет; check miniapp зелёный;
в PR — прочитанные файлы и каждое отличие от карточки.

## 13. Оценка
Ставит ШТАБ.

## 14. РЕВЬЮЕР
Нет: initData, 18+, согласия, rate-limit, роли/GRANT и оплату задача не трогает.
