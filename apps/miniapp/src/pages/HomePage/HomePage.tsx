// apps/miniapp/src/pages/HomePage/HomePage.tsx — «Главная» /home (t5n-1a; R-2026-11-26 §3).
// Заглушка о проекте: без запросов к API, initData и хранилищ, без данных участника.
import type { CSSProperties } from 'react';

import { HOME_TEXT } from '../../components/nav.ts';

const pageStyle: CSSProperties = { display: 'flex', flexDirection: 'column', gap: 16, padding: 16 };

/** Вид «Главной» без хуков. */
export function HomeView() {
  return (
    <>
      <h1>{HOME_TEXT.title}</h1>
      <p>{HOME_TEXT.body}</p>
    </>
  );
}

export function HomePage() {
  return (
    <div className="page" style={pageStyle}>
      <HomeView/>
    </div>
  );
}
