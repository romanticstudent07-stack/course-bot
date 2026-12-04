# t5n-1c — панель «Главная / Задания / Меню» и «Помощь» во всех фазах

## 1. Паспорт
- id: t5n-1c · заголовок PR: «feat(miniapp): t5n-1c — панель и «Помощь» во всех фазах» · ветка: miniapp/t5n-1c
- Режим: Р1 (Агент Sonnet 5; один промпт с t5n-1e) · зависит от: t5n-1a, t5n-1b, t5n-1d (#349, в main @89d8302).
- t5n-1e правит App.tsx после c: ветка e — от головы miniapp/t5n-1c, мерж по порядку c → e.

## 2. Цель
Панель видна во всех фазах, а не только в app. До фазы app «Задания» неактивна; «Меню» неактивна до later; в later «Меню» — только «Помощь».
Пока онбординг не закончен, «Главная» — заглушка о проекте и кнопка «Продолжить» к текущему шагу.
HelpButtonBar фазы later удаляется. LaterSteps при «Главной», «Меню» и «Помощи» скрыт, но смонтирован (ответы в памяти не теряются).

## 3. Решения, которые касаются задачи
- [Автор, R-2026-11-26 §3]: «Панель не скрыта никогда, так как меню может понадобится там же у нас например Помощь! А Задания просто не активна.»; «вкладка открывается при запуске: открывается вкладка «Главная».»
- [Автор, R-2026-11-26 §4]: «Помощь» в кнопке меню.»; «пока Mini App открыт, переход в «Меню → Помощь» и обратно ответы сохраняет. Если Mini App закрыт, Чек-Ап начинается с вопроса 1, как в Р-18.»
- [Автор, DECISIONS Р-19]: «Помощь» после 18+ и согласий» (место «внизу Mini App» заменено R-2026-11-26 §4).
- [Автор, DECISIONS Р-18]: «ответы только в памяти экрана, закрыл → с вопроса 1».
- К-6 [ШТАБ, К-5; основание Р-19, R-2026-11-26 §3–§4]: «Задания» неактивна до фазы app; «Меню» неактивна в checking, start-error, no-access, number, onboarding; в later «Меню» показывает только «Помощь»; в app — 5 пунктов, как сейчас. «Главная» активна всегда.
- К-6 [ШТАБ, В1 и В2 закрыты]: панель во всех фазах, в том числе на заставке; «Главная» с «Продолжить», пока онбординг не закончен.
- К-6 [ШТАБ-тех, это окно]: вне app есть вид 'home' | 'step' | 'menu' | 'help'. При входе в фазу вид 'home' — только для checking → onboarding и number → later (это запуск). На остальных переходах — сразу шаг: onboarding → later — это продолжение, как onFinish → /day в 1b.
- К-6 [ШТАБ-тех, до ответа на вопрос К-4 в ИТОГЕ окна]: фаза number при запуске идёт до «Главной», как сейчас.
- К-6 [ШТАБ-тех]: «Назад» из «Помощи» в later → «Меню», как в app (navigate(-1) → /menu); к шагу — «Главная» → «Продолжить».
- К-6 [research t5n-1 §1, указание ШТАБа 4]: новых хранилищ нет; в app рефлексия возвращается из черновика (drafts.ts), в later ответы живут в памяти LaterSteps.

## 4. Выдержки архитектуры
docs/architecture/build/miniapp-screens.md, «## Навигация (R-2026-11-26 §3–§6)», дословно по docs/tasks/t5n-1b.md §4 (@15b9bce):
    | `nav.home` | `/home` | «Главная»: о проекте, без данных участника; текст — заглушка; пока онбординг не закончен — кнопка «Продолжить» к текущему шагу |
    | `support.help` | `/help` | «Помощь» — только из «Меню», после 18+ и согласий (Р-19, R-2026-11-26 §4) |
    Панель «Главная / Задания / Меню» не скрывается никогда, в том числе на заставке; при запуске — «Главная»; «Задания» = `day.current`; подтверждение закрытия — всегда (R-2026-11-26 §5).

## 4а. Канон и решения
(а) miniapp-screens.md «Навигация» (выдержка §4); R-2026-11-26 §3–§4; Р-18; Р-19.
(б) Противоречий с DECISIONS нет. С кодом: «при запуске — «Главная»» против фазы number (returning-2), которая показывается до «Главной». Это вопрос К-4 в ИТОГЕ окна; до ответа — как в §3.
(в) Нет. (г) Правок канона нет.

## 5. ЧТО ПРОЧИТАТЬ (файлы целиком, @89d8302)
- apps/miniapp/src/components/App.tsx — 14,4 (правка);
- apps/miniapp/src/components/TabBar.tsx — 3,8 (правка типа active);
- apps/miniapp/src/components/TabBar.test.ts — 3,2 (дополнить);
- apps/miniapp/src/components/startup.ts — 4,5 (правка);
- apps/miniapp/src/components/startup.test.ts — размер впишет ШТАБ (дополнить);
- apps/miniapp/src/pages/HomePage/HomePage.tsx — ≈0,8 (HomeView, только импорт);
- apps/miniapp/src/components/nav.ts — ≈0,8 (MENU_ITEMS, MENU_TITLE, только импорт).
Чтение кода ≈ 27,5 КБ + startup.test.ts.

## 6. Файлы
Создать: нет.
Изменить: apps/miniapp/src/components/App.tsx; apps/miniapp/src/components/TabBar.tsx; apps/miniapp/src/components/TabBar.test.ts; apps/miniapp/src/components/startup.ts; apps/miniapp/src/components/startup.test.ts.
Удалить: нет.

## 7. Контракт (клиент)
startup.ts — добавить (чистые функции; import type { Tab } from './TabBar.tsx'):
    export type Phase = 'checking' | 'start-error' | 'no-access' | 'number' | 'onboarding' | 'later' | 'app';
    export type NavView = 'home' | 'step' | 'menu' | 'help';
    export function entryView(prev: Phase, next: Phase): NavView
    export function disabledTabsFor(phase: Phase): Tab[]
    export function tabForView(view: NavView): Tab | null
- entryView: 'home' при (prev 'checking', next 'onboarding') и (prev 'number', next 'later'); иначе 'step'.
- disabledTabsFor: 'app' → []; 'later' → ['tasks']; остальные фазы → ['tasks', 'menu'].
- tabForView: 'home' → 'home'; 'menu' и 'help' → 'menu'; 'step' → null.
TabBar.tsx:
- TabBarViewProps.active: Tab | null. При null ни у одной кнопки нет aria-current и пилюли (isActive = false).
- TabBar() и tabForPath не меняются. В шапку: «вне фазы app — TabBarView из App.tsx (t5n-1c)».
App.tsx:
- удалить локальный type Phase, импортировать type Phase и NavView, entryView, disabledTabsFor, tabForView из startup.ts;
- импорт TabBarView (рядом с TabBar), HomeView из '@/pages/HomePage/HomePage.tsx', MENU_ITEMS и MENU_TITLE из '@/components/nav.ts';
- удалить HelpButtonBar, helpBarStyle, состояние helpOpen и все setHelpOpen;
- добавить: const [view, setView] = useState<NavView>('step'); const phaseRef = useRef<Phase>('checking');
- goPhase(next): setView(entryView(phaseRef.current, next)); phaseRef.current = next; setPhase(next).
  Все прочие вызовы setPhase( заменить на goPhase( — в файле останется один setPhase(, внутри goPhase;
- retry(): goPhase('checking') вместо setHelpOpen и setPhase; остальное в retry как было;
- onFinish (LaterSteps): setStartPath('/day'); goPhase('app');
- функция shell(body) внутри App — для всех фаз, кроме app:
  - внешний div, style { paddingBottom: TAB_BAR_SPACE };
  - div hidden={view !== 'step'} — в нём тело фазы, как сейчас (LaterSteps и OnboardingFlow остаются в одном месте дерева: скрыты, но смонтированы);
  - view 'home': div className="page" style pageStyle — HomeView и button type="button" «Продолжить» → setView('step');
  - view 'menu' и phase 'later': div className="page" — h1 MENU_TITLE и для MENU_ITEMS с id 'help' — button type="button" с item.label → setView('help');
  - view 'help' и phase 'later': SupportScreen tgUserId, store={supportStore}, onBack → setView('menu'), onRestart={retry};
  - после внешнего div — TabBarView active={tabForView(view)} disabledTabs={disabledTabsFor(phase)} onSelect: 'home' → setView('home'); 'menu' → setView('menu'); 'tasks' — ничего.
- фазы checking, start-error, no-access, number, onboarding, later возвращают shell(<тело как сейчас>); в later тело — только LaterSteps;
- фаза app — как есть (TabBar, startPath, HelpRoute);
- шапка: строки later, app и miniapp-sup-1 — «панель во всех фазах (t5n-1c): вне app — TabBarView, вид home/step/menu/help; «Помощь» — из «Меню» в later и app; LaterSteps скрыт, но смонтирован»;
- логику фаз, routeByDraft, гейт и очередь пауз не трогать (кроме замены setPhase на goPhase).

## 8. БД
Нет.

## 9. Тесты
startup.test.ts — новые describe (существующие не трогать):
- entryView: checking→onboarding 'home'; number→later 'home'; onboarding→later 'step'; checking→number 'step'; checking→start-error 'step'; later→app 'step'; no-access→checking 'step'.
- disabledTabsFor: app []; later ['tasks']; checking, start-error, no-access, number, onboarding — ['tasks', 'menu'].
- tabForView: home 'home', menu 'menu', help 'menu', step null.
TabBar.test.ts — добавить:
- TabBarView active null: aria-current="page" — 0, три подписи есть;
- disabledTabs ['tasks', 'menu']: disabled="" ровно 2;
- исходник App.tsx: нет 'HelpButtonBar'; есть '<TabBarView'; 'setPhase(' ровно 1; есть 'goPhase('; есть 'disabledTabsFor('.
Цель: bash tools/check.sh miniapp. Только CI: vite build, docker miniapp.

## 9а. Задетые тесты
- components/TabBar.test.ts — 26 expect проверены по коду @89d8302 и правке §7. tabForPath (13) не меняется. TabBarView (9) при active 'tasks' и 'home' рендерит то же. Исходник App.tsx (4): 'function HelpBar(' нет; '<TabBar' есть; HelpRoute с navigate('/menu', { replace: true }) остаётся; 'startPath' остаётся. Правка — только добавления §9.
- components/startup.test.ts — существующие expect не задеты (функции не меняются, добавлены новые); ШТАБ сверяет файл до промпта (в окне не читан). Правка — добавления §9.
- Другие тесты, которые читают App.tsx или упоминают HelpButtonBar и helpOpen, — не проверено: grep в «надо дочитать» ИТОГА окна, решает ШТАБ.

## 10. Живые проверки
После выката miniapp (PLAN §4), на А2 и на новом участнике:
- новый: заставка → «Главная» с «Продолжить» → шаг 18+; «Задания» и «Меню» серые;
- шаг Чек-Апа: ответить на 2 вопроса → «Меню» → «Помощь» → «Назад» → «Главная» → «Продолжить» → ответы на месте;
- после онбординга → день; «Меню» — 5 пунктов.

## 11. Запреты
AGENT-BRIEF §3, а также:
- не трогать SupportScreen, LaterSteps, OnboardingFlow, drafts.ts, routes.tsx, index.css, nav.ts, HomePage.tsx;
- новых хранилищ, запросов и зависимостей не вводить;
- не скрывать панель; LaterSteps и OnboardingFlow не размонтировать при смене вида;
- /me* в later не открывать.

## 12. Критерии готовности
- панель видна во всех фазах; активность вкладок — как §7 disabledTabsFor;
- later: «Меню» → только «Помощь»; после «Назад» и «Продолжить» ответы шага не теряются;
- check miniapp зелёный.

## 13. Оценка
- Исполнитель: Агент Sonnet 5, одним промптом с t5n-1e, режим Р1 (решение Автора 27.11, SHTAB-DEBTS §0 «Мелочи кода»).
- Основание — только факт: t5n-1 #349 — 308 кредитов за 3 карточки (оценка была 450–700). Расчёт: 308 / 3 ≈ 103 на карточку, плюс правило «Т» +60–100 за файл §9а (2 файла) — итого ≈ 223–303. Итоговую вилку пишет ШТАБ.
- Часы Автора: по образцу t5n-1b ≈ 0,7.

## 14. РЕВЬЮЕР
Нет: initData, 18+, согласия (B-2), rate-limit, роли и оплата не задеты. Гейт «Помощи» — фазы later и app, как было (Р-19).
