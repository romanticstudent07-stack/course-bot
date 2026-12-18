// apps/miniapp/src/components/App.tsx
// HashRouter (как в шаблоне): не требует серверного роутинга и не конфликтует
// с путём /miniapp/, занятым мониторингом на IRONCLAD (SERVER-IRONCLAD.md).
//
// Фазы (block_all_ui_until_checked; returning-2):
//   checking    — первая фаза: заставка (t5n-1e, max(5 с, GET status) при первой попытке; аватар и first_name из initData — только показ) и один GET /miniapp/v1/onboarding/status;
//                 больше ничего не показывается и не монтируется; returning → сразу routeByDraft
//                 (экрана номера нет, решение Автора 04.12): незаконченный черновик моложе 24 ч → later;
//                 иначе GET /onboarding/form: нет → later с оферты; отправлена → GET /checkup/status:
//                 пройден → app, нет → later с шага checkup; ошибка любого GET → start-error
//                 (miniapp-i3-1a/1b §7.4: день недоступен без пройденного онбординга, 04 §4.7);
//   start-error — status не получен (401 / 429 / 503 / сеть / прочее): текст и «Повторить»
//                 → снова checking. Ошибка status НИКОГДА не ведёт ни в онбординг, ни к номеру;
//   no-access   — status no_access или 403 ACCESS_NOT_GRANTED из first-launch (Р-2): текст
//                 «доступ не открыт» и «Проверить ещё раз» → снова checking (один GET status);
//                 OnboardingFlow не монтируется, номера нет, черновик не открывается;
//   onboarding  — new / reconsent / непонятный ответ: OnboardingFlow до pid (1e-1b);
//                 после него: new → later, reconsent → то же правило, что после returning (routeByDraft);
//   later       — LaterSteps после pid (1e-2, miniapp-i3-1a): offer → form → checkup → rules;
//                 анкета (form) — на сервере; черновик — drafts.ts, только шаг, привязан к tg_user_id;
//                 экран restart анкеты → retry (снова checking);
//   app         — роутер: /home при запуске, /day после онбординга (t5n-1b); TabBar внизу;
//                 «Помощь» — из «Меню».
// miniapp-i3-2: маршруты фазы app — список в navigation/routes.tsx; логика фаз не менялась
// miniapp-sup-1 (Р-19), t5n-1c: панель во всех фазах (вне app — TabBarView, вид home/step/menu/help);
//   «Помощь» — из «Меню» в later и app; номер — в «Моей карточке» и на экране дня (ShortNoContext,
//   только память). later: SupportScreen рядом со скрытым, но смонтированным LaterSteps (ответы
//   экрана в памяти не теряются, Р-16, Р-18); app: маршрут /help в этом файле (routes.tsx не трогаем).
//   Черновик вопроса — drafts.ts (createSupportDraftStore), отдельно от черновика шага.
// miniapp-pause-c3a: гейт пауз (pauseStartupGate) — один раз при монтировании, параллельно с checking;
//   routeByDraft и переход в later ждут его; в фазе app при открытом гейте работает очередь пауз (pauseRuntime.ts).
// OnboardingFlow монтируется ТОЛЬКО в фазе onboarding (он шлёт /texts/bulk при монтировании).
// «Пускать ли» решает сервер: клиент не смотрит ни initDataUnsafe, ни черновик, ни время.
// short_no, status и reasons на устройстве не хранятся — только в памяти до закрытия.
import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react';
import { initData } from '@telegram-apps/sdk-react';
import { HashRouter, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom';

import { getCheckupStatus, getForm, getOnboardingStatus, readTgUserId } from '@/api/client.ts';
import {
  createDraftStore,
  createSupportDraftStore,
  openDraft,
  type LaterStep,
  type SupportDraftStore,
} from '@/components/drafts.ts';
import { LaterSteps } from '@/components/LaterSteps.tsx';
import { MENU_ITEMS, MENU_TITLE } from '@/components/nav.ts';
import { OnboardingFlow } from '@/components/OnboardingFlow.tsx';
import { createPauseQueue, pauseStartupGate } from '@/components/pauseQueue.ts';
import { createPauseQueueStore } from '@/components/pauseQueueStore.ts';
import { PauseRuntimeContext, createPauseRuntime, runPauseGate } from '@/components/pauseRuntime.ts';
import { buildPauseQueueDeps, pauseOwnerId } from '@/components/pauseSend.ts';
import { ShortNoContext } from '@/components/shortNo.ts';
import {
  NO_ACCESS_BUTTON,
  NO_ACCESS_TEXT,
  afterNumber,
  disabledTabsFor,
  entryView,
  isAccessNotGranted,
  isReconsent,
  returningShortNo,
  startErrorMessage,
  startPhase,
  tabForView,
  type NavView,
  type Phase,
} from '@/components/startup.ts';
import { Splash, SPLASH_MIN_MS, holdAtLeast } from '@/components/Splash.tsx';
import { SupportScreen } from '@/components/SupportScreen.tsx';
import { TabBar, TabBarView, TAB_BAR_SPACE } from '@/components/TabBar.tsx';
import { routes } from '@/navigation/routes.tsx';
import { HomeView } from '@/pages/HomePage/HomePage.tsx';

const pageStyle: CSSProperties = { display: 'flex', flexDirection: 'column', gap: 16, padding: 16 };

/** Имя и аватар для заставки: только показ, не хранятся, не логируются, на сервер не уходят. */
function readSplashUser(): { firstName: string; photoUrl: string | null } {
  try {
    const u = initData.user();
    return { firstName: u?.first_name ?? '', photoUrl: u?.photo_url ?? null };
  } catch {
    return { firstName: '', photoUrl: null };
  }
}

interface HelpRouteProps {
  tgUserId: number | null;
  store: SupportDraftStore;
  onRestart: () => void;
}

/** Фаза app, маршрут /help: «Назад» — на прошлый экран; открыли сразу /help — на /menu. */
function HelpRoute({ tgUserId, store, onRestart }: HelpRouteProps) {
  const location = useLocation();
  const navigate = useNavigate();
  return (
    <SupportScreen
      tgUserId={tgUserId}
      store={store}
      onRestart={onRestart}
      onBack={() => {
        if (location.key === 'default') navigate('/menu', { replace: true });
        else navigate(-1);
      }}
    />
  );
}

export function App() {
  const [phase, setPhase] = useState<Phase>('checking');
  const [view, setView] = useState<NavView>('step');
  const [attempt, setAttempt] = useState(0);
  const [shortNo, setShortNo] = useState('');
  const [startError, setStartError] = useState<unknown>(null);
  const [reconsent, setReconsent] = useState(false);
  const [initialStep, setInitialStep] = useState<LaterStep>('offer');
  const [startPath, setStartPath] = useState<'/home' | '/day'>('/home');
  const routingRef = useRef(false);
  const phaseRef = useRef<Phase>('checking');
  const [tgUserId] = useState(() => readTgUserId());
  const [draftStore] = useState(() => createDraftStore());
  const [supportStore] = useState(() => createSupportDraftStore());
  const [pauseStore] = useState(() => createPauseQueueStore());
  const [runtime] = useState(() =>
    createPauseRuntime({
      makeQueue: (onOutcome) => createPauseQueue(buildPauseQueueDeps({ store: pauseStore, onOutcome })),
      sendClosed: () => pauseStore.sendClosed(),
    }),
  );
  // Начальное значение не используется: routeByDraft и onComplete вызываются только после checking.
  const gateRef = useRef<Promise<boolean>>(Promise.resolve(false));
  const [gateOpen, setGateOpen] = useState(false);

  // Смена фазы: вид выбирает entryView по прошлой и новой фазе (t5n-1c).
  const goPhase = (next: Phase) => {
    setView(entryView(phaseRef.current, next));
    phaseRef.current = next;
    setPhase(next);
  };

  // Сразу после ответа returning (и после reconsent): незаконченный черновик → шаги онбординга.
  // Черновика нет, finished или ошибка хранилища → GET /onboarding/form: нет → с оферты;
  // отправлена → GET /checkup/status: пройден → курс, нет → с шага checkup.
  // Ошибка любого GET → start-error; «Повторить» → checking.
  // Сначала ждём гейт пауз: его wipeAll удаляет и БД черновиков course-bot.
  const routeByDraft = () => {
    if (routingRef.current) return;
    routingRef.current = true;
    Promise.resolve()
      .then(() => gateRef.current)
      .then(() => openDraft(draftStore, tgUserId, Date.now()))
      .catch(() => null)
      .then(async (draft) => {
        if (draft !== null && draft.step !== 'finished') {
          // Незаконченный черновик важнее initialStep (он восстановится в LaterSteps).
          setInitialStep('offer');
          goPhase('later');
          return;
        }
        const form = await getForm();
        // GET checkup/status — только когда анкета отправлена.
        const checkupCompleted = form.submitted ? (await getCheckupStatus()).completed : false;
        const next = afterNumber(draft, form.submitted, checkupCompleted);
        setInitialStep(next === 'checkup' ? 'checkup' : 'offer');
        goPhase(next === 'checkup' ? 'later' : next);
      })
      .catch((err: unknown) => {
        routingRef.current = false;
        setStartError(err);
        goPhase('start-error');
      });
  };

  // Гейт пауз — один раз при монтировании, параллельно с GET status; «Повторить» его не запускает.
  // Отказ гейта не ведёт в start-error: просто нет отправки.
  useEffect(() => {
    let cancelled = false;
    const gate = runPauseGate(pauseStartupGate, pauseStore, pauseOwnerId());
    gateRef.current = gate;
    void gate.then((open) => {
      if (!cancelled) setGateOpen(open);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  // Очередь пауз — только в фазе app и только при открытом гейте.
  useEffect(() => {
    if (phase !== 'app' || !gateOpen) return undefined;
    runtime.start();
    return () => {
      runtime.stop();
    };
  }, [phase, gateOpen]);

  // Один запрос status на попытку (при монтировании и после «Повторить»).
  useEffect(() => {
    let cancelled = false;
    const status = getOnboardingStatus();
    // Первая попытка: заставка не короче SPLASH_MIN_MS; после «Повторить» — до ответа, без паузы.
    const held = attempt === 0 ? holdAtLeast(status, SPLASH_MIN_MS) : status;
    held
      .then((resp: unknown) => {
        if (cancelled) return;
        const no = returningShortNo(resp);
        if (startPhase(resp) === 'number' && no !== null) {
          setShortNo(no);
          routeByDraft();
          return;
        }
        if (startPhase(resp) === 'no-access') {
          goPhase('no-access');
          return;
        }
        setReconsent(isReconsent(resp));
        goPhase('onboarding');
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setStartError(err);
        goPhase('start-error');
      });
    return () => {
      cancelled = true;
    };
  }, [attempt]);

  // shortNo не сбрасываем: его перепишет следующий status.
  const retry = () => {
    routingRef.current = false;
    setStartError(null);
    setStartPath('/home');
    goPhase('checking');
    setAttempt((n) => n + 1);
  };

  // Оболочка всех фаз, кроме app: тело фазы (скрыто, но смонтировано при другом виде), «Главная»,
  // «Меню» и «Помощь» (только в later) и панель внизу.
  const shell = (body: ReactNode) => (
    <>
      <div style={{ paddingBottom: TAB_BAR_SPACE }}>
        <div hidden={view !== 'step'}>{body}</div>
        {view === 'home' ? (
          <div className="page" style={pageStyle}>
            <HomeView/>
            <button type="button" onClick={() => setView('step')}>
              Продолжить
            </button>
          </div>
        ) : null}
        {view === 'menu' && phase === 'later' ? (
          <div className="page" style={pageStyle}>
            <h1>{MENU_TITLE}</h1>
            {MENU_ITEMS.filter((item) => item.id === 'help').map((item) => (
              <button key={item.id} type="button" onClick={() => setView('help')}>
                {item.label}
              </button>
            ))}
          </div>
        ) : null}
        {view === 'help' && phase === 'later' ? (
          <SupportScreen
            tgUserId={tgUserId}
            store={supportStore}
            onBack={() => setView('menu')}
            onRestart={retry}
          />
        ) : null}
      </div>
      <TabBarView
        active={tabForView(view)}
        disabledTabs={disabledTabsFor(phase)}
        onSelect={(tab) => {
          if (tab === 'home') setView('home');
          else if (tab === 'menu') setView('menu');
        }}
      />
    </>
  );

  if (phase === 'checking') {
    return shell(
      <Splash {...readSplashUser()}/>,
    );
  }

  if (phase === 'start-error') {
    return shell(
      <div className="page" style={pageStyle}>
        <p>{startErrorMessage(startError)}</p>
        <button type="button" onClick={retry}>
          Повторить
        </button>
      </div>,
    );
  }

  if (phase === 'no-access') {
    return shell(
      <div className="page" style={pageStyle}>
        <p>{NO_ACCESS_TEXT}</p>
        <button type="button" onClick={retry}>
          {NO_ACCESS_BUTTON}
        </button>
      </div>,
    );
  }

  if (phase === 'onboarding') {
    return shell(
      <OnboardingFlow
        onComplete={(no) => {
          if (no.trim() !== '') setShortNo(no);
          if (reconsent) routeByDraft();
          else void gateRef.current.then(() => goPhase('later'));
        }}
        onSubmitError={(err) => {
          if (!isAccessNotGranted(err)) return false;
          goPhase('no-access');
          return true;
        }}
      />,
    );
  }

  if (phase === 'later') {
    // LaterSteps всегда в одном месте дерева: при «Главной», «Меню» и «Помощи» он скрыт, но не размонтирован.
    return shell(
      <LaterSteps
        tgUserId={tgUserId}
        store={draftStore}
        initialStep={initialStep}
        onFinish={() => {
          setStartPath('/day');
          goPhase('app');
        }}
        onRestart={retry}
      />,
    );
  }

  return (
    <PauseRuntimeContext.Provider value={runtime}>
      <ShortNoContext.Provider value={shortNo === '' ? null : shortNo}>
        <HashRouter>
          <div style={{ paddingBottom: TAB_BAR_SPACE }}>
            <Routes>
              {routes.map((route) => <Route key={route.path} {...route}/>)}
              <Route path="/help" element={<HelpRoute tgUserId={tgUserId} store={supportStore} onRestart={retry}/>}/>
              <Route path="*" element={<Navigate to={startPath} replace/>}/>
            </Routes>
          </div>
          <TabBar/>
        </HashRouter>
      </ShortNoContext.Provider>
    </PauseRuntimeContext.Provider>
  );
}
