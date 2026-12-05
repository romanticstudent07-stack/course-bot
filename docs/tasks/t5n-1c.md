# t5n-1c — панель во всех фазах, «Главная» при каждом входе, номер участника на экране дня

## 1. Паспорт
- id: t5n-1c · заголовок PR: «feat(miniapp): t5n-1c — панель во всех фазах, «Главная» при входе, номер на экране дня» · ветка: miniapp/t5n-1c
- Режим: Р1 (Агент Sonnet 5, отдельный промпт; t5n-1e отложена до DOCS-правки CSP E2) · зависит от: t5n-1a, t5n-1b, t5n-1d (#349, в main @89d8302).
- После этой задачи App.tsx правит t5n-1e: её ветка — от main после мержа c.

## 2. Цель
Экрана «Ваш номер участника» больше нет. При любом входе первой открывается «Главная», а дальше участник идёт куда ему нужно.
Пока онбординг не закончен, на «Главной» — заглушка о проекте и кнопка «Продолжить» к текущему шагу. Порядок шагов (черновик → form → checkup → later/app) прежний, routeByDraft запускается сразу после ответа status.
Панель видна во всех фазах: до фазы app «Задания» неактивна; «Меню» неактивна до later; в later «Меню» — только «Помощь». HelpButtonBar удаляется. LaterSteps и OnboardingFlow при смене вида скрыты, но смонтированы.
Номер участника: в «Моей карточке» он уже есть (код не меняется); на экране дня показывается из памяти (ответ GET status).

## 3. Решения, которые касаются задачи
- [Автор, 04.12; канон совпадает — miniapp-screens «Навигация»: «при запуске — «Главная»»]: «Когда участник заходит в мини-ап он всегда попадает на Главную! а от туда двигается туда куда ему нужно.»
- [Автор, 04.12; канон не проверен — docs/architecture не открывал]: «Номер участника вообще нужно убрать в карточку или где там у нас участник может узнать о себе? Можно чтобы ещё этот номер участника был виден на экране заданий Дня.» Запись в DECISIONS или R-файл делает ШТАБ.
- [Автор, R-2026-11-26 §3]: «Панель не скрыта никогда, так как меню может понадобится там же у нас например Помощь! А Задания просто не активна.»
- [Автор, R-2026-11-26 §4]: «Помощь» в кнопке меню.»; «пока Mini App открыт, переход в «Меню → Помощь» и обратно ответы сохраняет. Если Mini App закрыт, Чек-Ап начинается с вопроса 1, как в Р-18.»
- [Автор, DECISIONS Р-19]: «Помощь» — после 18+ и согласий (место «внизу Mini App» заменено R-2026-11-26 §4).
- К-6 [ШТАБ, К-5; основание Р-19, R-2026-11-26 §3–§4]: «Задания» неактивна до фазы app; «Меню» неактивна в checking, start-error, no-access, onboarding; в later «Меню» — только «Помощь»; в app — 5 пунктов, как сейчас. «Главная» активна всегда.
- К-6 [по коду: me.ts cardRows]: «Моя карточка» уже показывает short_no первой строкой (из GET /me/card) — правок нет.
- К-6 [ШТАБ-тех, это окно]: номер на экране дня берётся из памяти App (returningShortNo из ответа GET status, как сейчас) через React-контекст; на устройстве не хранится, нового запроса нет. Нет номера (новый участник в первом сеансе) — строки нет.
- К-6 [ШТАБ-тех, это окно]: вид вне app — 'home' | 'step' | 'menu' | 'help'. Вход в фазу из checking в onboarding или later → 'home'. Остальные переходы → 'step' (onboarding → later — продолжение, как onFinish → /day в 1b). start-error и no-access — сразу текст, без «Главной»: шага, к которому вела бы «Продолжить», там нет.
- К-6 [ШТАБ-тех]: «Назад» из «Помощи» в later → «Меню», как в app; к шагу — «Главная» → «Продолжить».
- К-6 [research t5n-1 §1]: новых хранилищ нет; в later ответы живут в памяти LaterSteps.

## 4. Выдержки архитектуры
docs/architecture/build/miniapp-screens.md, «## Навигация (R-2026-11-26 §3–§6)», дословно по docs/tasks/t5n-1b.md §4 (@15b9bce):
    | `nav.home` | `/home` | «Главная»: о проекте, без данных участника; текст — заглушка; пока онбординг не закончен — кнопка «Продолжить» к текущему шагу |
    | `support.help` | `/help` | «Помощь» — только из «Меню», после 18+ и согласий (Р-19, R-2026-11-26 §4) |
    Панель «Главная / Задания / Меню» не скрывается никогда, в том числе на заставке; при запуске — «Главная»; «Задания» = `day.current`; подтверждение закрытия — всегда (R-2026-11-26 §5).

## 4а. Канон и решения
(а) miniapp-screens «Навигация» (выдержка §4); R-2026-11-26 §3–§4; Р-18; Р-19; решение Автора 04.12.
(б) Экран номера (returning-2, App.tsx) убирается решением Автора 04.12; канон «при запуске — «Главная»» с ним совпадает. Номер на экране дня — по канону не проверено (строка day.current в miniapp-screens не сверена).
(в) Запись решения 04.12 в DECISIONS делает ШТАБ. Правку канона day.current (если строка о номере нужна) ШТАБ ставит в цикл DOCS.
(г) Правок канона в задаче нет.

## 5. ЧТО ПРОЧИТАТЬ (файлы целиком, @89d8302)
- apps/miniapp/src/components/App.tsx — 14,4 (правка);
- apps/miniapp/src/components/TabBar.tsx — 3,8 (правка типа active);
- apps/miniapp/src/components/TabBar.test.ts — 3,2 (дополнить);
- apps/miniapp/src/components/startup.ts — 4,5 (правка);
- apps/miniapp/src/components/startup.test.ts — размер впишет ШТАБ (дополнить);
- apps/miniapp/src/pages/DayPage/DayPage.tsx — ≈25 (правка: одна строка номера);
- тест DayPage (если есть) — путь и размер впишет ШТАБ после grep;
- apps/miniapp/src/pages/HomePage/HomePage.tsx — ≈0,8 (HomeView, только импорт);
- apps/miniapp/src/components/nav.ts — ≈0,8 (MENU_ITEMS, MENU_TITLE, только импорт);
- apps/miniapp/src/components/me.ts — ≈8 (ME_TEXT.shortNo, только импорт).
Чтение кода ≈ 60 КБ + startup.test.ts + тест DayPage.

## 6. Файлы
Создать: apps/miniapp/src/components/shortNo.ts; apps/miniapp/src/components/shortNo.test.ts.
Изменить: apps/miniapp/src/components/App.tsx; apps/miniapp/src/components/TabBar.tsx; apps/miniapp/src/components/TabBar.test.ts; apps/miniapp/src/components/startup.ts; apps/miniapp/src/components/startup.test.ts; apps/miniapp/src/pages/DayPage/DayPage.tsx.
Удалить: нет.

## 7. Контракт (клиент)
startup.ts — добавить (чистые функции; import type { Tab } from './TabBar.tsx'). startPhase, returningShortNo, afterNumber и их значения ('number' = «сервер узнал участника») НЕ менять — в комментарии startPhase: «'number' — returning: экрана номера нет (решение Автора 04.12), App сразу зовёт routeByDraft».
    export type Phase = 'checking' | 'start-error' | 'no-access' | 'onboarding' | 'later' | 'app';
    export type NavView = 'home' | 'step' | 'menu' | 'help';
    export function entryView(prev: Phase, next: Phase): NavView
    export function disabledTabsFor(phase: Phase): Tab[]
    export function tabForView(view: NavView): Tab | null
- entryView: 'home', если prev 'checking' и next 'onboarding' или 'later'; иначе 'step'.
- disabledTabsFor: 'app' → []; 'later' → ['tasks']; остальные → ['tasks', 'menu'].
- tabForView: 'home' → 'home'; 'menu' и 'help' → 'menu'; 'step' → null.
shortNo.ts (новый; без api, хранилищ, console):
    import { createContext } from 'react';
    import { ME_TEXT } from './me.ts';
    export const ShortNoContext = createContext<string | null>(null);
    export function shortNoLine(no: string | null | undefined): string | null
- shortNoLine: строка после trim пустая или не строка → null; иначе `${ME_TEXT.shortNo}: ${no}`.
TabBar.tsx:
- TabBarViewProps.active: Tab | null; при null ни у одной кнопки нет aria-current и пилюли. TabBar() и tabForPath не меняются. В шапку: «вне фазы app — TabBarView из App.tsx (t5n-1c)».
App.tsx:
- удалить локальный type Phase; импортировать type Phase, type NavView, entryView, disabledTabsFor, tabForView из startup.ts; TabBarView (рядом с TabBar); HomeView из '@/pages/HomePage/HomePage.tsx'; MENU_ITEMS, MENU_TITLE из '@/components/nav.ts'; ShortNoContext из '@/components/shortNo.ts';
- удалить фазу number целиком (ветка if (phase === 'number') и экран «Ваш номер участника»), HelpButtonBar, helpBarStyle, helpOpen и все setHelpOpen; состояние routing и его setRouting удалить, если после правки они нигде не читаются (routingRef остаётся);
- добавить: const [view, setView] = useState<NavView>('step'); const phaseRef = useRef<Phase>('checking');
- goPhase(next): setView(entryView(phaseRef.current, next)); phaseRef.current = next; setPhase(next). Все прочие setPhase( → goPhase( (в файле один setPhase(, внутри goPhase);
- объявление routeByDraft перенести выше эффекта status. Если линтер просит deps — useCallback с [draftStore, tgUserId], а эффект status — с [attempt, routeByDraft];
- эффект status, ветка returning (startPhase(resp) === 'number' && no !== null): setShortNo(no); routeByDraft(); return. Фаза остаётся checking до решения routeByDraft (экран checking — «Загрузка…», как сейчас). Остальные ветки — как сейчас;
- retry(): goPhase('checking') вместо setHelpOpen и setPhase; остальное как было; shortNo не сбрасывать (перепишет следующий status);
- onFinish (LaterSteps): setStartPath('/day'); goPhase('app'). Вход в app из routeByDraft — startPath '/home' (как сейчас);
- функция shell(body) внутри App — для всех фаз, кроме app:
  - внешний div style { paddingBottom: TAB_BAR_SPACE };
  - div hidden={view !== 'step'} — тело фазы, как сейчас (LaterSteps и OnboardingFlow — в одном месте дерева);
  - view 'home': div className="page" style pageStyle — HomeView и button type="button" «Продолжить» → setView('step');
  - view 'menu' и phase 'later': div className="page" — h1 MENU_TITLE; для MENU_ITEMS с id 'help' — button type="button" с item.label → setView('help');
  - view 'help' и phase 'later': SupportScreen tgUserId, store={supportStore}, onBack → setView('menu'), onRestart={retry};
  - после внешнего div — TabBarView active={tabForView(view)} disabledTabs={disabledTabsFor(phase)} onSelect: 'home' → setView('home'); 'menu' → setView('menu'); 'tasks' — ничего;
- фазы checking, start-error, no-access, onboarding, later возвращают shell(<тело как сейчас>); в later тело — только LaterSteps;
- фаза app: обернуть HashRouter в <ShortNoContext.Provider value={shortNo === '' ? null : shortNo}>; остальное как есть;
- шапка: убрать строку number; checking — «returning → сразу routeByDraft (экрана номера нет, решение Автора 04.12)»; later, app, miniapp-sup-1 — «панель во всех фазах (t5n-1c): вне app — TabBarView, вид home/step/menu/help; «Помощь» — из «Меню» в later и app; номер — в «Моей карточке» и на экране дня (ShortNoContext, только память)»;
- гейт и очередь пауз, routeByDraft внутри — не трогать (кроме setPhase → goPhase).
DayPage.tsx:
- import { useContext } из 'react' (к существующему импорту); ShortNoContext, shortNoLine из '@/components/shortNo.ts';
- в DayPage: const shortNo = shortNoLine(useContext(ShortNoContext)); хук — вместе с остальными, до первого return;
- в последнем return, первой строкой внутри div.page: {shortNo !== null ? <p>{shortNo}</p> : null}. Экраны loading, error, unknown не менять;
- в шапку: «t5n-1c: номер участника (решение Автора 04.12) — из памяти App, ShortNoContext; нет — строки нет».

## 8. БД
Нет.

## 9. Тесты
startup.test.ts — новые describe (существующие не трогать):
- entryView: checking→onboarding 'home'; checking→later 'home'; onboarding→later 'step'; checking→start-error 'step'; checking→no-access 'step'; checking→app 'step'; later→app 'step'; start-error→checking 'step'.
- disabledTabsFor: app []; later ['tasks']; checking, start-error, no-access, onboarding — ['tasks', 'menu'].
- tabForView: home 'home', menu 'menu', help 'menu', step null.
shortNo.test.ts (vitest, node, без DOM):
- shortNoLine: null → null; '' → null; '  ' → null; 'A-17' → строка с 'A-17', начинается с ME_TEXT.shortNo;
- исходник shortNo.ts: нет 'localStorage', 'sessionStorage', 'indexedDB', 'console.', 'fetch(', '@/api'.
TabBar.test.ts — добавить:
- TabBarView active null: aria-current="page" — 0, три подписи есть;
- disabledTabs ['tasks', 'menu']: disabled="" ровно 2;
- исходник App.tsx: нет 'HelpButtonBar'; нет 'Ваш номер участника'; нет "'number'" в объявлениях фаз (проверка: нет "phase === 'number'"); есть '<TabBarView'; 'setPhase(' ровно 1; есть 'goPhase(', 'disabledTabsFor(', 'ShortNoContext.Provider'.
Цель: bash tools/check.sh miniapp. Только CI: vite build, docker miniapp.

## 9а. Задетые тесты
- components/TabBar.test.ts — 26 expect проверены по коду @89d8302 и правке §7. tabForPath (13) не меняется. TabBarView (9) при active 'tasks' и 'home' рендерит то же. Исходник App.tsx (4): 'function HelpBar(' нет; '<TabBar' есть; HelpRoute с navigate('/menu', { replace: true }) остаётся; 'startPath' остаётся. Правка — только добавления §9.
- components/startup.test.ts — существующие функции и значения не меняются (startPhase 'number' сохранён), добавлены новые. ШТАБ сверяет файл до промпта (в окне не читан). Правка — добавления §9.
- Тест DayPage (если есть) — не проверено: правка добавляет useContext и строку; проверки исходника или рендера вне Provider (значение по умолчанию null → строки нет) ШТАБ сверяет по grep.
- Другие тесты, которые читают App.tsx или ищут 'Ваш номер участника', HelpButtonBar, helpOpen, phase 'number', — не проверено: grep в «надо дочитать» ИТОГА.

## 10. Живые проверки
После выката miniapp (PLAN §4):
- А2, онбординг закончен: открыть → «Главная» (экрана номера нет) → «Задания» → день; вверху экрана дня — номер; «Меню» → «Моя карточка» → номер первой строкой;
- новый участник: «Главная» с «Продолжить» → шаг 18+; «Задания» и «Меню» серые;
- шаг Чек-Апа: ответить на 2 вопроса → «Меню» → «Помощь» → «Назад» → «Главная» → «Продолжить» → ответы на месте;
- закрыть на шаге later и открыть → «Главная» → «Продолжить» → тот же шаг (черновик).

## 11. Запреты
AGENT-BRIEF §3, а также:
- не трогать SupportScreen, LaterSteps, OnboardingFlow, drafts.ts, routes.tsx, index.css, nav.ts, HomePage.tsx, me.ts, api/client.ts;
- short_no не хранить на устройстве, не логировать, нового запроса за ним не делать;
- новых хранилищ и зависимостей не вводить; api не менять;
- не скрывать панель; LaterSteps и OnboardingFlow не размонтировать при смене вида;
- /me* в later не открывать.

## 12. Критерии готовности
- любой вход → «Главная»; экрана номера нет; порядок шагов после «Продолжить» — как раньше;
- панель видна во всех фазах; активность вкладок — как §7 disabledTabsFor;
- later: «Меню» → только «Помощь»; ответы шага не теряются;
- экран дня: номер есть у вернувшегося участника; без номера строки нет;
- check miniapp зелёный.

## 13. Оценка
- Исполнитель: Агент Sonnet 5, режим Р1 (решение Автора 27.11, SHTAB-DEBTS §0 «Мелочи кода»); промпт — только c (e отложена).
- Основание — только факт: t5n-1 #349 — 308 кредитов за 3 карточки (оценка была 450–700), ≈ 103 на карточку. Объём c вырос (фаза number, DayPage, shortNo.ts) и задетых тестов 2–3 (правило «Т»). Итоговую вилку пишет ШТАБ.
- Часы Автора: по образцу t5n-1b ≈ 0,7.

## 14. РЕВЬЮЕР
Нет: initData, 18+, согласия (B-2), rate-limit, роли и оплата не задеты; решение «пускать ли» по-прежнему за сервером (routeByDraft не менялся, убран только экран). Гейт «Помощи» — фазы later и app (Р-19).
