# miniapp-draft-1 — черновик рефлексии на устройстве
Карточка для КОДЕРА. Hash main: b9fbf9a. Правило К — docs/process/CANON-CHECK.md. Сначала прочитай docs/decisions/DECISIONS.md целиком.

## 1. Паспорт
- id: miniapp-draft-1 · исполнитель: КОДЕР · режим: Р0+ · кредиты: 0 · РЕВЬЮЕР: нет (раздел 14).
- Заголовок PR: feat(miniapp): черновик рефлексии на устройстве (miniapp-draft-1)
- Ветка: feat/miniapp-draft-1 от main. Зависит от: нет. Выкат — до Mini App с JWT или вместе с ним (R-29 §1).

## 2. Цель
Сейчас текст рефлексии есть только в памяти DayPage и пропадает при закрытии Mini App. Нужно хранить его в IndexedDB (drafts.ts) вместе с X-Client-Op-Id и днём. Пока день открыт и отчёт не сдан — вернуть текст в поле и отправить с тем же X-Client-Op-Id. Удалить после успеха, при закрытом или сменившемся дне и при смене tg_user_id.
Отметки дня — вне задачи: они уходят по одной (PUT /day/marks), сервер — источник правды.

## 3. Решения (дословно)
R-2026-11-29.md §1, строка «Черновик рефлексии» (#335):
> «- Черновик рефлексии (решил ШТАБ, К-5 по этому §1; согласие Автора; внесено 01.12): текст рефлексии хранится на устройстве в IndexedDB (drafts.ts, база course-bot, привязка к tg_user_id, как черновик «Помощи») вместе с X-Client-Op-Id и днём. День открыт снова и отчёт за него не сдан → текст возвращается в поле; отправка с тем же X-Client-Op-Id, дубля нет. Ответ «повтор» позже чем через час → клиент перезапрашивает день; отчёт уже принят → успех (Ш-32). Черновик удаляется после успешной отправки, когда день закрыт, и при смене tg_user_id. Задача — карточка КОДЕРУ (0 кредитов; DayPage.tsx, drafts.ts); выкат — до Mini App с JWT или вместе с ним.»
R-29 §1: «записи ждут в очереди (INV-B14-JWT-NO-DATALOSS, 14-data:386), повтор — с тем же X-Client-Op-Id».
R-29 §2: «при закрытии очищается кэш данных, очередь записей сохраняется; при смене tg_user_id очищается всё». Черновик рефлексии — запись очереди, а не кэш.
R-29 §3 п.6–7 (выдержка ШТАБа): в IndexedDB и в лог — только текст, opId, день, tgUserId, savedAt; токенов и initData нет. Плюс служебный номер формата v — решил ШТАБ (К-5), ПДн нет, как у черновика «Помощи».

## 4. Факты кода и сервера (сверено @b9fbf9a)
- DayPage.tsx сейчас: «const [reflection, setReflection] = useState('');» с комментарием «только в памяти экрана». opId: «const op = reuseOpId(opRef.current, body, newClientOpId);». После 200 и в ветке «if (action === 'new_op_refetch')» стоит «opRef.current = null;».
- Сервер, apps/api/app/routers/day.py, docstring submit (сверил ШТАБ): сначала «2) есть ключ day_report:{pid}:{op_id} … 2.1) срок истёк → 409 IDEMPOTENCY_CONFLICT», только потом «5) есть ключ day_done по текущему day_started_at → 409 DAY_ALREADY_SUBMITTED». Ключ отчёта живёт 1 ч (day_keys.py).
- Значит, повтор с тем же opId позже часа при уже принятом отчёте → 409 IDEMPOTENCY_CONFLICT. В клиенте: dayMarks.ts, submitErrorAction → 'new_op_refetch' → DayPage сбрасывает opRef и делает load('silent').
- 409 DAY_ALREADY_SUBMITTED → 'refetch', сообщение «Отчёт уже отправлен.» (dayMarks.ts).
- tg_user_id в App.tsx берётся так: «const [tgUserId] = useState(() => readTgUserId());», импорт из '@/api/client.ts', тип number | null. client.ts не менять, только импорт.
- Образец — черновик «Помощи» (SupportScreen.tsx, КОДЕРУ не нужен):
  - openSupportDraft вызывается один раз при монтировании;
  - saveSupportDraft — на каждое изменение;
  - clearSupportDraft — после успеха;
  - смена текста сбрасывает X-Client-Op-Id, ошибка — нет.

## 5. ЧТО ПРОЧИТАТЬ (КБ = байты / 1024)
- CODER.md — 6,0; docs/process/PACK.md — 12,4; AGENT-BRIEF.md — 16,7; docs/decisions/DECISIONS.md — 7,9; эта карточка — ≈ 13.
- apps/miniapp/src/pages/DayPage/DayPage.tsx — 19,1 (правка).
- apps/miniapp/src/components/drafts.ts — 21,5 (правка).
- apps/miniapp/src/components/drafts.test.ts — 17,3; drafts.support.test.ts — 5,8 (образцы тестов, не менять).
- apps/miniapp/src/components/dayMarks.ts — 7,3 (только чтение: reportBody, reuseOpId, submitErrorAction).
- Чтение КОДЕРА ≈ 114,0 + 13 = ≈ 127 КБ из 135.
- R-2026-11-29.md не читать: нужное — в разделе 3. docs/architecture/** не открывать.

## 6. Файлы
- Изменить: apps/miniapp/src/components/drafts.ts, apps/miniapp/src/pages/DayPage/DayPage.tsx.
- Создать: apps/miniapp/src/components/drafts.reflection.test.ts.
- Не трогать: api/client.ts и всё про session_jwt, pauseQueue*, dayMarks.ts, dayScreen.ts, App.tsx, routes.tsx, apps/api/**, docs/architecture/**.

## 7. Контракт
API не меняется. Запись на устройстве: база course-bot, хранилище drafts, ключ 'reflection'.
Поля записи: ровно {v: 1, tgUserId: number, savedAt: number, text: string, opId: string | null, day: string}. Других полей нет.
- day — строка day_started_at из GET /day/current как есть. Ей уже пользуется DayPage (sentFromRef).
- opId — X-Client-Op-Id последней попытки или null.

## 8. БД
БД сервера: нет. Хранилище устройства: DB_VERSION остаётся 1, openDb и withStore не менять, миграции нет.
Почему не нужна новая версия:
- новый ключ лежит в том же хранилище объектов drafts, как 'support' в miniapp-sup-1;
- состав хранилищ не меняется, а onupgradeneeded нужен только для нового хранилища;
- у тех, кто уже открывал Mini App, база версии 1 подходит как есть.

## 9. Что сделать
drafts.ts — новый раздел «Черновик рефлексии (miniapp-draft-1)», по образцу раздела поддержки:

    export const REFLECTION_DRAFT_VERSION = 1;
    export const REFLECTION_DRAFT_MAX_CHARS = 4000;
    export interface ReflectionDraft { text: string; opId: string | null; day: string; }
    export interface StoredReflectionDraft extends ReflectionDraft { v: typeof REFLECTION_DRAFT_VERSION; tgUserId: number; savedAt: number; }
    export interface ReflectionDraftStore { get(): Promise<unknown>; put(value: StoredReflectionDraft): Promise<void>; clear(): Promise<void>; }
    export function parseStoredReflectionDraft(raw: unknown, tgUserId: number | null, now: number): ReflectionDraft | null
    export function createMemoryReflectionDraftStore(): MemoryReflectionDraftStore
    export function createReflectionDraftStore(): ReflectionDraftStore
    export function openReflectionDraft(store, tgUserId, now, timeoutMs = DRAFT_IO_TIMEOUT_MS): Promise<ReflectionDraft | null>
    export function saveReflectionDraft(store, tgUserId, draft: ReflectionDraft, now): Promise<void>
    export function clearReflectionDraft(store): Promise<void>
    export type ReflectionDraftAction = 'restore' | 'keep' | 'clear';
    export function reflectionDraftAction(draft: ReflectionDraft | null, view: string, dayStartedAt: unknown): ReflectionDraftAction

Правила функций drafts.ts:
- parse возвращает null, если: не объект; v ≠ 1; tgUserId null или не равен; savedAt не конечное число или savedAt > now + DRAFT_FUTURE_SKEW_MS; text не строка, пустой после trim или длиннее 4000 кодовых точек; opId не null и не строка от 1 до 128 знаков; day не строка от 1 до 64 знаков. Лишние поля отбрасываются. TTL нет: условия удаления перечислены в R-29 §1.
- open: битая или чужая запись → очистка и null. Ошибка хранилища или таймаут → null. Никогда не бросает (как openSupportDraft).
- save:
  - tgUserId null, text из пробелов или day пустой → очистка;
  - иначе put, текст обрезан до 4000 кодовых точек (truncateCodePoints);
  - ошибки глотаются, в лог ничего.
- clear: ошибки глотаются.
- Хранилище: createReflectionDraftStore — IndexedDB по ключу 'reflection' через withStore. Если indexedDB нет — память. Сверху своя очередь createOpQueue с таймаутом 3 с, без seal (как createSerialSupportDraftStore).
- reflectionDraftAction, по порядку:
  1) draft null → keep;
  2) view submitted, queued или closed → clear;
  3) dayStartedAt — непустая строка и ≠ draft.day → clear;
  4) view open и день совпал → restore;
  5) иначе → keep.
- Шапку файла дополнить: третий черновик, поля, ключ reflection, версия БД не меняется.

DayPage.tsx:
1. Импорт readTgUserId и ApiError из '@/api/client.ts' и новые функции из '@/components/drafts.ts'. Добавить «const [tgUserId] = useState(() => readTgUserId());» и «const [draftStore] = useState(() => createReflectionDraftStore());».
2. Завести ref:
   - draftRef — текущий черновик в памяти, ReflectionDraft | null;
   - draftTouchedRef — экран уже писал или стирал черновик;
   - restoredRef — текст уже возвращён за это монтирование;
   - draftLoadedRef — Promise<void>.
   При монтировании, до load('full'): draftLoadedRef.current = openReflectionDraft(draftStore, tgUserId, Date.now()).then((d) => { if (!draftTouchedRef.current) draftRef.current = d; }).
3. Две функции экрана:
   - rememberDraft(d): если текст пустой после trim → forgetDraft(); иначе draftRef = d, touched = true, void saveReflectionDraft(...);
   - forgetDraft(): draftRef = null, touched = true, void clearReflectionDraft(draftStore).
4. Каждый успешный GET в load(), после setView: void draftLoadedRef.current.then(() => applyDraft(resp, next, id)). applyDraft выходит, если экран размонтирован или id ≠ requestIdRef.current. Дальше по reflectionDraftAction:
   - clear → forgetDraft();
   - restore, при reflectionRequired(resp) и restoredRef ещё false → restoredRef = true; setReflection((prev) => (prev === '' ? d.text : prev)). Если d.opId !== null и opRef.current === null → opRef.current = { opId: d.opId, key: JSON.stringify(reportBody(resp.blocks ?? [], marksFromDay(resp), d.text)) }. Тогда reuseOpId отдаст тот же opId для того же тела, а для другого — новый.
5. onChange поля: setReflection(v), затем rememberDraft({ text: v, opId: null, day: day_started_at }), только если day_started_at — строка.
6. sendReport, после reuseOpId: при reflectionRequired(day) и строковом day_started_at → rememberDraft({ text: reflection, opId: op.opId, day }). Запись не ждать.
7. Ответ 200: forgetDraft() — до проверки mountedRef.
8. Ошибка, до проверки mountedRef:
   - new_op_refetch → если draftRef не null, rememberDraft({ ...draftRef.current, opId: null }), текст остаётся. Следующий GET: view submitted → clear (Ш-32, успех), иначе черновик ждёт;
   - 409 DAY_ALREADY_SUBMITTED (err instanceof ApiError) → forgetDraft();
   - прочее ('retry', 'refetch') черновик не трогает.
9. Шапку DayPage и комментарий у useState поправить: «текст рефлексии — в памяти и в черновике drafts.ts (miniapp-draft-1), не в консоль».
Ссылка /me скрыта, пока поле не пустое (canOpenCard). Это и при восстановленном тексте так — ожидаемо (Ш-2).

## 10. Тесты — drafts.reflection.test.ts (vitest, node, хранилище в памяти)
- Т1 save → open: тот же {text, opId, day}.
- Т2 В записи ровно ключи v, tgUserId, savedAt, text, opId, day. Лишние поля draft (initData, token) не попадают.
- Т3 open: чужой tgUserId → null и пусто; tgUserId null → null и пусто.
- Т4 open, it.each по битым записям: v 2, savedAt в будущем больше 60 с, text не строка, text из пробелов, text больше 4000, opId число, opId '', day '' → null и пусто.
- Т5 save: текст из пробелов, tgUserId null, day '' → хранилище пусто.
- Т6 save: 4001 кодовая точка (эмодзи) → записано 4000.
- Т7 opId сохраняется как есть; после save с opId null open отдаёт null.
- Т8 clear → пусто; clear и put с reject не бросают.
- Т9 open: get с reject → null; get без ответа → null по таймауту (timeoutMs 50).
- Т10 reflectionDraftAction по таблице: null → keep; submitted, queued, closed → clear; open и тот же день → restore; open и другой день → clear; not_active и тот же → keep; not_active и другой → clear; open и dayStartedAt null → keep; entering → keep.
- Т11 createReflectionDraftStore() в node (indexedDB нет): put → get отдаёт запись.
Проверка: bash tools/check.sh miniapp. Только в CI: vite build. Тест React-компонента DayPage не пишем, логика вынесена в drafts.ts.

## Задетые тесты (правило «Т»)
Не ожидается. Изменение в drafts.ts только добавляет экспорты. DB_NAME, DB_VERSION, STORE_NAME, openDb, withStore и функции onboarding и support не меняются.
- drafts.test.ts: импортирует только функции черновика шага и createDraftStore, ни одна не меняется.
- drafts.support.test.ts: функции поддержки не меняются.
- dayScreen.test.ts: dayScreen.ts не меняется.
Общих списков, которые тесты сверяют целиком, задача не трогает. Упал тест вне списка → стоп и вопрос ШТАБу.

## Канон и решения
(а) Задача опирается на:
- R-29 §1, строку «Черновик рефлексии», и §1 об очереди (14-data:386, INV-B14-JWT-NO-DATALOSS);
- R-29 §2, которое перекрывает 14-data:100 и R380 (сверено по цитатам R-29);
- R339 — по коду, pauseQueueStore.ts:10, канон не открыт;
- 03 §3.12 — по ссылке в коде miniapp-refl-1, не открыт.
(б) Противоречий с DECISIONS.md нет. (г) Правок канона нет: основание — R-29 §1 и §2.
Решения с меткой К-6:
- Хранить текст, opId и день; вернуть в поле; удалять по трём условиям — [ШТАБ-тех] (R-29 §1, согласие Автора).
- База course-bot, версия 1, ключ reflection, без миграции — [ШТАБ-тех] (по коду drafts.ts).
- Поле v — [ШТАБ-тех] (К-5, замечание ШТАБа к З1, п.1).
- «День» = day_started_at — [ШТАБ-тех] (по коду DayPage, sentFromRef).
- Ш-32: 409 IDEMPOTENCY_CONFLICT → GET → submitted → clear — [ШТАБ-тех] (day.py, сверил ШТАБ; dayMarks.ts).
- Без TTL — [ШТАБ-тех] (R-29 §1 перечисляет условия удаления).
- wipeAll принимаем как есть — [ШТАБ-тех] (К-5; R-29 §1 «как черновик «Помощи»»).

## Ограничения
- Конфликт операции паузы (409 IDEMPOTENCY_CONFLICT в очереди пауз) стирает и черновик рефлексии, как черновик «Помощи». wipeAll стирает всю БД course-bot (по коду: pauseQueueStore.ts:10). pauseQueue* в задаче не трогать.
- Нет IndexedDB → черновик хранится в памяти, до закрытия приложения.
- Черновик открывается только при монтировании экрана дня. Смену tg_user_id ловят open и wipeAll гейта пауз.

## 11. Живые проверки (после мержа и выката miniapp)
1. День с полем «Рефлексия»: ввести текст, закрыть Mini App, открыть → текст в поле.
2. Отправить → «Отправлено». Закрыть и открыть → поле пустое.
3. Если есть DevTools: IndexedDB course-bot → drafts → reflection. Там только v, tgUserId, savedAt, text, opId, day.

## 12. Запреты
- AGENT-BRIEF §3. Токенов, initData и hash — ни в IndexedDB, ни в лог.
- Текст рефлексии не писать в консоль, адрес и query.
- Новые зависимости нельзя.
- Файлы вне раздела 6 не менять.

## 13. Критерии готовности
- Т1–Т11 зелёные; bash tools/check.sh miniapp зелёный.
- В отличиях PR — «нет» или перечень.
- Поведение — по разделу 9; файлы — только из раздела 6.
Оценка: Автор ≈ 0,5 ч (пакет, PR, живая проверка); кредиты 0.

## 14. РЕВЬЮЕР
Нет. initData, 18+, согласия, rate-limit, роли БД и оплата не затронуты.
