# t5n-1a — «Главная» (заглушка) и «Меню»

## 1. Паспорт
- id: t5n-1a · заголовок PR: «feat(miniapp): t5n-1a — экраны «Главная» и «Меню»» · ветка: miniapp/t5n-1a
- Режим: Р0+ (КОДЕР, 0 кредитов) · зависит от: нет (канон навигации в main, sync #346). Цепочка: a → b; t5n-1d — независимо.

## 2. Цель
Два новых экрана фазы app: /home — «Главная», заглушка о проекте без данных участника; /menu — «Меню», пять пунктов со ссылками на уже существующие маршруты. Панели ещё нет (t5n-1b), App.tsx не трогаем: до t5n-1b экраны открываются только по адресу #/home и #/menu.

## 3. Решения, которые касаются задачи
- [Автор против канона → DECISIONS, R-2026-11-26 §3]: «КНОПКА «ГЛАВНАЯ» (иконка — домик) Презентация проекта. Экран «что это и для чего»: описание проекта, его смысл, что даёт участнику. Ничего личного: никаких данных участника, заданий и прогресса здесь нет.»
- [Автор, R-2026-11-26 §3]: «Тексты «Главной» Пока ставим заглушку.»
- [Автор, R-2026-11-26 §3]: «то что может находится в одном пункте то мы объединяем и лишнего не плодим. Пункты свернуть согласен.» Свёрнуто: 13–18 → «Пауза»; 20–22 → «Помощь»; 8–10 → «Мои согласия»; 12 убран (Р-6).
- [Автор против канона → DECISIONS, R-2026-11-26 §4]: ««Помощь» в кнопке меню.» Меняет Р-19: «Помощь» — только в «Меню».
- К-6 [ШТАБ-тех, К-5, Б1]: пункт «Пауза» в «Меню» виден всегда; скрытие по 10-04 — не в этой задаче (отдельная задача, когда API отдаст состояние участника); отказ — от сервера, как сейчас на /paused.
- К-6 [ШТАБ-тех, указание 7]: в «Меню» только пункты с маршрутом (research t5n-1 §4): Моя карточка /me, Карта изменений /me/change-map, Мои согласия /me/consents, Пауза /paused, Помощь /help. Остальные не показываем — список «Отложено» ниже.
- К-6 [ШТАБ, В1 закрыт: R-2026-11-26 §3 «Панель не скрыта никогда»]: «Помощь» в «Меню» — только после 18+ и согласий (Р-19). /menu существует только в фазе app — условие выполняется само.

## 4. Выдержки архитектуры (КОДЕР канон не читает)
docs/architecture/build/miniapp-screens.md, раздел «## Навигация (R-2026-11-26 §3–§6)», @15b9bce, дословно:
    | `nav.home` | `/home` | «Главная»: о проекте, без данных участника; текст — заглушка; пока онбординг не закончен — кнопка «Продолжить» к текущему шагу |
    | `nav.menu` | `/menu` | «Меню»: свёрнутые пункты R-2026-11-26 §3; видимость — 10-04 |
    | `support.help` | `/help` | «Помощь» — только из «Меню», после 18+ и согласий (Р-19, R-2026-11-26 §4) |
    Панель «Главная / Задания / Меню» не скрывается никогда, в том числе на заставке; при запуске — «Главная»; «Задания» = `day.current`; подтверждение закрытия — всегда (R-2026-11-26 §5).
Тот же файл, раздел «Карточка участника»: «`me.card` | `/me`», «`me.consents` | `/me/consents`», «`me.change-map` | `/me/change-map`»; раздел «Жизненный цикл»: «`lifecycle.paused` | `/paused`».
Кнопка «Продолжить» на «Главной» — t5n-1c, не эта задача.

## 4а. Канон и решения
(а) miniapp-screens.md «Навигация» (nav.home, nav.menu, support.help); 10-04 «Инвентарь» (видимость V53); 10-05 §3 — в main с sync #346.
(б) Противоречий с DECISIONS нет. Строка Р-19 «внизу Mini App» перекрыта строкой шапки DECISIONS «Навигация 26.11 … меняет Р-19»; правку Р-19 сделает ШТАБ docs-пакетом.
(в) Нет.
(г) Правок канона нет.

## 5. ЧТО ПРОЧИТАТЬ (файлы целиком)
База КОДЕРА: docs/process/CODER.md 6; docs/process/PACK.md 13; AGENT-BRIEF.md 17; docs/decisions/DECISIONS.md 8; docs/decisions/R-2026-11-26.md 10; docs/decisions/R-2026-11-21.md ≈; docs/decisions/R-2026-11-29.md ≈ (размеры ≈, впишет ШТАБ в старт КОДЕРА); эта карточка ≈ 9.
Код:
- apps/miniapp/src/navigation/routes.tsx — 1,3 (правка);
- apps/miniapp/src/pages/MePage/MeCardPage.tsx — 3,4 (образец страницы и Link; не правится).
Чтение КОДЕРА ≈ 68 КБ + R-2026-11-21 + R-2026-11-29; при двух R до 60 КБ — до 128 КБ из 130.
Строки — по чтению @15b9bce; сверь grep -n, ±2.

## 6. Файлы
Создать:
- apps/miniapp/src/components/nav.ts
- apps/miniapp/src/components/nav.test.ts
- apps/miniapp/src/pages/HomePage/HomePage.tsx
- apps/miniapp/src/pages/MenuPage/MenuPage.tsx
Изменить: apps/miniapp/src/navigation/routes.tsx. Удалить: нет.
Файла pages/HomePage/HomePage.tsx в main нет (research t5n-1 §1). Старый HomePage.tsx из STATE «Мелочи» не трогать. Файл по новому пути уже есть → стоп, ИТОГ.

## 7. Контракт (только клиент; API не трогаем)
components/nav.ts — без React и без импортов из api:
    export const HOME_TEXT = { title: 'Главная', body: 'О проекте — текст появится позже.' } as const;
    export const MENU_TITLE = 'Меню';
    export interface MenuItem { id: string; label: string; to: string }
    export const MENU_ITEMS: readonly MenuItem[] = [
      { id: 'card', label: 'Моя карточка', to: '/me' },
      { id: 'change-map', label: 'Карта изменений', to: '/me/change-map' },
      { id: 'consents', label: 'Мои согласия', to: '/me/consents' },
      { id: 'pause', label: 'Пауза', to: '/paused' },
      { id: 'help', label: 'Помощь', to: '/help' },
    ];
HomePage.tsx:
- export function HomeView() — без хуков: h1 HOME_TEXT.title, p HOME_TEXT.body;
- export function HomePage() — div className="page" со style pageStyle (как в MeCardPage), внутри HomeView;
- без запросов к API, initData, хранилищ.
MenuPage.tsx:
- export function MenuView() — h1 MENU_TITLE и Link to={item.to} на каждый пункт MENU_ITEMS по порядку;
- export function MenuPage() — та же обёртка page;
- «Пауза» показывается всегда.
navigation/routes.tsx:
- импорты HomePage и MenuPage;
- в начало массива routes две строки: { path: '/home', Component: HomePage }, { path: '/menu', Component: MenuPage };
- в комментарий над массивом — строка «/home — nav.home, /menu — nav.menu (t5n-1a; R-2026-11-26 §3)»;
- остальные строки массива не менять.

## 8. БД
Нет.

## 9. Тесты
components/nav.test.ts (vitest, environment node, без DOM, без JSX — как pausedScreen.test.ts):
- MENU_ITEMS: ровно 5; порядок id: card, change-map, consents, pause, help; пути не повторяются.
- Каждый to, кроме '/help', есть в тексте routes.tsx как подстрока path: '<to>' (readFileSync через new URL, как source() в pausedScreen.test.ts); '/help' — подстрока path="/help" в тексте components/App.tsx.
- В тексте routes.tsx есть path: '/home' и path: '/menu'.
- HomeView (createElement + renderToStaticMarkup): в разметке есть HOME_TEXT.title и HOME_TEXT.body.
- Текст HomePage.tsx и MenuPage.tsx не содержит api/client (нет данных участника).
Цель: bash tools/check.sh miniapp. Только CI: miniapp (vite build), docker miniapp.

## 9а. Задетые тесты
- components/pausedScreen.test.ts — правки нет, но есть условие. Тест читает routes.tsx как текст и ждёт подстроку path: '/paused' → строку { path: '/paused', Component: PausedPage } не менять: ни кавычки, ни пробелы.
- Других тестов с navigation/routes нет (вывод Git Bash Автора @15b9bce, указание Б5).

## 10. Живые проверки
После выката miniapp (PLAN §4), вместе с t5n-1b, на А2: «Меню» → 5 пунктов; каждый открывает свой экран; «Помощь» → «Назад»; «Главная» — заглушка без данных участника.

## 11. Запреты
AGENT-BRIEF §3, а также:
- не трогать App.tsx, SupportScreen, PausedPage, страницы /me*;
- не добавлять пункты без маршрута;
- не скрывать «Паузу» на клиенте;
- без новых зависимостей;
- без запросов к API на «Главной» и в «Меню»;
- тексты — только заглушки;
- ничего не логировать.

## 12. Критерии готовности
- /home и /menu открываются по адресу;
- 5 пунктов — как в §7;
- check miniapp зелёный;
- pausedScreen.test.ts зелёный без правки.

## Отложено (экранов или API нет — отдельные задачи)
- Пройденное (1), Мои этапы (2);
- Результат Чек-Апа (5), Апелляция (6);
- Индикатор жизней (7) — по канону внутри me.card;
- Отзыв согласия (9), Удаление ПДн (10) — MeConsentsPage только просмотр;
- Экспорт данных (11);
- Пауза: перенести (16), дополнительная (17) — в API нет;
- Экран возвращения (19);
- Поддержка: читать ответы (22) — не проверено;
- Начать заново (23);
- скрытие «Паузы» по 10-04 (V53) — задача api.
Пункт 12 убран (Р-6).

## 13. Оценка
Часы Автора ≈ 0,5; кредиты 0 (КОДЕР).

## 14. РЕВЬЮЕР
Нет: initData, 18+, согласия, rate-limit, роли БД и оплата не задеты.
