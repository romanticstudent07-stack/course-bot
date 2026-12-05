// apps/miniapp/src/components/shortNo.test.ts — vitest, environment node, без DOM (t5n-1c §9).
import { readFileSync } from 'node:fs';

import { describe, expect, it } from 'vitest';

import { ME_TEXT } from './me.ts';
import { shortNoLine } from './shortNo.ts';

describe('shortNoLine', () => {
  it('null, пустая строка и пробелы → null', () => {
    expect(shortNoLine(null)).toBeNull();
    expect(shortNoLine('')).toBeNull();
    expect(shortNoLine('  ')).toBeNull();
  });

  it('номер → строка с подписью и номером', () => {
    const line = shortNoLine('A-17');
    expect(line).not.toBeNull();
    expect(line).toContain('A-17');
    expect(line?.startsWith(ME_TEXT.shortNo)).toBe(true);
  });
});

describe('исходник shortNo.ts', () => {
  const src = readFileSync(new URL('./shortNo.ts', import.meta.url), 'utf8');

  it('без хранилищ, консоли и запросов', () => {
    for (const part of ['localStorage', 'sessionStorage', 'indexedDB', 'console.', 'fetch(', '@/api']) {
      expect(src).not.toContain(part);
    }
  });
});
