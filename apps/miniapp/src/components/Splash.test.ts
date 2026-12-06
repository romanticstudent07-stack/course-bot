// apps/miniapp/src/components/Splash.test.ts — vitest, environment node, без DOM (t5n-1e §9).
// JSX здесь запрещён (файл .ts): рендер через createElement + renderToStaticMarkup.
import { readFileSync } from 'node:fs';

import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { GREETINGS, SPLASH_MIN_MS, SplashView, greetingFor, holdAtLeast, initialOf } from './Splash.tsx';

function source(path: string): string {
  return readFileSync(new URL(path, import.meta.url), 'utf8');
}

function count(text: string, part: string): number {
  return text.split(part).length - 1;
}

describe('greetingFor', () => {
  it('границы часов', () => {
    expect(greetingFor(4)).toBe(GREETINGS.night);
    expect(greetingFor(5)).toBe(GREETINGS.morning);
    expect(greetingFor(11)).toBe(GREETINGS.morning);
    expect(greetingFor(12)).toBe(GREETINGS.day);
    expect(greetingFor(17)).toBe(GREETINGS.day);
    expect(greetingFor(18)).toBe(GREETINGS.evening);
    expect(greetingFor(22)).toBe(GREETINGS.evening);
    expect(greetingFor(23)).toBe(GREETINGS.night);
    expect(greetingFor(0)).toBe(GREETINGS.night);
  });
});

describe('initialOf', () => {
  it('первая буква, заглавная, после trim', () => {
    expect(initialOf('анна')).toBe('А');
    expect(initialOf('  bob')).toBe('B');
    expect(initialOf('')).toBe('');
  });
});

describe('SplashView', () => {
  it('с photoUrl: один img, referrerpolicy, приветствие и имя', () => {
    const html = renderToStaticMarkup(
      createElement(SplashView, { greeting: 'Добрый день', name: 'Анна', photoUrl: 'https://t.me/i/userpic/x.jpg' }),
    );
    expect(count(html, '<img')).toBe(1);
    expect(html.toLowerCase()).toContain('referrerpolicy="no-referrer"');
    expect(html).toContain('Добрый день');
    expect(html).toContain('Анна');
  });

  it('без photoUrl: нет img, есть буква', () => {
    const html = renderToStaticMarkup(
      createElement(SplashView, { greeting: 'Добрый день', name: 'анна', photoUrl: null }),
    );
    expect(html).not.toContain('<img');
    expect(html).toContain('>А<');
  });
});

describe('holdAtLeast', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('быстрый resolve: не выполнен к 4999 мс, выполнен к 5000', async () => {
    let done = false;
    void holdAtLeast(Promise.resolve('ok'), SPLASH_MIN_MS).then(() => {
      done = true;
    });
    await vi.advanceTimersByTimeAsync(4999);
    expect(done).toBe(false);
    await vi.advanceTimersByTimeAsync(1);
    expect(done).toBe(true);
  });

  it('быстрый reject: отклоняется только к 5000', async () => {
    let rejected = false;
    // Обработчик отказа вешаем сразу, иначе unhandled rejection.
    const caught = holdAtLeast(Promise.reject(new Error('boom')), SPLASH_MIN_MS).catch(() => {
      rejected = true;
    });
    await vi.advanceTimersByTimeAsync(4999);
    expect(rejected).toBe(false);
    await vi.advanceTimersByTimeAsync(1);
    await caught;
    expect(rejected).toBe(true);
  });

  it('медленный (6000): выполнен к 6000', async () => {
    let done = false;
    const slow = new Promise<string>((resolve) => setTimeout(() => resolve('late'), 6000));
    void holdAtLeast(slow, SPLASH_MIN_MS).then(() => {
      done = true;
    });
    await vi.advanceTimersByTimeAsync(5999);
    expect(done).toBe(false);
    await vi.advanceTimersByTimeAsync(1);
    expect(done).toBe(true);
  });
});

describe('исходники', () => {
  it('Splash.tsx: без хранилищ, console, fetch, SDK и api', () => {
    const text = source('./Splash.tsx');
    for (const bad of ['localStorage', 'sessionStorage', 'indexedDB', 'console.', 'fetch(', '@telegram-apps', '@/api']) {
      expect(text).not.toContain(bad);
    }
  });

  it('App.tsx: Splash, holdAtLeast, SPLASH_MIN_MS есть; «Загрузка…» и console. нет', () => {
    const text = source('./App.tsx');
    expect(text).toContain('<Splash');
    expect(text).toContain('holdAtLeast(');
    expect(text).toContain('SPLASH_MIN_MS');
    expect(text).not.toContain('Загрузка…');
    expect(text).not.toContain('console.');
  });
});
