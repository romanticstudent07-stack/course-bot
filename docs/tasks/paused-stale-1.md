# paused-stale-1 — /paused: GET упал при прежних данных → строка «не удалось обновить» (долг #312)

## 1. Паспорт
- Режим Р1, Агент Sonnet 5. Оценка 150–250 кр. (ориентиры #394 — 219, #398 — 216).
- Ветка: fix/paused-stale-1. Заголовок PR: «paused-stale-1: /paused — строка при ошибке GET над прежними данными (долг #312)».
- Основание: SHTAB-DEBTS-2 §7 «#312 (не блокер): если GET /pause упал при уже полученных данных, /paused показывает старые данные без ошибки (pausedView c3b-1)». Код @e248b9a сверен ШТАБом: pause.ts (reread: при ошибке data остаётся, error задан; успех — error = null), pausedScreen.ts, PausedPage.tsx, pausedScreen.test.ts.
- Правило К — docs/process/CANON-CHECK.md. Текст — заглушка интерфейса [ШТАБ-тех], не текст курса.

## 2. Решение [ШТАБ-тех]
В PausedViewModel появляется поле stale: !closed && data !== null && error !== null. PausedPage выводит над message строку PAUSED_TEXT.stale. Кнопки и вид не меняются: прежние данные остаются, как было.

## 3. Правки apps/miniapp/src/components/pausedScreen.ts (каждая строка «найти» — ровно 1 раз)
П1. Найти:
```ts
  progressBar: 'Ход паузы',
```
Заменить:
```ts
  progressBar: 'Ход паузы',
  stale: '[заглушка] Не удалось обновить. Показаны прежние данные.',
```
П2. Найти:
```ts
  message: string | null;
}
```
Заменить:
```ts
  message: string | null;
  /** Последний GET упал, показаны прежние данные (#312). */
  stale: boolean;
}
```
П3. Найти:
```ts
export function pausedView(snapshot: PauseView, nowMs: number): PausedViewModel {
```
Заменить:
```ts
function baseView(snapshot: PauseView, nowMs: number): Omit<PausedViewModel, 'stale'> {
```
П4. Дописать в конец файла (одна пустая строка перед блоком; файл кончается одним \n):
```ts

/** Вид экрана + stale (#312): данные есть, последний GET упал → строка PAUSED_TEXT.stale над прежними данными. */
export function pausedView(snapshot: PauseView, nowMs: number): PausedViewModel {
  const stale = !snapshot.closed && snapshot.data !== null && snapshot.error !== null;
  return { ...baseView(snapshot, nowMs), stale };
}
```

## 4. Правки apps/miniapp/src/pages/PausedPage/PausedPage.tsx
П5. Найти:
```ts
import { pauseErrorToApi, pausedView, type PauseBar } from '@/components/pausedScreen.ts';
```
Заменить:
```ts
import { PAUSED_TEXT, pauseErrorToApi, pausedView, type PauseBar } from '@/components/pausedScreen.ts';
```
П6. Найти:
```tsx
      {model.message !== null && <p>{model.message}</p>}
```
Заменить:
```tsx
      {model.stale && <p>{PAUSED_TEXT.stale}</p>}
      {model.message !== null && <p>{model.message}</p>}
```

## 5. Тесты apps/miniapp/src/components/pausedScreen.test.ts
П7. Дописать в конец файла (одна пустая строка перед блоком; файл кончается одним \n):
```ts

describe('pausedView: прежние данные при ошибке GET (#312)', () => {
  const err = { status: 503, code: 'SERVICE_UNAVAILABLE', retryAfter: null };

  it('данные есть и GET упал → прежний вид и stale', () => {
    const v = pausedView(snap(pauseStatus(), { error: err }), NOW);
    expect(v.kind).toBe('request');
    expect(v.buttons).toEqual(['request']);
    expect(v.stale).toBe(true);
  });

  it('без ошибки, без данных и при closed → stale false', () => {
    expect(pausedView(snap(pauseStatus()), NOW).stale).toBe(false);
    expect(pausedView(snap(null, { error: err }), NOW).stale).toBe(false);
    expect(pausedView(snap(pauseStatus(), { error: err, closed: true }), NOW).stale).toBe(false);
  });

  it('PausedPage.tsx: показывает PAUSED_TEXT.stale', () => {
    expect(source('../pages/PausedPage/PausedPage.tsx')).toContain('{model.stale && <p>{PAUSED_TEXT.stale}</p>}');
  });
});
```
Задетые тесты (правило «Т»): в pausedScreen.test.ts нет toEqual всей модели; статические проверки PausedPage.tsx (setTimeout ×2, POST, Navigate) не задеты. Другие файлы тестов — сверка ШТАБа Git Bash до промпта.

## 6. Проверка
bash tools/check.sh miniapp — 1 прогон (tsc + vitest). Упал тест вне списка → не чинить, стоп, имя и ошибка — в ИТОГ.

## 7. Запрещено
Всё, кроме П1–П7; pause.ts и прочие файлы; менять другие ветки pausedView; новые таймеры, хранилища, зависимости; AGENT-BRIEF §3; heredoc.

## 8. Выкат
miniapp — в общую очередь (PLAN §4); живая проверка — в общей сессии.
