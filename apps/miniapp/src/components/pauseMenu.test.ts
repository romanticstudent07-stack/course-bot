// apps/miniapp/src/components/pauseMenu.test.ts — vitest, environment node, без DOM (t5n-1f-a §9).
// JSX здесь запрещён (файл .ts): рендер через createElement + renderToStaticMarkup, Link — внутри MemoryRouter.
import { readFileSync } from 'node:fs';

import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';

import type { PauseStatus } from '../api/client.ts';
import { MenuView } from '../pages/MenuPage/MenuPage.tsx';
import { MENU_ITEMS } from './nav.ts';
import { HIDDEN_REFUSALS, isPauseHidden } from './pauseMenu.ts';

type OpenPause = NonNullable<PauseStatus['pause']>;

// isPauseHidden смотрит только на pause === null; содержимое открытой паузы ему не важно.
const openPause = { status: 'active' } as unknown as OpenPause;

function source(path: string): string {
  return readFileSync(new URL(path, import.meta.url), 'utf8');
}

function renderMenu(props?: { showPause?: boolean }): string {
  const view = props === undefined ? createElement(MenuView) : createElement(MenuView, props);
  return renderToStaticMarkup(createElement(MemoryRouter, null, view));
}

function countLinks(html: string): number {
  return (html.match(/<a /g) ?? []).length;
}

describe('HIDDEN_REFUSALS', () => {
  it("равен ['block_lives', 'state']", () => {
    expect(HIDDEN_REFUSALS).toEqual(['block_lives', 'state']);
  });
});

describe('isPauseHidden', () => {
  it('pause null: block_lives и state скрывают пункт', () => {
    expect(isPauseHidden({ pause: null, refusal: 'block_lives' })).toBe(true);
    expect(isPauseHidden({ pause: null, refusal: 'state' })).toBe(true);
  });

  it('прочие исходы пункт показывают', () => {
    const shown = [null, 'gap_24h', 'stage_taken', 'no_budget', 'not_approved', 'something_new'];
    for (const refusal of shown) {
      expect(isPauseHidden({ pause: null, refusal }), String(refusal)).toBe(false);
    }
    expect(isPauseHidden({ pause: openPause, refusal: 'already_open' })).toBe(false);
  });

  it('pause не null и refusal state → false (скрываем только без открытой строки)', () => {
    expect(isPauseHidden({ pause: openPause, refusal: 'state' })).toBe(false);
  });
});

describe('MenuView', () => {
  const others = ['Моя карточка', 'Карта изменений', 'Мои согласия', 'Помощь'];

  it('без пропсов и с showPause false: «Пауза» нет, прочие 4 пункта есть', () => {
    for (const html of [renderMenu(), renderMenu({ showPause: false })]) {
      expect(html).not.toContain('Пауза');
      for (const label of others) {
        expect(html, label).toContain(label);
      }
      expect(countLinks(html)).toBe(4);
    }
  });

  it('showPause true: «Пауза» есть, ссылок 5, порядок как в MENU_ITEMS', () => {
    const html = renderMenu({ showPause: true });
    expect(html).toContain('Пауза');
    expect(countLinks(html)).toBe(5);
    const positions = MENU_ITEMS.map((item) => html.indexOf(`>${item.label}<`));
    for (const pos of positions) {
      expect(pos).toBeGreaterThanOrEqual(0);
    }
    expect([...positions].sort((a, b) => a - b)).toEqual(positions);
  });
});

describe('исходник MenuPage.tsx', () => {
  it('один вызов GET /pause, AbortController, isPauseHidden; без таймеров и POST', () => {
    const text = source('../pages/MenuPage/MenuPage.tsx');
    expect(text.split('getPause(').length - 1).toBe(1);
    expect(text).toContain('AbortController');
    expect(text).toContain('isPauseHidden');
    expect(text).not.toContain('setInterval');
    expect(text).not.toContain('setTimeout');
    expect(text).not.toContain('postPause');
  });
});
