// apps/miniapp/src/components/shortNoFirst.test.ts — номер на экране дня в первом сеансе (#350/#352).
import { readFileSync } from 'node:fs';

import { describe, expect, it } from 'vitest';

function source(path: string): string {
  return readFileSync(new URL(path, import.meta.url), 'utf8');
}

describe('номер после первого онбординга (#350)', () => {
  it('OnboardingFlow отдаёт номер в onComplete', () => {
    const text = source('./OnboardingFlow.tsx');
    expect(text).toContain('onComplete: (shortNo: string) => void;');
    expect(text).toContain('onClick={() => onComplete(shortNo)}');
  });

  it('App кладёт непустой номер в ShortNoContext', () => {
    expect(source('./App.tsx')).toContain("if (no.trim() !== '') setShortNo(no);");
  });
});
