// apps/miniapp/src/components/TabBar.tsx — нижняя панель «Главная / Задания / Меню» (t5n-1b; R-2026-11-26 §3).
// Только навигация: без запросов к API, initData и хранилищ; иконки — inline SVG.
// Фаза app — TabBar() с роутером; вне фазы app — TabBarView из App.tsx (t5n-1c).
import { useEffect, useState, type CSSProperties } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';

export type Tab = 'home' | 'tasks' | 'menu';
export const TAB_ORDER: readonly Tab[] = ['home', 'tasks', 'menu'];
export const TAB_PATHS: Record<Tab, string> = { home: '/home', tasks: '/day', menu: '/menu' };
export const TAB_LABELS: Record<Tab, string> = { home: 'Главная', tasks: 'Задания', menu: 'Меню' };
export const TAB_BAR_SPACE = 96;
export const TAB_BAR_BG = '#1c1c1e';
export const TAB_PILL_BG = '#3a3a3c';

const ACCENT = 'var(--tg-theme-accent-text-color, var(--tg-theme-button-color, #2ea6ff))';
const HINT = 'var(--tg-theme-hint-color, #8e8e93)';

/** Вкладка по пути: /home, /day, /menu — по пути; на остальных путях — последняя, по умолчанию «Главная». */
export function tabForPath(path: string, last: Tab | null): Tab {
  if (path === TAB_PATHS.home) return 'home';
  if (path === TAB_PATHS.tasks) return 'tasks';
  if (path === TAB_PATHS.menu) return 'menu';
  return last ?? 'home';
}

const navStyle: CSSProperties = {
  position: 'fixed',
  left: 12,
  right: 12,
  bottom: 12,
  zIndex: 10,
  display: 'flex',
  justifyContent: 'space-around',
  padding: 6,
  borderRadius: 24,
  background: TAB_BAR_BG,
};

function buttonStyle(active: boolean, disabled: boolean): CSSProperties {
  return {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: 2,
    border: 'none',
    borderRadius: 18,
    padding: '6px 14px',
    fontSize: 12,
    background: active ? TAB_PILL_BG : 'transparent',
    color: active ? ACCENT : HINT,
    opacity: disabled ? 0.4 : 1,
  };
}

function TabIcon({ tab }: { tab: Tab }) {
  return (
    <svg
      width={24}
      height={24}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {tab === 'home' && <path d="M3 11l9-8 9 8v10a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/>}
      {tab === 'tasks' && (
        <>
          <rect x={3} y={3} width={18} height={18} rx={3}/>
          <path d="M8 12l3 3 5-6"/>
        </>
      )}
      {tab === 'menu' && <path d="M4 6h16M4 12h16M4 18h16"/>}
    </svg>
  );
}

interface TabBarViewProps {
  active: Tab | null;
  onSelect: (tab: Tab) => void;
  disabledTabs?: readonly Tab[];
}

/** Вид панели без хуков. */
export function TabBarView({ active, onSelect, disabledTabs = [] }: TabBarViewProps) {
  return (
    <nav style={navStyle}>
      {TAB_ORDER.map((tab) => {
        const isActive = tab === active;
        const isDisabled = disabledTabs.includes(tab);
        return (
          <button
            key={tab}
            type="button"
            aria-current={isActive ? 'page' : undefined}
            disabled={isDisabled}
            style={buttonStyle(isActive, isDisabled)}
            onClick={() => onSelect(tab)}
          >
            <TabIcon tab={tab}/>
            <span>{TAB_LABELS[tab]}</span>
          </button>
        );
      })}
    </nav>
  );
}

export function TabBar() {
  const location = useLocation();
  const navigate = useNavigate();
  const [last, setLast] = useState<Tab | null>(null);
  const active = tabForPath(location.pathname, last);

  useEffect(() => {
    if (active !== last) setLast(active);
  }, [active, last]);

  return <TabBarView active={active} onSelect={(tab) => navigate(TAB_PATHS[tab])}/>;
}
