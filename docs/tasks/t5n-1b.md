# t5n-1b — нижняя панель «Главная / Задания / Меню» в фазе app

## 1. Паспорт
- id: t5n-1b · заголовок PR: «feat(miniapp): t5n-1b — нижняя панель в фазе app» · ветка: miniapp/t5n-1b
- Режим: Р0+ (КОДЕР, 0 кредитов) · зависит от: t5n-1a. Начинать после мержа t5n-1a. App.tsx потом правят 1c и 1e — по очереди.

## 2. Цель
В фазе app кнопку «Помощь» внизу (HelpBar) заменяет плавающая панель с тремя вкладками. При запуске открывается «Главная». После конца онбординга открывается день. Прямой вход в /help ведёт «Назад» в «Меню». Фазы later, onboarding и checking не меняются (зона 1c и 1e).

## 3. Решения, которые касаются задачи
- [Автор против канона → DECISIONS, R-2026-11-26 §3]: «плавающая плашка внизу экрана, поверх контента, скруглённые углы, тёмный фон. … У каждой кнопки иконка + подпись. Активная кнопка — светлая пилюля, иконка и подпись в акцентном цвете; неактивные — серые.»
- [Автор, R-2026-11-26 §3]: «Иконки: «Задания» — галочка в квадрате, «Меню» — три полоски … Да иконка и название кнопки снизу.»; «Главная» — «иконка — домик».
- [Автор, R-2026-11-26 §3]: «вкладка открывается при запуске: открывается вкладка «Главная».»; «Панель не скрыта никогда, так как меню может понадобится там же у нас например Помощь! А Задания просто не активна.»
- [Автор, R-2026-11-26 §4]: ««Помощь» в кнопке меню.» Меняет Р-19.
- К-6 [ШТАБ-тех, К-5, Б4]: «тёмный фон» перекрывает комментарий index.css:1–2. Цвета плашки и пилюли — константы в TabBar, остальное — --tg-theme-*. Иконки — inline SVG, без новых зависимостей.
- К-6 [ШТАБ-тех]: startPath ('/home' | '/day', по умолчанию '/home'). onFinish ставит '/day' до setPhase('app'); retry() возвращает '/home'; «*» → Navigate to={startPath} replace. Основание: конец онбординга — не запуск, а переход к дню (onb.rules → day.current).
- К-6 [ШТАБ-тех]: вкладка /home, /day, /menu — по пути. На остальных путях — последняя вкладка, по умолчанию «Главная». На /paused после переадресации DayGuard — «Задания».
- К-6 [ШТАБ-тех]: панель на /help видна; «Назад» в HelpRoute — как было; прямой вход в /help → '/menu'. TAB_BAR_SPACE — нижний отступ у обёртки маршрутов, а не в каждой странице.
- К-6 [ШТАБ, В1/В2 закрыты]: панель видна во всех фазах и на заставке; при любом запуске — «Главная». Это 1c и 1e; в 1b панель рисуется только в фазе app, а disabledTabs — запас для 1c.

## 4. Выдержки архитектуры
docs/architecture/build/miniapp-screens.md, «## Навигация (R-2026-11-26 §3–§6)», @15b9bce, дословно:
    | `nav.home` | `/home` | «Главная»: о проекте, без данных участника; текст — заглушка; пока онбординг не закончен — кнопка «Продолжить» к текущему шагу |
    | `nav.menu` | `/menu` | «Меню»: свёрнутые пункты R-2026-11-26 §3; видимость — 10-04 |
    | `support.help` | `/help` | «Помощь» — только из «Меню», после 18+ и согласий (Р-19, R-2026-11-26 §4) |
    Панель «Главная / Задания / Меню» не скрывается никогда, в том числе на заставке; при запуске — «Главная»; «Задания» = `day.current`; подтверждение закрытия — всегда (R-2026-11-26 §5).
Тот же файл, «Онбординг»: «`onb.rules` | … | → `day.current` (день 1.1)».

## 4а. Канон и решения
(а) miniapp-screens.md «Навигация», «Онбординг» (onb.rules → day.current) — в main с sync #346.
(б) Противоречий с DECISIONS нет. Р-19 «внизу Mini App» перекрыт R-2026-11-26 §4; правка строки — ШТАБ docs-пакетом.
(в) Нет.
(г) Правок канона нет.

## 5. ЧТО ПРОЧИТАТЬ (файлы целиком)
База КОДЕРА: CODER.md 6; PACK.md 13; AGENT-BRIEF.md 17; DECISIONS.md 8; R-2026-11-26.md 10; R-2026-11-21.md ≈; R-2026-11-29.md ≈ (≈, впишет ШТАБ в старт КОДЕРА); карточка ≈ 10.
Код:
- apps/miniapp/src/components/App.tsx — 14 (правка);
- apps/miniapp/src/navigation/routes.tsx — 1,3 (после 1a; только сверка путей);
- apps/miniapp/src/components/pausedScreen.test.ts — 12 (образец теста без DOM; не правится).
Чтение КОДЕРА ≈ 91 КБ + R-2026-11-21 + R-2026-11-29; при двух R до 39 КБ — до 130. Не влезает → ШТАБ убирает из списка pausedScreen.test.ts: образец есть в §9.
Строки App.tsx @15b9bce (сверь grep -n, ±2):
- :23 и :25–29 — шапка;
- :71–79 HelpButtonBar;
- :81–87 HelpBar;
- :95–110 HelpRoute, :105 прямой вход;
- :180–187 retry;
- :298–301 onFinish;
- :320–330 фаза app, :325 «*», :327 HelpBar.

## 6. Файлы
Создать: apps/miniapp/src/components/TabBar.tsx; apps/miniapp/src/components/TabBar.test.ts.
Изменить: apps/miniapp/src/components/App.tsx. Удалить: нет.

## 7. Контракт (клиент)
TabBar.tsx:
    export type Tab = 'home' | 'tasks' | 'menu';
    export const TAB_ORDER: readonly Tab[] = ['home', 'tasks', 'menu'];
    export const TAB_PATHS: Record<Tab, string> = { home: '/home', tasks: '/day', menu: '/menu' };
    export const TAB_LABELS: Record<Tab, string> = { home: 'Главная', tasks: 'Задания', menu: 'Меню' };
    export const TAB_BAR_SPACE = 96;
    export const TAB_BAR_BG = '#1c1c1e';
    export const TAB_PILL_BG = '#3a3a3c';
    export function tabForPath(path: string, last: Tab | null): Tab
tabForPath: '/home' → 'home', '/day' → 'tasks', '/menu' → 'menu'; иначе last, а при null — 'home'. Чистая функция.
TabBarView({ active, onSelect, disabledTabs }):
- nav с тремя button type="button" по TAB_ORDER;
- внутри кнопки — svg 24×24 (fill="none", stroke="currentColor", strokeWidth 2, aria-hidden), под ним подпись;
- у активной aria-current="page", у вкладки из disabledTabs — disabled;
- без хуков.
Иконки:
- домик — path d="M3 11l9-8 9 8v10a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z";
- галочка в квадрате — rect x=3 y=3 width=18 height=18 rx=3 и path d="M8 12l3 3 5-6";
- три полоски — path d="M4 6h16M4 12h16M4 18h16".
Стиль nav: position fixed; left 12, right 12, bottom 12; zIndex 10; display flex; justifyContent space-around; padding 6; borderRadius 24; background TAB_BAR_BG.
Стиль кнопки:
- flex-колонка, gap 2, border none, borderRadius 18, padding 6px 14px, fontSize 12;
- background — TAB_PILL_BG у активной, иначе transparent;
- color — ACCENT у активной, иначе HINT;
- disabled — opacity 0.4.
Цвета: ACCENT = 'var(--tg-theme-accent-text-color, var(--tg-theme-button-color, #2ea6ff))'; HINT = 'var(--tg-theme-hint-color, #8e8e93)'.
TabBar() — useLocation, useNavigate:
- last хранится в useState<Tab | null>(null); active = tabForPath(pathname, last);
- useEffect: если active !== last → setLast(active);
- onSelect(t) → navigate(TAB_PATHS[t]);
- disabledTabs не передаёт.
App.tsx:
- импорт TabBar и TAB_BAR_SPACE из '@/components/TabBar.tsx';
- удалить функцию HelpBar (:81–87) и строку HelpBar под Routes (:327);
- HelpButtonBar и helpBarStyle оставить: их использует фаза later (:313, зона 1c);
- HelpRoute (:105): navigate('/day', { replace: true }) → navigate('/menu', { replace: true }); комментарий :95 — «открыли сразу /help — на /menu»;
- новое состояние: const [startPath, setStartPath] = useState<'/home' | '/day'>('/home');
- retry(): добавить setStartPath('/home');
- onFinish: setHelpOpen(false); setStartPath('/day'); setPhase('app');
- фаза app: Routes обернуть в div со style { paddingBottom: TAB_BAR_SPACE }; Route «*» → Navigate to={startPath} replace; под div внутри HashRouter — TabBar;
- шапка (:23, :25–29): «app — /home при запуске, /day после онбординга (t5n-1b); TabBar внизу; «Помощь» — из «Меню»; later — HelpButtonBar как было (до t5n-1c)»;
- логику фаз, гейт и очередь пауз не трогать.

## 8. БД
Нет.

## 9. Тесты
components/TabBar.test.ts (vitest, node, без DOM и JSX: createElement + renderToStaticMarkup, как pausedScreen.test.ts):
- tabForPath: '/home', '/day', '/menu' при last null, 'tasks' и 'menu' → по пути; '/paused' при 'tasks' → 'tasks'; '/me' и '/me/consents' при 'menu' → 'menu'; '/help' при 'menu' → 'menu'; '/paused', '/me', '/help' при null → 'home'.
- TabBarView active 'tasks': три подписи по порядку; '<svg' ровно 3; aria-current="page" ровно 1, и он стоит перед подписью «Задания» (индекс в строке); '<img' нет; disabled нет.
- TabBarView с disabledTabs ['tasks']: ровно один disabled="".
- Текст App.tsx: нет 'function HelpBar('; есть '<TabBar'; есть "navigate('/menu', { replace: true })"; есть 'startPath'.
Цель: bash tools/check.sh miniapp. Только CI: vite build, docker miniapp.

## 9а. Задетые тесты
- components/pausedScreen.test.ts — не задет. Он читает как текст DayGuard.tsx, pausedScreen.ts, PausedPage.tsx и routes.tsx; App.tsx не читает, HelpBar и HelpButtonBar не упоминает; routes.tsx в 1b не меняется.
- startup.test.ts — не задет: startup.ts не меняется.
- Других тестов с HelpBar, HelpButtonBar и navigation/routes нет (вывод Git Bash Автора @15b9bce, Б5).

## 10. Живые проверки
После выката miniapp (PLAN §4), на А2:
- открыть Mini App → «Главная», панель внизу;
- «Задания» → день;
- «Меню» → 5 пунктов;
- «Помощь» → «Назад» возвращает в «Меню»;
- панель не закрывает низ контента.

## 11. Запреты
AGENT-BRIEF §3, а также:
- не трогать фазы checking, start-error, no-access, number, onboarding, later;
- не трогать SupportScreen, routes.tsx, index.css;
- без новых зависимостей и без внешних иконок;
- не скрывать панель;
- disabledTabs в 1b не использовать.

## 12. Критерии готовности
- запуск → /home; конец онбординга → /day; прямой /help → «Назад» → /menu;
- check miniapp зелёный.

## 13. Оценка
Часы Автора ≈ 0,7; кредиты 0 (КОДЕР).

## 14. РЕВЬЮЕР
Нет: initData, 18+, согласия, rate-limit, роли и оплата не задеты. Гейт «Помощи» — фаза app, как было.
