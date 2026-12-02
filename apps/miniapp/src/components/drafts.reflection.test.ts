// apps/miniapp/src/components/drafts.reflection.test.ts — vitest, environment node.
// Черновик рефлексии (miniapp-draft-1, R-29 §1): текст, opId и день; привязка к tg_user_id; без TTL;
// битые записи; ошибки и таймаут хранилища; reflectionDraftAction; ключ opId при восстановлении
// совпадает с телом отчёта, пока отметки не менялись; createReflectionDraftStore в node (indexedDB нет).
import { describe, expect, it } from 'vitest';

import type { DayBlock, DayCurrent } from '../api/client.ts';
import { marksFromDay, reportBody, reuseOpId } from './dayMarks.ts';
import {
  DRAFT_FUTURE_SKEW_MS,
  DRAFT_TTL_MS,
  REFLECTION_DRAFT_MAX_CHARS,
  clearReflectionDraft,
  createMemoryReflectionDraftStore,
  createReflectionDraftStore,
  openReflectionDraft,
  parseStoredReflectionDraft,
  reflectionDraftAction,
  saveReflectionDraft,
  type ReflectionDraft,
  type ReflectionDraftStore,
} from './drafts.ts';

const NOW = Date.UTC(2026, 11, 1, 12, 0, 0);
const USER = 777;
const OTHER = 888;
const DAY = '2026-12-01T04:00:00+03:00';
const DRAFT: ReflectionDraft = { text: 'заглушка рефлексии', opId: 'op-1', day: DAY };

function validStored(over: Record<string, unknown> = {}): Record<string, unknown> {
  return { v: 1, tgUserId: USER, savedAt: NOW, text: DRAFT.text, opId: DRAFT.opId, day: DAY, ...over };
}

function failingStore(): ReflectionDraftStore {
  return {
    get: () => Promise.reject(new Error('idb')),
    put: () => Promise.reject(new Error('idb')),
    clear: () => {
      throw new Error('idb');
    },
  };
}

function hangingStore(): ReflectionDraftStore {
  return {
    get: () => new Promise<unknown>(() => undefined),
    put: () => new Promise<void>(() => undefined),
    clear: () => new Promise<void>(() => undefined),
  };
}

describe('сохранение и чтение', () => {
  it('сохранил → прочитал тот же текст, opId и день', async () => {
    const store = createMemoryReflectionDraftStore();
    await saveReflectionDraft(store, USER, DRAFT, NOW);
    expect(await openReflectionDraft(store, USER, NOW + 1000)).toEqual(DRAFT);
  });

  it('в записи ровно v, tgUserId, savedAt, text, opId, day', async () => {
    const store = createMemoryReflectionDraftStore();
    const extra = { ...DRAFT, token: 'secret', initData: 'x' } as unknown as ReflectionDraft;
    await saveReflectionDraft(store, USER, extra, NOW);
    const stored = store.peek() as Record<string, unknown>;
    expect(Object.keys(stored).sort()).toEqual(['day', 'opId', 'savedAt', 'text', 'tgUserId', 'v']);
    expect(stored).toEqual({ v: 1, tgUserId: USER, savedAt: NOW, text: DRAFT.text, opId: 'op-1', day: DAY });
  });

  it('opId null сохраняется как null', async () => {
    const store = createMemoryReflectionDraftStore();
    await saveReflectionDraft(store, USER, { ...DRAFT, opId: null }, NOW);
    expect(await openReflectionDraft(store, USER, NOW)).toEqual({ ...DRAFT, opId: null });
  });

  it('пустое хранилище → null', async () => {
    expect(await openReflectionDraft(createMemoryReflectionDraftStore(), USER, NOW)).toBeNull();
  });

  it('длинный текст обрезается до REFLECTION_DRAFT_MAX_CHARS кодовых точек', async () => {
    const store = createMemoryReflectionDraftStore();
    await saveReflectionDraft(store, USER, { ...DRAFT, text: '😀'.repeat(REFLECTION_DRAFT_MAX_CHARS + 5) }, NOW);
    const got = await openReflectionDraft(store, USER, NOW);
    expect(got).not.toBeNull();
    expect(Array.from(got?.text ?? '').length).toBe(REFLECTION_DRAFT_MAX_CHARS);
  });
});

describe('очистка при сохранении', () => {
  it('текст из пробелов → хранилище пусто', async () => {
    const store = createMemoryReflectionDraftStore();
    await saveReflectionDraft(store, USER, DRAFT, NOW);
    await saveReflectionDraft(store, USER, { ...DRAFT, text: '   ' }, NOW);
    expect(store.peek()).toBeUndefined();
  });

  it('пользователь неизвестен → хранилище пусто', async () => {
    const store = createMemoryReflectionDraftStore();
    await saveReflectionDraft(store, USER, DRAFT, NOW);
    await saveReflectionDraft(store, null, DRAFT, NOW);
    expect(store.peek()).toBeUndefined();
  });

  it('пустой день → хранилище пусто', async () => {
    const store = createMemoryReflectionDraftStore();
    await saveReflectionDraft(store, USER, { ...DRAFT, day: '' }, NOW);
    expect(store.peek()).toBeUndefined();
  });

  it('clearReflectionDraft стирает запись', async () => {
    const store = createMemoryReflectionDraftStore();
    await saveReflectionDraft(store, USER, DRAFT, NOW);
    await clearReflectionDraft(store);
    expect(store.peek()).toBeUndefined();
  });
});

describe('привязка к tg_user_id и битые записи', () => {
  it('другой tg_user_id → null и очистка', async () => {
    const store = createMemoryReflectionDraftStore();
    await saveReflectionDraft(store, USER, DRAFT, NOW);
    expect(await openReflectionDraft(store, OTHER, NOW)).toBeNull();
    expect(store.peek()).toBeUndefined();
  });

  it('неизвестный пользователь при открытии → null и очистка', async () => {
    const store = createMemoryReflectionDraftStore();
    await saveReflectionDraft(store, USER, DRAFT, NOW);
    expect(await openReflectionDraft(store, null, NOW)).toBeNull();
    expect(store.peek()).toBeUndefined();
  });

  it('битые записи не проходят parseStoredReflectionDraft', () => {
    const bad: unknown[] = [
      null,
      'строка',
      42,
      validStored({ v: 2 }),
      validStored({ tgUserId: OTHER }),
      validStored({ savedAt: 'вчера' }),
      validStored({ savedAt: Number.NaN }),
      validStored({ savedAt: NOW + DRAFT_FUTURE_SKEW_MS + 1 }),
      validStored({ text: 5 }),
      validStored({ text: '  ' }),
      validStored({ text: 'а'.repeat(REFLECTION_DRAFT_MAX_CHARS + 1) }),
      validStored({ opId: 5 }),
      validStored({ opId: '' }),
      validStored({ opId: 'x'.repeat(129) }),
      validStored({ day: '' }),
      validStored({ day: 7 }),
    ];
    for (const raw of bad) expect(parseStoredReflectionDraft(raw, USER, NOW)).toBeNull();
  });

  it('лишние поля отбрасываются', () => {
    expect(parseStoredReflectionDraft(validStored({ token: 't', hash: 'h' }), USER, NOW)).toEqual(DRAFT);
  });

  it('битая запись в хранилище → null и очистка', async () => {
    const store = createMemoryReflectionDraftStore();
    await store.put(validStored({ text: 5 }) as never);
    expect(await openReflectionDraft(store, USER, NOW)).toBeNull();
    expect(store.peek()).toBeUndefined();
  });

  it('TTL нет: запись старше 24 ч открывается', async () => {
    const store = createMemoryReflectionDraftStore();
    await saveReflectionDraft(store, USER, DRAFT, NOW);
    expect(await openReflectionDraft(store, USER, NOW + DRAFT_TTL_MS * 3)).toEqual(DRAFT);
  });
});

describe('ошибки и таймаут хранилища', () => {
  it('ошибка чтения → null, не бросает', async () => {
    expect(await openReflectionDraft(failingStore(), USER, NOW)).toBeNull();
  });

  it('ошибка записи и очистки не бросает', async () => {
    await expect(saveReflectionDraft(failingStore(), USER, DRAFT, NOW)).resolves.toBeUndefined();
    await expect(saveReflectionDraft(failingStore(), null, DRAFT, NOW)).resolves.toBeUndefined();
    await expect(clearReflectionDraft(failingStore())).resolves.toBeUndefined();
  });

  it('хранилище не отвечает → null по таймауту', async () => {
    expect(await openReflectionDraft(hangingStore(), USER, NOW, 10)).toBeNull();
  });
});

describe('reflectionDraftAction', () => {
  it('нет черновика → keep', () => {
    expect(reflectionDraftAction(null, 'open', DAY)).toBe('keep');
  });

  it('день сдан, в очереди или закрыт → clear', () => {
    for (const view of ['submitted', 'queued', 'closed']) {
      expect(reflectionDraftAction(DRAFT, view, DAY)).toBe('clear');
    }
  });

  it('другой день → clear', () => {
    expect(reflectionDraftAction(DRAFT, 'open', '2026-12-02T04:00:00+03:00')).toBe('clear');
    expect(reflectionDraftAction(DRAFT, 'not_active', '2026-12-02T04:00:00+03:00')).toBe('clear');
  });

  it('день открыт и совпал → restore', () => {
    expect(reflectionDraftAction(DRAFT, 'open', DAY)).toBe('restore');
  });

  it('день не открыт или неизвестен → keep', () => {
    expect(reflectionDraftAction(DRAFT, 'not_active', DAY)).toBe('keep');
    expect(reflectionDraftAction(DRAFT, 'entering', DAY)).toBe('keep');
    expect(reflectionDraftAction(DRAFT, 'open', null)).toBe('keep');
    expect(reflectionDraftAction(DRAFT, 'open', '')).toBe('keep');
    expect(reflectionDraftAction(DRAFT, 'unknown', undefined)).toBe('keep');
  });
});

describe('ключ opId при восстановлении', () => {
  const blocks = [
    { block_id: 'b1', mark: 'done' },
    { block_id: 'b2', mark: 'not_done' },
  ] as unknown as DayBlock[];
  const resp = { blocks, reflection_required: true, day_started_at: DAY } as unknown as DayCurrent;

  it('тот же текст и отметки → тот же opId', () => {
    const restored = {
      opId: 'op-1',
      key: JSON.stringify(reportBody(resp.blocks ?? [], marksFromDay(resp), DRAFT.text)),
    };
    const body = reportBody(resp.blocks ?? [], marksFromDay(resp), DRAFT.text);
    expect(reuseOpId(restored, body, () => 'new').opId).toBe('op-1');
  });

  it('отметки сменились → новый opId', () => {
    const restored = {
      opId: 'op-1',
      key: JSON.stringify(reportBody(resp.blocks ?? [], marksFromDay(resp), DRAFT.text)),
    };
    const body = reportBody(resp.blocks ?? [], { b1: 'not_done', b2: 'not_done' }, DRAFT.text);
    expect(reuseOpId(restored, body, () => 'new').opId).toBe('new');
  });
});

describe('createReflectionDraftStore в node', () => {
  it('indexedDB нет: put → get отдаёт ту же запись', async () => {
    const store = createReflectionDraftStore();
    const record = { v: 1 as const, tgUserId: USER, savedAt: NOW, text: DRAFT.text, opId: DRAFT.opId, day: DAY };
    await store.put(record);
    expect(await store.get()).toEqual({ v: 1, tgUserId: USER, savedAt: NOW, text: DRAFT.text, opId: DRAFT.opId, day: DAY });
  });
});
