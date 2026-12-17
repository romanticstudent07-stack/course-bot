// apps/miniapp/src/api/session.test.ts — session_jwt в api/client.ts (карточка jwt-mini-1 §9, тесты 1–13).
// fetch — подмена с ответами по пути; SDK — мок retrieveRawInitData; время сессии — resetSessionForTests({ now }).
// Фейковые таймеры — только setTimeout и clearTimeout; performance.now ими не подменяется.
import { retrieveRawInitData } from '@telegram-apps/sdk-react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import {
  ApiError,
  INIT_DATA_HEADER,
  apiRequest,
  ensureSession,
  refreshSession,
  resetSessionForTests,
  sessionOnVisible,
} from './client.ts';

vi.mock('@telegram-apps/sdk-react', () => ({
  retrieveRawInitData: vi.fn(() => 'query_id=test&hash=test'),
}));

const INIT = 'query_id=test&hash=test';
const AUTH = '/miniapp/v1/auth';
const REFRESH = '/miniapp/v1/auth/refresh';
const DAY = '/miniapp/v1/day/current';

interface Reply {
  status: number;
  body: unknown;
}

let routes: Record<string, Reply[]> = {};
let clock = 0;

function on(path: string, ...replies: Reply[]): void {
  routes[path] = [...(routes[path] ?? []), ...replies];
}

function session(tok: string, expiresIn = 3600): Reply {
  return { status: 200, body: { session_jwt: tok, expires_in: expiresIn, api_version: 'v1' } };
}

function fail(status: number, code: string, message = 'error'): Reply {
  return { status, body: { code, message } };
}

const OK: Reply = { status: 200, body: { ok: true } };

function pathOf(input: unknown): string {
  const s = String(input);
  const i = s.indexOf('/miniapp/');
  return i >= 0 ? s.slice(i) : s;
}

function makeFetch() {
  return vi.fn(async (input: unknown, _init?: RequestInit): Promise<Response> => {
    const path = pathOf(input);
    const reply = routes[path]?.shift();
    if (!reply) throw new Error(`no reply for ${path}`);
    return new Response(JSON.stringify(reply.body), { status: reply.status });
  });
}

let fetchMock: ReturnType<typeof makeFetch>;

function paths(): string[] {
  return fetchMock.mock.calls.map((c) => pathOf(c[0]));
}

function count(path: string): number {
  return paths().filter((p) => p === path).length;
}

function initOf(i: number): RequestInit {
  return fetchMock.mock.calls[i][1] ?? {};
}

function headersOf(i: number): Record<string, string> {
  return (initOf(i).headers ?? {}) as Record<string, string>;
}

async function caught(p: Promise<unknown>): Promise<unknown> {
  return p.then(
    () => null,
    (e: unknown) => e,
  );
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] });
  vi.clearAllMocks();
  vi.mocked(retrieveRawInitData).mockImplementation(() => INIT);
  routes = {};
  clock = 0;
  resetSessionForTests({ now: () => clock });
  fetchMock = makeFetch();
  vi.stubGlobal('fetch', fetchMock);
});

afterEach(() => {
  resetSessionForTests();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe('session_jwt: вход и заголовки', () => {
  it('1. первый запрос → POST /auth, затем Bearer без X-Telegram-Init-Data', async () => {
    on(AUTH, session('tok-A'));
    on(DAY, OK);
    await apiRequest(DAY);
    expect(paths()).toEqual([AUTH, DAY]);
    const auth = initOf(0);
    expect(auth.method).toBe('POST');
    expect(auth.body).toBeUndefined();
    expect(auth.signal).toBeUndefined();
    expect(auth.credentials).toBe('same-origin');
    expect(headersOf(0)[INIT_DATA_HEADER]).toBe(INIT);
    expect(headersOf(0).Authorization).toBeUndefined();
    expect(headersOf(0)['X-Client-Op-Id']).toBeUndefined();
    expect(headersOf(1).Authorization).toBe('Bearer tok-A');
    expect(headersOf(1)[INIT_DATA_HEADER]).toBeUndefined();
  });

  it('2. два параллельных запроса → один POST /auth', async () => {
    on(AUTH, session('tok-A'));
    on(DAY, OK, OK);
    await Promise.all([apiRequest(DAY), apiRequest(DAY)]);
    expect(count(AUTH)).toBe(1);
    expect(count(DAY)).toBe(2);
    expect(headersOf(1).Authorization).toBe('Bearer tok-A');
    expect(headersOf(2).Authorization).toBe('Bearer tok-A');
  });

  it('3. остаток < 60 с → POST /auth/refresh перед запросом, запрос с новым токеном', async () => {
    on(AUTH, session('tok-A'));
    on(DAY, OK, OK);
    on(REFRESH, session('tok-B'));
    await apiRequest(DAY);
    clock = 3_600_000 - 30_000;
    await apiRequest(DAY);
    expect(paths()).toEqual([AUTH, DAY, REFRESH, DAY]);
    expect(headersOf(2).Authorization).toBe('Bearer tok-A');
    expect(headersOf(2)[INIT_DATA_HEADER]).toBeUndefined();
    expect(headersOf(3).Authorization).toBe('Bearer tok-B');
  });
});

describe('session_jwt: 401 и 403 по токену', () => {
  it('4. 401 AUTH_TOKEN_EXPIRED → /auth → один повтор с тем же X-Client-Op-Id; второй 401 → ApiError', async () => {
    on(AUTH, session('tok-A'), session('tok-B'));
    on(DAY, fail(401, 'AUTH_TOKEN_EXPIRED'), fail(401, 'AUTH_TOKEN_EXPIRED'));
    const err = await caught(apiRequest(DAY, { method: 'POST', body: { a: 1 }, clientOpId: 'op-1' }));
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(401);
    expect(fetchMock).toHaveBeenCalledTimes(4);
    expect(paths()).toEqual([AUTH, DAY, AUTH, DAY]);
    expect(headersOf(1)['X-Client-Op-Id']).toBe('op-1');
    expect(headersOf(3)['X-Client-Op-Id']).toBe('op-1');
    expect(initOf(3).body).toBe(initOf(1).body);
    expect(headersOf(3).Authorization).toBe('Bearer tok-B');
  });

  it('5. 403 AUTH_PARTICIPANT_REQUIRED → /auth/refresh → повтор с новым токеном', async () => {
    on(AUTH, session('tok-A'));
    on(DAY, fail(403, 'AUTH_PARTICIPANT_REQUIRED'), OK);
    on(REFRESH, session('tok-B'));
    const res = await apiRequest<{ ok: boolean }>(DAY);
    expect(res).toEqual({ ok: true });
    expect(paths()).toEqual([AUTH, DAY, REFRESH, DAY]);
    expect(headersOf(3).Authorization).toBe('Bearer tok-B');
  });

  it('6. /auth 404 → дальше X-Telegram-Init-Data без Authorization; /auth больше не зовётся', async () => {
    on(AUTH, { status: 404, body: { detail: 'Not Found' } });
    on(DAY, OK, OK);
    await apiRequest(DAY);
    await apiRequest(DAY);
    expect(count(AUTH)).toBe(1);
    expect(paths()).toEqual([AUTH, DAY, DAY]);
    for (const i of [1, 2]) {
      expect(headersOf(i)[INIT_DATA_HEADER]).toBe(INIT);
      expect(headersOf(i).Authorization).toBeUndefined();
    }
  });

  it('7. /auth 401 → ApiError(401) наверх, один вызов fetch', async () => {
    on(AUTH, fail(401, 'TG_INIT_INVALID'));
    const err = await caught(apiRequest(DAY));
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(401);
    expect((err as ApiError).code).toBe('TG_INIT_INVALID');
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it('8. нет initData → /auth не зовётся, запрос без заголовков авторизации', async () => {
    vi.mocked(retrieveRawInitData).mockImplementation((() => undefined) as never);
    on(DAY, OK);
    await apiRequest(DAY);
    expect(paths()).toEqual([DAY]);
    expect(headersOf(0)[INIT_DATA_HEADER]).toBeUndefined();
    expect(headersOf(0).Authorization).toBeUndefined();
  });

  it('9. refresh → 401 AUTH_SESSION_EXPIRED → ровно один /auth, затем запрос', async () => {
    on(AUTH, session('tok-A'), session('tok-B'));
    on(DAY, OK, OK);
    on(REFRESH, fail(401, 'AUTH_SESSION_EXPIRED'));
    await apiRequest(DAY);
    clock = 3_600_000 - 30_000;
    await apiRequest(DAY);
    expect(paths()).toEqual([AUTH, DAY, REFRESH, AUTH, DAY]);
    expect(headersOf(4).Authorization).toBe('Bearer tok-B');
  });
});

describe('session_jwt: ответы и тексты ошибок', () => {
  it('10. /auth 200 без session_jwt → Error без initData в message', async () => {
    on(AUTH, { status: 200, body: { expires_in: 3600, api_version: 'v1' } });
    const err = await caught(apiRequest(DAY));
    expect(err).toBeInstanceOf(Error);
    expect(err).not.toBeInstanceOf(ApiError);
    expect((err as Error).message).toBe('session: bad response');
    expect((err as Error).message).not.toContain(INIT);
    expect(count(DAY)).toBe(0);
  });

  it('11. токен не попадает в message ApiError и Error', async () => {
    const secret = 'tok-SECRET-123';
    on(AUTH, session(secret));
    on(DAY, fail(500, 'INTERNAL', 'boom'));
    const apiErr = await caught(apiRequest(DAY));
    expect(apiErr).toBeInstanceOf(ApiError);
    expect((apiErr as ApiError).message).not.toContain(secret);
    expect(String(apiErr)).not.toContain(secret);

    on(REFRESH, fail(503, 'SERVICE_UNAVAILABLE'));
    const refreshErr = await caught(refreshSession());
    expect(refreshErr).toBeInstanceOf(ApiError);
    expect((refreshErr as ApiError).message).not.toContain(secret);

    resetSessionForTests({ now: () => clock });
    on(AUTH, { status: 200, body: { session_jwt: secret, expires_in: 0, api_version: 'v1' } });
    const badErr = await caught(apiRequest(DAY));
    expect(badErr).toBeInstanceOf(Error);
    expect((badErr as Error).message).not.toContain(secret);
    expect((badErr as Error).message).not.toContain(INIT);
  });
});

describe('session_jwt: возврат в приложение и таймер', () => {
  it('12a. sessionOnVisible: токен истёк → сброс без fetch, следующий запрос через /auth', async () => {
    on(AUTH, session('tok-A'), session('tok-B'));
    on(DAY, OK, OK);
    await apiRequest(DAY);
    clock = 3_600_001;
    sessionOnVisible();
    expect(fetchMock).toHaveBeenCalledTimes(2);
    await apiRequest(DAY);
    expect(paths()).toEqual([AUTH, DAY, AUTH, DAY]);
    expect(headersOf(3).Authorization).toBe('Bearer tok-B');
  });

  it('12b. sessionOnVisible: осталось < 300 с → один /auth/refresh', async () => {
    on(AUTH, session('tok-A'));
    on(DAY, OK, OK);
    on(REFRESH, session('tok-B'));
    await apiRequest(DAY);
    clock = 3_600_000 - 200_000;
    sessionOnVisible();
    await ensureSession();
    expect(count(REFRESH)).toBe(1);
    await apiRequest(DAY);
    expect(count(REFRESH)).toBe(1);
    expect(count(AUTH)).toBe(1);
    expect(headersOf(3).Authorization).toBe('Bearer tok-B');
  });

  it('13. таймер: expires_in 3600 → через 3300 с один /auth/refresh', async () => {
    on(AUTH, session('tok-A', 3600));
    on(DAY, OK);
    on(REFRESH, session('tok-B'));
    await apiRequest(DAY);
    vi.advanceTimersByTime(3_299_999);
    expect(count(REFRESH)).toBe(0);
    vi.advanceTimersByTime(1);
    await ensureSession();
    expect(count(REFRESH)).toBe(1);
    const i = paths().indexOf(REFRESH);
    expect(headersOf(i).Authorization).toBe('Bearer tok-A');
  });
});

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
