# jwt-refresh-timeout-1 — зависший POST /auth/refresh не держит общий pending (долг #339)

## 1. Паспорт
- id: jwt-refresh-timeout-1. Заголовок PR Агента: «jwt-refresh-timeout-1: предел 20 с для /auth/refresh (долг #339)».
- Ветка Агента: fix/jwt-refresh-timeout-1. Режим: Р1, Агент Sonnet 5 (SHTAB-DEBTS §0, 27.11: мелочи кода — Sonnet, пока кредиты сгорают 18-го). Зависит от: нет. Хэш сверки: main f56356d. Карточку пишет ШТАБ (SHTAB §3-Б: одна область, 2 файла).

## 2. Цель
- Долг SHTAB-DEBTS-2 §7 (дословно): «#339 jwt-mini-1 (передача ШТАБа 02.12, не проверено): 403 + сеть на refresh; visibilityBound в тестах; зависший refresh держит done; performance.now во сне.»
- По коду client.ts@f56356d: doRefresh зовёт fetch(REFRESH_PATH) без предела. Пока fetch висит, общий pending (runPending) не снимается; ensureSession и refreshSession ждут его (waitPending) — все запросы Mini App стоят.
- Прочие 3 пункта #339 сняты ШТАБом по коду (К-5): сеть на refresh — ошибка наверх без цикла (R-29 §3 п.8); visibilityBound — одна подписка на модуль, тестам не мешает; performance.now во сне — сервер даст 401 AUTH_TOKEN_EXPIRED → вход и один повтор (тест 4).

## 3. Решения
- Р1 POST /auth/refresh — с AbortController; предел REFRESH_TIMEOUT_MS = 20 000 мс (как REQUEST_TIMEOUT 20 с у бота). Таймер снимается в finally. Предел охватывает fetch и чтение тела. [ШТАБ-тех, К-5]
- Р2 После отмены — как сейчас по коду: doRefresh бросает ошибку → ensureSession: живой токен → запрос со старым токеном; токена нет → ошибка наверх (R370, waitPending).
- Р3 POST /auth без предела (тест 1: signal у /auth — undefined). request() и прочее — без изменений.

## 4. Выдержки (client.ts@f56356d; К-2 п.5 — «как сейчас»)
- A1 = «const MIN_LEFT_MS = 60_000;» — строка 143, 1 раз.
- A2 = блок из 6 строк подряд (doRefresh), первая — строка 263, 1 раз:
  «  const response = await fetch(apiUrl(REFRESH_PATH), {»
  «    method: 'POST',»
  «    headers: { Accept: 'application/json', Authorization: `Bearer ${sent}` },»
  «    credentials: 'same-origin',»
  «  });»
  «  const payload: unknown = await response.json().catch(() => null);»
- session.test.ts: помощники on, session, OK, paths, count, initOf, headersOf, fetchMock, clock; beforeEach — vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] }); файл кончается «});\n». vitest ^3.2.4 (advanceTimersByTimeAsync есть).

## 5. ЧТО ПРОЧИТАТЬ и 6. Файлы
- Читать: карточку, AGENT-BRIEF.md, docs/decisions/DECISIONS.md, docs/process/CANON-CHECK.md, apps/miniapp/src/api/client.ts (32 548 Б), apps/miniapp/src/api/session.test.ts (10 952 Б).
- Изменить (от apps/miniapp/src/api/): client.ts, session.test.ts. Скрипт вне репо: /home/user/webapp/.tmp/jwt_refresh_timeout_1.py (редактором, не heredoc).
- 7. Контракт и 8. БД — не меняются.

## 9. Скрипт
Пути — от apps/miniapp/src/api/. Якорь — строка файла целиком. Блоки 9.1–9.3 — с отступом markdown 4 пробела: строку брать без первых 4 пробелов, пустые — пустыми.
Проверки до любой записи; провал → print(<текст>), exit 1, ни один файл не меняется: (а) A1 — ровно 1 раз в client.ts, иначе print("A1: <число>"); (б) блок A2 (6 строк подряд) — ровно 1 раз, иначе print("A2: <число>"); (в) оба файла кончаются ровно одним "\n", иначе print("конец: <путь>").
- client.ts: после A1 вставить 9.1; блок A2 (6 строк) заменить 9.2.
- session.test.ts: в конец — одна пустая строка и 9.3, файл кончается одним "\n".
Записать файлы; print("правок: 3"). Запуск из корня репо.

9.1 — после A1:

    /** Предел ожидания POST /auth/refresh: зависший запрос не держит общий pending (#339). */
    const REFRESH_TIMEOUT_MS = 20_000;

9.2 — вместо A2:

      const ctrl = new AbortController();
      const abortTimer = setTimeout(() => ctrl.abort(), REFRESH_TIMEOUT_MS);
      let response: Response;
      let payload: unknown;
      try {
        response = await fetch(apiUrl(REFRESH_PATH), {
          method: 'POST',
          headers: { Accept: 'application/json', Authorization: `Bearer ${sent}` },
          credentials: 'same-origin',
          signal: ctrl.signal,
        });
        payload = await response.json().catch(() => null);
      } finally {
        clearTimeout(abortTimer);
      }

9.3 — в конец session.test.ts:

    describe('session_jwt: предел /auth/refresh (jwt-refresh-timeout-1)', () => {
      it('14. refresh висит → через 20 с отмена, запрос уходит со старым живым токеном', async () => {
        on(AUTH, session('tok-A'));
        on(DAY, OK, OK);
        await apiRequest(DAY);
        clock = 3_600_000 - 30_000;
        fetchMock.mockImplementationOnce(
          (_input: unknown, init?: RequestInit) =>
            new Promise<Response>((_resolve, reject) => {
              init?.signal?.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')));
            }),
        );
        const p = apiRequest(DAY);
        await vi.advanceTimersByTimeAsync(19_999);
        expect(paths()).toEqual([AUTH, DAY, REFRESH]);
        expect(initOf(2).signal).toBeInstanceOf(AbortSignal);
        await vi.advanceTimersByTimeAsync(1);
        await p;
        expect(paths()).toEqual([AUTH, DAY, REFRESH, DAY]);
        expect(headersOf(3).Authorization).toBe('Bearer tok-A');
      });
    });

Цели: bash tools/check.sh miniapp — tsc и vitest без сети и БД; тест 14 должен пройти в sandbox. CI Агент не ждёт (А-CI).
Стоп (в ИТОГ, не чинить): скрипт вышел с кодом 1; тест или tsc упал — код сверх 9.1–9.2 не трогать, тест не подгонять; одна ошибка дважды.

## Задетые тесты (правило «Т»)
- Не ожидается. Основание — Git Bash @f56356d (auth/refresh, refreshSession, getTimerCount, runAllTimers в *.test.ts): refresh — только session.test.ts (тесты 3, 5, 9, 11, 12b, 13 — пути и заголовки, signal refresh не проверяют; тест 1 ждёт signal undefined только у /auth); pauseQueue.test.ts:411 getTimerCount — таймер отмены снимается в finally.

## 10. Живые проверки — нет; Mini App — общая очередь выката (PLAN §4).
## 11. Запреты — AGENT-BRIEF §3; client.ts сверх 9.1–9.2 (authWithInitData, request, ensureSession, тексты ошибок), прочие файлы и тесты; новый помощник; реальные ID, heredoc, ожидание CI; токен — не в логи и не в текст ошибок.
## 12. Готово — «правок: 3»; check.sh miniapp зелёный, тест 14 passed; в diff только 3 правки §9 (+≈40 / −6).
## 13. Оценка — Sonnet 5: 150–300 кредитов, стоп 400. Основание: §9 ≈ 40 строк, 2 файла, npm ci в sandbox; факт Sonnet в Mini App: pause-move-1b-1 #376 / 284, 1b-2 #377 350–500 / 254 (STATE); bot-pause-who-1 #392 120–200 / 185 (У12). Часы Автора — промпт и мерж.
## 14. РЕВЬЮЕР — нет: одна функция, поведение после отмены — существующие ветки.

## Канон и решения
- (а) R-2026-11-29 §1 и §3 п.1 (одно продление за раз, остальные ждут), §3 п.8 («не разлогинивать при неудаче — очередь», R370 через R-29 §2) — цитаты в docs/tasks/jwt-mini-1.md §3. Предел времени продления канон не задаёт — не проверено, ШТАБ-тех (К-5), по образцу бота.
- (б) Противоречий нет. (в) —. (г) Правок канона нет.
