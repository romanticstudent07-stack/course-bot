// apps/miniapp/src/pages/DayPage/DayPage.tsx — экран текущего дня /day (day-screen-a; DM 3.1–3.3, 3.19).
//
// Один GET /miniapp/v1/day/current при монтировании, по «Обновить» и по таймеру refetchDelayMs
// (таймер чистится при размонтировании и при каждом новом ответе). После ответа — /texts/bulk
// только для новых ключей; ошибка текстов экран не ломает (pickText даёт заглушку).
// «Какой экран» — только status, «можно ли нажать» — только buttons_active; окно 04:00–00:00
// клиент не считает; дата и время — из строки сервера (wallClock). Ответы на устройстве не хранятся.
// day-screen-b: под блоком «Выполнил» / «Не выполнил» (PUT /day/marks, сразу на сервер — DM 3.4),
// «Отправить отчёт» (POST /day/report/submit) — когда отмечены все блоки (DM 3.3). Один X-Client-Op-Id
// на то же тело: повтор после ошибки — с ним же (D-17). «Отправлено» — только после 200 (DM 3.11);
// после первого нажатия кнопка гаснет (DM 3.10). Вердикт экран не показывает (DM 3.19).
// miniapp-fix-2: «Обновить» — без «Загрузка…», экран остаётся, кнопка гаснет и пишет «Обновляем…».
// miniapp-fix-2: 503 SERVICE_UNAVAILABLE — 2 повтора GET (2 с, 4 с) тем же timerRef (dayRetryDelayMs).
// miniapp-refl-1: поле рефлексии (03 §3.12) — в view open при reflection_required из GET под блоками
// textarea «Рефлексия»; «Отправить отчёт» активна от 2 символов после trim; текст уходит полем
// reflection. Текст рефлексии — в памяти и в черновике drafts.ts (miniapp-draft-1), не в консоль;
// фоновый GET его не сбрасывает, после 200 поле очищается; 422 REFLECTION_REQUIRED — своё сообщение
// и перечитать день.
// miniapp-draft-1 (R-29 §1): черновик рефлексии {text, opId, day} открывается один раз при монтировании;
// каждый успешный GET решает reflectionDraftAction: restore — текст в поле (если поле пустое) и тот же
// X-Client-Op-Id для того же тела; clear — удалить. Удаление: после 200, при 409 DAY_ALREADY_SUBMITTED,
// при закрытом или сменившемся дне. 409 IDEMPOTENCY_CONFLICT → opId черновика null, текст остаётся (Ш-32).
// t5n-1c: номер участника (решение Автора 04.12) — из памяти App, ShortNoContext; нет — строки нет.
// miniapp-i3-2a: под «Обновить» — ссылка на /me (me.card), только когда поле рефлексии пустое и отчёт не отправляется (Ш-2).
import { useCallback, useContext, useEffect, useRef, useState, type CSSProperties } from 'react';
import { Link } from 'react-router-dom';

import {
  ApiError,
  getDayCurrent,
  newClientOpId,
  postDayReport,
  postDayTestEnter,
  postTextsBulk,
  putDayMark,
  readTgUserId,
  type DayBlock,
  type DayCurrent,
  type DayMarkValue,
} from '@/api/client.ts';
import {
  REFLECTION_LABEL,
  REFLECTION_MAX,
  actionMessage,
  canPressMark,
  canSendReport,
  markErrorAction,
  markLabels,
  marksFromDay,
  reflectionRequired,
  reportBody,
  reuseOpId,
  submitErrorAction,
  type LocalMarks,
  type OpRef,
} from '@/components/dayMarks.ts';
import {
  DAY_TEXT_KEYS,
  REOPEN_MESSAGE,
  dayErrorMessage,
  dayRetryDelayMs,
  dayTextKeys,
  dayView,
  refetchDelayMs,
  testEnterAction,
  wallClock,
  type DayView,
} from '@/components/dayScreen.ts';
import {
  clearReflectionDraft,
  createReflectionDraftStore,
  openReflectionDraft,
  reflectionDraftAction,
  saveReflectionDraft,
  type ReflectionDraft,
} from '@/components/drafts.ts';
import { ME_TEXT, canOpenCard } from '@/components/me.ts';
import { ShortNoContext, shortNoLine } from '@/components/shortNo.ts';
import { errorMessage, pickText, textsToMap, type TextMap } from '@/components/OnboardingFlow.tsx';

const pageStyle: CSSProperties = { display: 'flex', flexDirection: 'column', gap: 16, padding: 16 };
const blockStyle: CSSProperties = { display: 'flex', flexDirection: 'column', gap: 8 };
const noticeStyle: CSSProperties = { fontWeight: 600 };
const rowStyle: CSSProperties = { display: 'flex', gap: 8 };

type LoadStatus = 'loading' | 'ready' | 'error';

// full — «Загрузка…» (монтирование, «Повторить», тестовый вход);
// refresh — «Обновить»: экран на месте, кнопка «Обновляем…»;
// silent — таймер и после отметки / отчёта: экран как был.
type LoadMode = 'full' | 'refresh' | 'silent';

interface BlockViewProps {
  block: DayBlock;
  t: (key: string) => string;
  helpOpen: boolean;
  onToggleHelp: () => void;
  mark: DayMarkValue | undefined;
  marksEnabled: boolean;
  onMark: (value: DayMarkValue) => void;
}

function BlockView({ block, t, helpOpen, onToggleHelp, mark, marksEnabled, onMark }: BlockViewProps) {
  const labels = markLabels(mark);
  return (
    <section style={blockStyle}>
      <p>
        {t(block.title_key)}
        {block.critical ? ' ⭐' : null}
      </p>
      <div style={rowStyle}>
        <button type="button" aria-pressed={mark === 'done'} disabled={!marksEnabled} onClick={() => onMark('done')}>
          {labels.done}
        </button>
        <button
          type="button"
          aria-pressed={mark === 'not_done'}
          disabled={!marksEnabled}
          onClick={() => onMark('not_done')}
        >
          {labels.notDone}
        </button>
      </div>
      <div style={rowStyle}>
        <button type="button" aria-expanded={helpOpen} onClick={onToggleHelp}>
          ❓ Как выполнить?
        </button>
      </div>
      {helpOpen ? <p>{t(block.help_key)}</p> : null}
    </section>
  );
}

export function DayPage() {
  const shortNo = shortNoLine(useContext(ShortNoContext));
  const [status, setStatus] = useState<LoadStatus>('loading');
  const [day, setDay] = useState<DayCurrent | null>(null);
  const [view, setView] = useState<DayView>('unknown');
  const [loadError, setLoadError] = useState<unknown>(null);
  const [texts, setTexts] = useState<TextMap>({});
  const [openHelp, setOpenHelp] = useState<Record<string, boolean>>({});
  const [entering, setEntering] = useState(false);
  const [notice, setNotice] = useState('');
  // Отметки — из каждого GET (сервер — источник правды) и из ответа PUT 200; на устройстве не хранятся.
  const [marks, setMarks] = useState<LocalMarks>({});
  const [pending, setPending] = useState<ReadonlySet<string>>(new Set());
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);
  // «Обновить» нажата и GET (с повторами) ещё идёт: кнопка гаснет и пишет «Обновляем…».
  const [refreshing, setRefreshing] = useState(false);
  // Текст рефлексии — в памяти и в черновике drafts.ts (miniapp-draft-1), не в консоль; GET его не трогает.
  const [reflection, setReflection] = useState('');
  // miniapp-draft-1: черновик привязан к tg_user_id (как в App.tsx) и лежит по ключу reflection.
  const [tgUserId] = useState(() => readTgUserId());
  const [draftStore] = useState(() => createReflectionDraftStore());

  const mountedRef = useRef(true);
  const requestIdRef = useRef(0);
  // Один таймер на всё: и повтор после 503, и refetchDelayMs пишут сюда; load() начинается с clearTimer().
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  // Сколько повторов GET после 503 SERVICE_UNAVAILABLE уже сделано; сбрасывают успех и новый load не-повтор.
  const retryRef = useRef(0);
  const lastViewRef = useRef<DayView | null>(null);
  const sameViewTriesRef = useRef(0);
  const requestedKeysRef = useRef<Set<string>>(new Set());
  // Ref срабатывает синхронно: двойной клик «Тестовый вход» не шлёт два POST.
  const enteringRef = useRef(false);
  // Один PUT на блок за раз; ref — синхронно, двойной клик не шлёт два запроса.
  const pendingRef = useRef<Set<string>>(new Set());
  // Двойной клик «Отправить отчёт» не шлёт два POST (DM 3.10).
  const sendingRef = useRef(false);
  // X-Client-Op-Id текущей попытки отчёта: повтор того же тела — с тем же id (D-17).
  const opRef = useRef<OpRef | null>(null);
  // view и day_started_at на момент успешной отправки: sent держится, пока GET их не сменит.
  const sentFromRef = useRef<{ view: DayView; started: string | null } | null>(null);
  // miniapp-draft-1: черновик в памяти; экран уже писал или стирал черновик; текст уже возвращён
  // за это монтирование; Promise открытия черновика (applyDraft ждёт его).
  const draftRef = useRef<ReflectionDraft | null>(null);
  const draftTouchedRef = useRef(false);
  const restoredRef = useRef(false);
  const draftLoadedRef = useRef<Promise<void>>(Promise.resolve());

  const clearTimer = () => {
    if (timerRef.current !== null) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
  };

  const loadTexts = useCallback((resp: DayCurrent) => {
    const fresh = dayTextKeys(resp).filter((k) => !requestedKeysRef.current.has(k));
    if (fresh.length === 0) return;
    for (const k of fresh) requestedKeysRef.current.add(k);
    postTextsBulk(fresh)
      .then((r) => {
        if (!mountedRef.current) return;
        const add = textsToMap(r);
        setTexts((prev) => ({ ...prev, ...add }));
      })
      .catch(() => {
        // Экран не ломаем: pickText покажет заглушку; при следующем ответе ключи запросятся снова.
        for (const k of fresh) requestedKeysRef.current.delete(k);
      });
  }, []);

  // Стереть черновик: в памяти сразу, на устройстве — не дожидаясь (ошибки глотает drafts.ts).
  const forgetDraft = useCallback(() => {
    draftRef.current = null;
    draftTouchedRef.current = true;
    void clearReflectionDraft(draftStore);
  }, [draftStore]);

  // Запомнить черновик; текст из пробелов — стереть.
  const rememberDraft = useCallback(
    (d: ReflectionDraft) => {
      if (d.text.trim() === '') {
        forgetDraft();
        return;
      }
      draftRef.current = d;
      draftTouchedRef.current = true;
      void saveReflectionDraft(draftStore, tgUserId, d, Date.now());
    },
    [draftStore, tgUserId, forgetDraft],
  );

  // После успешного GET: вернуть текст в поле, стереть черновик или оставить (reflectionDraftAction).
  const applyDraft = useCallback(
    (resp: DayCurrent, next: DayView, id: number) => {
      if (!mountedRef.current || id !== requestIdRef.current) return;
      const d = draftRef.current;
      const action = reflectionDraftAction(d, next, resp.day_started_at);
      if (action === 'clear') {
        forgetDraft();
        return;
      }
      if (action !== 'restore' || d === null) return;
      if (!reflectionRequired(resp) || restoredRef.current) return;
      restoredRef.current = true;
      setReflection((prev) => (prev === '' ? d.text : prev));
      if (d.opId !== null && opRef.current === null) {
        // Тот же ключ, что у sendReport, пока отметки не менялись: reuseOpId отдаст тот же opId.
        opRef.current = {
          opId: d.opId,
          key: JSON.stringify(reportBody(resp.blocks ?? [], marksFromDay(resp), d.text)),
        };
      }
    },
    [forgetDraft],
  );

  // Один GET. mode — см. LoadMode; isRetry — повтор после 503 SERVICE_UNAVAILABLE (счётчик не сбрасывать).
  const load = useCallback(
    (mode: LoadMode, isRetry = false) => {
      clearTimer();
      if (!isRetry) retryRef.current = 0;
      const id = ++requestIdRef.current;
      if (mode === 'full') setStatus('loading');
      setRefreshing(mode === 'refresh');
      getDayCurrent()
        .then((resp: DayCurrent) => {
          if (!mountedRef.current || id !== requestIdRef.current) return;
          retryRef.current = 0;
          setRefreshing(false);
          const next = dayView(resp);
          sameViewTriesRef.current = lastViewRef.current === next ? sameViewTriesRef.current + 1 : 0;
          lastViewRef.current = next;
          setDay(resp);
          setView(next);
          void draftLoadedRef.current.then(() => applyDraft(resp, next, id));
          setMarks(marksFromDay(resp));
          const from = sentFromRef.current;
          if (from && (from.view !== next || from.started !== (resp.day_started_at ?? null))) {
            sentFromRef.current = null;
            setSent(false);
          }
          setLoadError(null);
          setStatus('ready');
          if (next !== 'unknown') loadTexts(resp);
          const delay = refetchDelayMs(resp, Date.now(), sameViewTriesRef.current);
          if (delay !== null) timerRef.current = setTimeout(() => load('silent'), delay);
        })
        .catch((err: unknown) => {
          if (!mountedRef.current || id !== requestIdRef.current) return;
          const retryDelay = dayRetryDelayMs(err, retryRef.current);
          if (retryDelay !== null) {
            // Между попытками экран прежний: full — «Загрузка…», refresh — «Обновляем…», silent — как был.
            retryRef.current += 1;
            timerRef.current = setTimeout(() => load(mode, true), retryDelay);
            return;
          }
          retryRef.current = 0;
          setRefreshing(false);
          setLoadError(err);
          setStatus('error');
        });
    },
    [loadTexts, applyDraft],
  );

  useEffect(() => {
    mountedRef.current = true;
    // miniapp-draft-1: черновик открывается до первого GET; запись экрана до ответа хранилища важнее.
    draftLoadedRef.current = openReflectionDraft(draftStore, tgUserId, Date.now()).then((d) => {
      if (!draftTouchedRef.current) draftRef.current = d;
    });
    load('full');
    return () => {
      mountedRef.current = false;
      clearTimer();
    };
  }, [load, draftStore, tgUserId]);

  // «Повторить» на экране ошибки и в view 'unknown' — с «Загрузка…», как раньше.
  const retryLoad = () => {
    setNotice('');
    load('full');
  };

  // «Обновить» — экран остаётся на месте, кнопка гаснет и пишет «Обновляем…».
  const refresh = () => {
    if (refreshing) return;
    setNotice('');
    load('refresh');
  };

  const testEnter = () => {
    if (enteringRef.current) return;
    enteringRef.current = true;
    setEntering(true);
    setNotice('');
    const finish = () => {
      enteringRef.current = false;
      if (mountedRef.current) setEntering(false);
    };
    const attempt = (retried: boolean) => {
      postDayTestEnter()
        .then(() => {
          finish();
          if (mountedRef.current) load('full');
        })
        .catch((err: unknown) => {
          if (!mountedRef.current) return;
          const action = testEnterAction(err);
          if (action === 'retry_1s' && !retried) {
            setTimeout(() => {
              if (mountedRef.current) attempt(true);
            }, 1000);
            return;
          }
          finish();
          if (action === 'refetch') load('full');
          else if (action === 'reopen') setNotice(REOPEN_MESSAGE);
          else setNotice(errorMessage(err));
        });
    };
    attempt(false);
  };

  const markPress = (blockId: string, value: DayMarkValue) => {
    if (!canPressMark(view, day, { sending: sendingRef.current, sent })) return;
    if (marks[blockId] === value || pendingRef.current.has(blockId)) return;
    pendingRef.current.add(blockId);
    setPending(new Set(pendingRef.current));
    setNotice('');
    putDayMark({ block_id: blockId, value })
      .then((r) => {
        if (!mountedRef.current) return;
        setMarks((m) => ({ ...m, [r.block_id]: r.value }));
      })
      .catch((err: unknown) => {
        if (!mountedRef.current) return;
        // Отметка остаётся прежней: ложного успеха нет (DM 3.11).
        setNotice(actionMessage(err, 'mark'));
        if (markErrorAction(err) === 'refetch') load('silent');
      })
      .finally(() => {
        pendingRef.current.delete(blockId);
        if (mountedRef.current) setPending(new Set(pendingRef.current));
      });
  };

  // Поле рефлексии: текст в состояние и в черновик (opId null — смена текста даёт новое тело).
  const changeReflection = (v: string) => {
    setReflection(v);
    const started = day?.day_started_at;
    if (typeof started === 'string') rememberDraft({ text: v, opId: null, day: started });
  };

  const sendReport = () => {
    if (sendingRef.current || pendingRef.current.size > 0) return;
    if (!canSendReport(view, day, { sending: false, sent }, marks, reflection)) return;
    const blockList = day?.blocks ?? [];
    sendingRef.current = true;
    setSending(true);
    setNotice('');
    // Рефлексия — только в день рефлексии; другой текст даст другое тело и новый opId (reuseOpId, D-17).
    const body = reportBody(blockList, marks, reflectionRequired(day) ? reflection : undefined);
    const op = reuseOpId(opRef.current, body, newClientOpId);
    opRef.current = op;
    // miniapp-draft-1: черновик с opId этой попытки; запись не ждём.
    const started = day?.day_started_at;
    if (reflectionRequired(day) && typeof started === 'string') {
      rememberDraft({ text: reflection, opId: op.opId, day: started });
    }
    const sentFrom = { view, started: day?.day_started_at ?? null };
    postDayReport(body, op.opId)
      .then(() => {
        // Только после 200: кнопка остаётся погашенной, вердикт не показываем.
        opRef.current = null;
        forgetDraft();
        if (!mountedRef.current) return;
        sentFromRef.current = sentFrom;
        setSent(true);
        setReflection('');
        load('silent');
      })
      .catch((err: unknown) => {
        const action = submitErrorAction(err);
        // miniapp-draft-1: до проверки mountedRef — черновик живёт дольше экрана.
        if (action === 'new_op_refetch') {
          // Повтор позже часа: следующий GET решит — submitted → clear (Ш-32), иначе текст ждёт.
          const cur = draftRef.current;
          if (cur !== null) rememberDraft({ ...cur, opId: null });
        } else if (err instanceof ApiError && err.status === 409 && err.code === 'DAY_ALREADY_SUBMITTED') {
          forgetDraft();
        }
        if (!mountedRef.current) return;
        setNotice(actionMessage(err, 'report'));
        if (action === 'new_op_refetch') {
          opRef.current = null;
          load('silent');
        } else if (action === 'refetch') {
          load('silent');
        }
        // 'retry' — кнопка снова активна, повтор уйдёт с тем же opId.
      })
      .finally(() => {
        sendingRef.current = false;
        if (mountedRef.current) setSending(false);
      });
  };

  const t = (key: string) => pickText(texts, key);

  if (status === 'loading') {
    return (
      <div className="page" style={pageStyle}>
        <p>Загрузка…</p>
      </div>
    );
  }

  if (status === 'error') {
    return (
      <div className="page" style={pageStyle}>
        <p>{dayErrorMessage(loadError)}</p>
        <button type="button" onClick={retryLoad}>
          Повторить
        </button>
      </div>
    );
  }

  if (view === 'unknown') {
    return (
      <div className="page" style={pageStyle}>
        <p>Что-то пошло не так.</p>
        <button type="button" onClick={retryLoad}>
          Повторить
        </button>
      </div>
    );
  }

  const activeFromLine = () => {
    const wc = wallClock(day?.active_from);
    return (
      <p>
        {t(DAY_TEXT_KEYS.activeFromHint)}
        {wc ? ` ${wc.date} в ${wc.time}` : null}
      </p>
    );
  };

  // В not_active кнопки видны, но disabled (DM 3.1); в closed, queued и submitted блоков с кнопками нет.
  const marksAllowed = canPressMark(view, day, { sending, sent });
  const blocks = () =>
    (day?.blocks ?? []).map((block) => (
      <BlockView
        key={block.block_id}
        block={block}
        t={t}
        helpOpen={openHelp[block.block_id] === true}
        onToggleHelp={() => setOpenHelp((s) => ({ ...s, [block.block_id]: !s[block.block_id] }))}
        mark={marks[block.block_id]}
        marksEnabled={marksAllowed && !pending.has(block.block_id)}
        onMark={(value) => markPress(block.block_id, value)}
      />
    ));

  // Поле рефлексии: только view open и reflection_required из GET; disabled — как кнопки отметок.
  const reflectionField = () =>
    view === 'open' && reflectionRequired(day) ? (
      <label style={blockStyle}>
        <span>{REFLECTION_LABEL}</span>
        <textarea
          value={reflection}
          rows={4}
          maxLength={REFLECTION_MAX}
          disabled={!marksAllowed}
          onChange={(e) => changeReflection(e.target.value)}
        />
      </label>
    ) : null;

  const reportRow = () => (
    <div style={rowStyle}>
      <button
        type="button"
        disabled={!canSendReport(view, day, { sending, sent }, marks, reflection) || pending.size > 0}
        onClick={sendReport}
      >
        {sending ? 'Отправляем…' : 'Отправить отчёт'}
      </button>
    </div>
  );

  let body;
  switch (view) {
    case 'test_entry':
      body = (
        <>
          <p>День ещё не начат.</p>
          <button type="button" disabled={entering} onClick={testEnter}>
            {entering ? 'Отправляем…' : 'Тестовый вход'}
          </button>
        </>
      );
      break;
    case 'not_started':
      body = <p>День ещё не начат.</p>;
      break;
    case 'entering':
      body = <p>Готовим день…</p>;
      break;
    case 'not_active':
      body = (
        <>
          {blocks()}
          {reportRow()}
          {activeFromLine()}
        </>
      );
      break;
    case 'open':
      body = (
        <>
          {blocks()}
          {reflectionField()}
          {reportRow()}
        </>
      );
      break;
    case 'submitted':
      body = <p>{t(DAY_TEXT_KEYS.queueWait)}</p>;
      break;
    case 'queued':
      body = (
        <>
          <p>{t(DAY_TEXT_KEYS.queueWait)}</p>
          {activeFromLine()}
        </>
      );
      break;
    case 'closed':
      body = <p>{t(DAY_TEXT_KEYS.closedHint)}</p>;
      break;
  }

  return (
    <div className="page" style={pageStyle}>
      {shortNo !== null ? <p>{shortNo}</p> : null}
      {body}
      {notice ? <p role="alert" style={noticeStyle}>{notice}</p> : null}
      <button type="button" disabled={refreshing} onClick={refresh}>
        {refreshing ? 'Обновляем…' : 'Обновить'}
      </button>
      {canOpenCard(reflection, sending) ? <Link to="/me">{ME_TEXT.cardTitle}</Link> : null}
    </div>
  );
}
