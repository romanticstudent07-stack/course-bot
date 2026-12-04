// apps/miniapp/src/pages/MenuPage/MenuPage.tsx — «Меню» /menu (t5n-1a; R-2026-11-26 §3–§4).
// Пять пунктов со ссылками на существующие маршруты; «Пауза» показывается всегда.
// Без запросов к API, initData и хранилищ.
import type { CSSProperties } from 'react';
import { Link } from 'react-router-dom';

import { MENU_ITEMS, MENU_TITLE } from '../../components/nav.ts';

const pageStyle: CSSProperties = { display: 'flex', flexDirection: 'column', gap: 16, padding: 16 };

/** Вид «Меню»: заголовок и ссылки по порядку MENU_ITEMS. */
export function MenuView() {
  return (
    <>
      <h1>{MENU_TITLE}</h1>
      {MENU_ITEMS.map((item) => (
        <Link key={item.id} to={item.to}>
          {item.label}
        </Link>
      ))}
    </>
  );
}

export function MenuPage() {
  return (
    <div className="page" style={pageStyle}>
      <MenuView/>
    </div>
  );
}
