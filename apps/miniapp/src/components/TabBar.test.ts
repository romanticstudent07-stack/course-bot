// apps/miniapp/src/components/TabBar.test.ts — vitest, environment node, без DOM (t5n-1b §9).
// JSX здесь запрещён (файл .ts): рендер через createElement + renderToStaticMarkup.
import { readFileSync } from 'node:fs';

import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';

import { TAB_LABELS, TabBarView, tabForPath } from './TabBar.tsx';

const noop = () => undefined;

function source(path: string): string {
  return readFileSync(new URL(path, import.meta.url), 'utf8');
}

function count(text: string, part: string): number {
  return text.split(part).length - 1;
}

describe('tabForPath', () => {
  it('/home, /day, /menu — по пути, при любом last', () => {
    expect(tabForPath('/home', null)).toBe('home');
    expect(tabForPath('/day', null)).toBe('tasks');
    expect(tabForPath('/menu', null)).toBe('menu');
    expect(tabForPath('/home', 'tasks')).toBe('home');
    expect(tabForPath('/day', 'menu')).toBe('tasks');
    expect(tabForPath('/menu', 'tasks')).toBe('menu');
  });

  it('прочие пути — последняя вкладка', () => {
    expect(tabForPath('/paused', 'tasks')).toBe('tasks');
    expect(tabForPath('/me', 'menu')).toBe('menu');
    expect(tabForPath('/me/consents', 'menu')).toBe('menu');
    expect(tabForPath('/help', 'menu')).toBe('menu');
  });

  it('прочие пути при last null — «Главная»', () => {
    expect(tabForPath('/paused', null)).toBe('home');
    expect(tabForPath('/me', null)).toBe('home');
    expect(tabForPath('/help', null)).toBe('home');
  });
});

describe('TabBarView', () => {
  it('active tasks: три подписи по порядку, 3 svg, один aria-current перед «Задания», без img и disabled', () => {
    const html = renderToStaticMarkup(createElement(TabBarView, { active: 'tasks', onSelect: noop }));
    const home = html.indexOf(TAB_LABELS.home);
    const tasks = html.indexOf(TAB_LABELS.tasks);
    const menu = html.indexOf(TAB_LABELS.menu);
    expect(home).toBeGreaterThan(-1);
    expect(tasks).toBeGreaterThan(home);
    expect(menu).toBeGreaterThan(tasks);
    expect(count(html, '<svg')).toBe(3);
    expect(count(html, 'aria-current="page"')).toBe(1);
    expect(html.indexOf('aria-current="page"')).toBeLessThan(tasks);
    expect(html).not.toContain('<img');
    expect(html).not.toContain('disabled');
  });

  it("disabledTabs ['tasks'] → ровно один disabled=\"\"", () => {
    const html = renderToStaticMarkup(
      createElement(TabBarView, { active: 'home', onSelect: noop, disabledTabs: ['tasks'] }),
    );
    expect(count(html, 'disabled=""')).toBe(1);
  });

  it('active null: ни одного aria-current, три подписи есть', () => {
    const html = renderToStaticMarkup(createElement(TabBarView, { active: null, onSelect: noop }));
    expect(count(html, 'aria-current="page"')).toBe(0);
    expect(html).toContain(TAB_LABELS.home);
    expect(html).toContain(TAB_LABELS.tasks);
    expect(html).toContain(TAB_LABELS.menu);
  });

  it("disabledTabs ['tasks', 'menu'] → ровно два disabled=\"\"", () => {
    const html = renderToStaticMarkup(
      createElement(TabBarView, { active: 'home', onSelect: noop, disabledTabs: ['tasks', 'menu'] }),
    );
    expect(count(html, 'disabled=""')).toBe(2);
  });
});

describe('исходник App.tsx', () => {
  const app = source('./App.tsx');

  it('HelpBar удалён, TabBar подключён, «Назад» из /help → /menu, есть startPath', () => {
    expect(app).not.toContain('function HelpBar(');
    expect(app).toContain('<TabBar');
    expect(app).toContain("navigate('/menu', { replace: true })");
    expect(app).toContain('startPath');
  });

  it('t5n-1c: нет HelpButtonBar и экрана номера, есть панель во всех фазах', () => {
    expect(app).not.toContain('HelpButtonBar');
    expect(app).not.toContain('Ваш номер участника');
    expect(app).not.toContain("phase === 'number'");
    expect(app).toContain('<TabBarView');
    expect(count(app, 'setPhase(')).toBe(1);
    expect(app).toContain('goPhase(');
    expect(app).toContain('disabledTabsFor(');
    expect(app).toContain('ShortNoContext.Provider');
  });
});
