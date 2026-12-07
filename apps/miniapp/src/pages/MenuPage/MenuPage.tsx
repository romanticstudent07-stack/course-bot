// apps/miniapp/src/pages/MenuPage/MenuPage.tsx — «Меню» /menu (t5n-1a, t5n-1f-a; R-2026-11-26 §1, §3–§4).
// «Пауза» показывается по GET /pause (t5n-1f-a): один запрос при монтировании, без автоповтора;
// пока идёт загрузка и при ошибке пункт скрыт. Без initData и хранилищ.
import { useEffect, useState, type CSSProperties } from 'react';
import { Link } from 'react-router-dom';

import { getPause } from '../../api/client.ts';
import { MENU_ITEMS, MENU_TITLE } from '../../components/nav.ts';
import { isPauseHidden, PAUSE_MENU_ITEM_ID } from '../../components/pauseMenu.ts';

const pageStyle: CSSProperties = { display: 'flex', flexDirection: 'column', gap: 16, padding: 16 };

export interface MenuViewProps {
  showPause?: boolean;
}

/** Вид «Меню»: заголовок и ссылки по порядку MENU_ITEMS; «Пауза» — только при showPause. */
export function MenuView({ showPause = false }: MenuViewProps) {
  return (
    <>
      <h1>{MENU_TITLE}</h1>
      {MENU_ITEMS.filter((item) => showPause || item.id !== PAUSE_MENU_ITEM_ID).map((item) => (
        <Link key={item.id} to={item.to}>
          {item.label}
        </Link>
      ))}
    </>
  );
}

export function MenuPage() {
  const [showPause, setShowPause] = useState(false);

  useEffect(() => {
    const ac = new AbortController();
    getPause(ac.signal)
      .then((s) => {
        if (!ac.signal.aborted) {
          setShowPause(!isPauseHidden(s));
        }
      })
      .catch(() => {
        if (!ac.signal.aborted) {
          setShowPause(false);
        }
      });
    return () => ac.abort();
  }, []);

  return (
    <div className="page" style={pageStyle}>
      <MenuView showPause={showPause}/>
    </div>
  );
}
