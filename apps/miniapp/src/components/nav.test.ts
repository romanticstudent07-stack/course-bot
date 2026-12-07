// apps/miniapp/src/components/nav.test.ts — vitest, environment node, без DOM (t5n-1a §9).
// JSX здесь запрещён (файл .ts): рендер через createElement + renderToStaticMarkup.
import { readFileSync } from 'node:fs';

import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

import { HomeView } from '../pages/HomePage/HomePage.tsx';
import { HOME_TEXT, MENU_ITEMS } from './nav.ts';

function source(path: string): string {
  return readFileSync(new URL(path, import.meta.url), 'utf8');
}

describe('MENU_ITEMS', () => {
  it('ровно 5 пунктов в заданном порядке, пути не повторяются', () => {
    expect(MENU_ITEMS.length).toBe(5);
    expect(MENU_ITEMS.map((i) => i.id)).toEqual(['card', 'change-map', 'consents', 'pause', 'help']);
    expect(new Set(MENU_ITEMS.map((i) => i.to)).size).toBe(5);
  });

  it('каждый путь есть в routes.tsx (кроме /help — он в App.tsx)', () => {
    const routesText = source('../navigation/routes.tsx');
    const appText = source('./App.tsx');
    for (const item of MENU_ITEMS) {
      if (item.to === '/help') {
        expect(appText).toContain('path="/help"');
      } else {
        expect(routesText, item.to).toContain(`path: '${item.to}'`);
      }
    }
  });
});

describe('routes.tsx', () => {
  it("есть path: '/home' и path: '/menu'", () => {
    const routesText = source('../navigation/routes.tsx');
    expect(routesText).toContain("path: '/home'");
    expect(routesText).toContain("path: '/menu'");
  });
});

describe('HomeView', () => {
  it('в разметке есть заголовок и текст-заглушка', () => {
    const html = renderToStaticMarkup(createElement(HomeView));
    expect(html).toContain(HOME_TEXT.title);
    expect(html).toContain(HOME_TEXT.body);
  });
});

describe('исходники: нет данных участника', () => {
  it('HomePage.tsx не содержит api/client', () => {
    expect(source('../pages/HomePage/HomePage.tsx')).not.toContain('api/client');
  });

  it('MenuPage.tsx: только GET /pause (getPause), без POST', () => {
    const text = source('../pages/MenuPage/MenuPage.tsx');
    expect(text).toContain('getPause');
    expect(text).not.toContain('postPause');
  });
});
