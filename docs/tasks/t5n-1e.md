# t5n-1e — заставка при открытии Mini App
> Пометка docs-pack-0712: карточка выполнена (#358); §1, §7, §9, §11 устарели (коммент ШТАБа #358). Правда — код #358: ветка от main (t5n-1c уже в main), CSP img-src https://t.me https://*.telesco.pe (OVERRIDES AD-07, #357), referrerPolicy в тесте — без учёта регистра.

## 1. Паспорт
- id: t5n-1e · заголовок PR: «feat(miniapp): t5n-1e — заставка при открытии» · ветка: miniapp/t5n-1e (от головы miniapp/t5n-1c)
- Режим: Р1 (Агент Sonnet 5; один промпт с t5n-1c) · зависит от: t5n-1c. Мерж — после мержа c.

## 2. Цель
В фазе checking вместо «Загрузка…» — заставка: в центре аватар участника (нет аватара — первая буква first_name), приветствие по часам телефона и first_name; внизу — панель из t5n-1c.
Заставка держится max(5 с, до ответа GET /onboarding/status).

## 3. Решения, которые касаются задачи
- [Автор, R-2026-11-26 §6]: «В центре Аватарка Участника приветствие и никнейм из ТГ, внизу так же рисуем интерфейс.»
- [Автор, R-2026-11-26 §6]: «Заставка.first_name, как «[имя А1]» на скрине. Приветствие по времени суток считаем по часам телефона. Заставка держится  минимум 5 секунд или пока грузится если загрузка дольше. Если у участника нет аватарки или Telegram её не отдал — показывать первую букву имени.»
- [ШТАБ-тех, R-2026-11-26 §6]: «аватар — только показ из данных Telegram, на сервере не хранится (Р-3 не задет).»
- К-6 [ШТАБ, указание 5]: заставка — фаза checking. Аватар и first_name — из initData SDK (init.ts: initData.restore — «только для отрисовки»): не хранить, не логировать, на сервер не слать.
- К-6 [ШТАБ-тех, research t5n-1 §3]: приветствия — заглушки по часам 05–11, 12–17, 18–22, 23–04.
- К-6 [ШТАБ-тех, это окно]: минимум 5 с — только при первой попытке (attempt 0); после «Повторить» заставка видна до ответа, без 5 с. Подтверждает ШТАБ до промпта.
- К-6 [ШТАБ, В1 закрыт]: панель на заставке видна (t5n-1c: «Главная» активна, «Задания» и «Меню» неактивны).

## 4. Выдержки архитектуры
docs/architecture/build/miniapp-screens.md, «Навигация», по docs/tasks/t5n-1b.md §4 (@15b9bce): «Панель «Главная / Задания / Меню» не скрывается никогда, в том числе на заставке».
Строка nav.splash в main — не сверена (docs/architecture/** по указанию ШТАБа не открывал); основание задачи — R-2026-11-26 §6.
CSP — шапка apps/miniapp/nginx.conf: «Источник значений: normative/errata-unified.md → E2_csp_default_src.csp_final»; там img-src 'self' data: blob:.

## 4а. Канон и решения
(а) R-2026-11-26 §6; miniapp-screens «Навигация»; E2 (CSP, normative) — по шапке nginx.conf.
(б) E2 csp_final не пускает внешний адрес аватара; R-2026-11-26 §6 требует аватар. Это расширение normative E2.
(в) Врезка в шапку errata-unified.md и запись OVERRIDES.yaml AD-xx — текст формулирует ШТАБ (normative по указанию ШТАБа не открывал). Правка DOCS и sync — до промпта Агенту.
(г) —.

## 5. ЧТО ПРОЧИТАТЬ (файлы целиком)
- apps/miniapp/src/components/App.tsx — ≈16 (после t5n-1c; правка);
- apps/miniapp/src/init.ts — 1,2 (по research; initData.restore, только сверка);
- apps/miniapp/nginx.conf — ≈9,5 (по research; правка CSP);
- apps/miniapp/package.json — 1,1 (версия SDK, только сверка);
- apps/miniapp/src/components/TabBar.test.ts — ≈4 (после c; только сверка, §9а).
Чтение кода ≈ 32 КБ.

## 6. Файлы
Создать: apps/miniapp/src/components/Splash.tsx; apps/miniapp/src/components/Splash.test.ts.
Изменить: apps/miniapp/src/components/App.tsx; apps/miniapp/nginx.conf.
Удалить: нет.

## 7. Контракт (клиент)
Splash.tsx (без импорта SDK и api; без хранилищ, console, fetch):
    export const SPLASH_MIN_MS = 5000;
    export const GREETINGS = { morning: 'Доброе утро', day: 'Добрый день', evening: 'Добрый вечер', night: 'Доброй ночи' } as const; // заглушки до 0-Б
    export function greetingFor(hour: number): string
    export function initialOf(firstName: string): string
    export function holdAtLeast<T>(p: Promise<T>, ms: number): Promise<T>
    export function SplashView(props: { greeting: string; name: string; photoUrl: string | null; onImageError?: () => void })
    export function Splash(props: { firstName: string; photoUrl: string | null })
- greetingFor: 5–11 morning; 12–17 day; 18–22 evening; 23 и 0–4 night.
- initialOf: первая буква после trim, через Array.from (суррогатные пары), toUpperCase; пустое имя → ''.
- holdAtLeast: wait = new Promise(r => setTimeout(r, ms)); p.then(v => wait.then(() => v), e => wait.then(() => { throw e; })). Без Promise.allSettled.
- SplashView (без хуков): div className="page", колонка по центру, minHeight '60vh', gap 12.
  - photoUrl есть → img src={photoUrl} alt="" width 96 height 96, borderRadius '50%', objectFit 'cover', referrerPolicy="no-referrer", onError={onImageError};
  - photoUrl нет → div 96×96, круг, background 'var(--tg-theme-button-color, #2ea6ff)', color 'var(--tg-theme-button-text-color, #fff)', fontSize 40, в нём initialOf(name);
  - под кругом: p с greeting, p с name.
- Splash: useState imgFailed (false); greeting = greetingFor(new Date().getHours()); SplashView photoUrl={imgFailed ? null : photoUrl}, onImageError → setImgFailed(true).
App.tsx:
- импорт Splash, SPLASH_MIN_MS, holdAtLeast из '@/components/Splash.tsx'; initData из '@telegram-apps/sdk-react';
- функция модуля readSplashUser(): { firstName: string; photoUrl: string | null } — try: u = initData.user(); firstName = u?.first_name ?? '', photoUrl = u?.photo_url ?? null; catch → { '', null }. Без логов и записи.
  Имена initData.user, first_name, photo_url для sdk-react ^3.3.9 — ШТАБ сверяет до промпта.
- эффект status: const status = getOnboardingStatus(); const held = attempt === 0 ? holdAtLeast(status, SPLASH_MIN_MS) : status; дальше held.then и catch — как сейчас;
- фаза checking: тело shell — <Splash {...readSplashUser()}/> вместо «Загрузка…»;
- шапка: checking — «заставка (t5n-1e): max(5 с, GET status) при первой попытке; аватар и first_name из initData — только показ».
nginx.conf — две правки (найди / замени, каждая подстрока в файле одна):
- найди: «img-src 'self' data: blob:; font-src» · замени: «img-src 'self' data: blob: https://t.me; font-src»
- найди: «#   img-src     'self' data: blob:          — галереи фото (blob:);» · замени: «#   img-src     'self' data: blob: https://t.me — галереи фото (blob:); аватар заставки (t5n-1e, R-2026-11-26 §6);»
- Хост https://t.me (вид photo_url t.me/i/userpic/…) — ШТАБ сверяет по живому photo_url до промпта, в том числе нет ли редиректа на другой хост.

## 8. БД
Нет.

## 9. Тесты
Splash.test.ts (vitest, node, без DOM и JSX: createElement + renderToStaticMarkup):
- greetingFor: 4, 5, 11, 12, 17, 18, 22, 23, 0 — по границам §7;
- initialOf: 'анна' → 'А'; '  bob' → 'B'; '' → '';
- SplashView с photoUrl: '<img' ровно 1, есть referrerpolicy="no-referrer", greeting и name есть;
- SplashView без photoUrl: '<img' нет, буква есть;
- holdAtLeast (vi.useFakeTimers, advanceTimersByTimeAsync): быстрый resolve не выполнен к 4999 мс, выполнен к 5000; быстрый reject отклоняется только к 5000; медленный (6000) — к 6000;
- исходник Splash.tsx: нет 'localStorage', 'sessionStorage', 'indexedDB', 'console.', 'fetch(', '@telegram-apps', '@/api';
- исходник App.tsx: есть '<Splash', 'holdAtLeast(', 'SPLASH_MIN_MS'; нет 'Загрузка…'; нет 'console.' рядом с readSplashUser (в файле нет 'console.').
Цель: bash tools/check.sh miniapp. Только CI: vite build, docker miniapp (nginx -t).

## 9а. Задетые тесты
- components/TabBar.test.ts — expect по App.tsx (из 1b и 1c: '<TabBar', '<TabBarView', navigate('/menu'…), 'startPath', 'setPhase(' ровно 1, 'goPhase(', 'disabledTabsFor(', нет HelpBar и HelpButtonBar) правкой e не задеты: setPhase не добавляется. Правок нет.
- components/startup.test.ts — не задет: startup.ts в e не меняется.
- Тесты с текстом «Загрузка…» — не проверено: grep в «надо дочитать» ИТОГА окна.

## 10. Живые проверки
После выката miniapp (PLAN §4):
- закрыть и открыть Mini App на А2: аватар (или буква), приветствие по часам телефона, first_name; панель внизу; не меньше 5 с;
- DC logs --since 10m api | grep -ci "img-src" → 0 (нет отчётов CSP об аватаре).

## 11. Запреты
AGENT-BRIEF §3, а также:
- first_name и photo_url не хранить (localStorage, IndexedDB, drafts), не логировать, на сервер не слать;
- не трогать init.ts, startup.ts, TabBar.tsx, index.css;
- без новых зависимостей; CSP — только две правки §7; unsafe-eval не добавлять.

## 12. Критерии готовности
- checking → заставка; первая попытка — max(5 с, status); ошибка status — тоже после 5 с;
- нет аватара или ошибка загрузки → буква;
- check miniapp зелёный.

## 13. Оценка
- Исполнитель: Агент Sonnet 5, одним промптом с t5n-1c, режим Р1 (решение Автора 27.11, SHTAB-DEBTS §0 «Мелочи кода»).
- Основание — только факт: t5n-1 #349 — 308 кредитов за 3 карточки. Расчёт: ≈ 103 на карточку; задетых тестов 0. Итоговую вилку пишет ШТАБ.
- Часы Автора: входят в t5n-1c (один промпт).

## 14. РЕВЬЮЕР
Да: задача читает данные initData (user) для показа и меняет CSP (E2).
