// apps/miniapp/src/components/shortNo.ts — номер участника на экране дня (t5n-1c; решение Автора 04.12).
// Только память: значение приходит из App (ответ GET /onboarding/status) через контекст.
// Без запросов к API, хранилищ и вывода в консоль.
import { createContext } from 'react';

import { ME_TEXT } from './me.ts';

/** Номер участника из памяти App; null — номера нет (строку не показываем). */
export const ShortNoContext = createContext<string | null>(null);

/** Строка «<подпись>: <номер>» или null, если номера нет. */
export function shortNoLine(no: string | null | undefined): string | null {
  if (typeof no !== 'string' || no.trim() === '') return null;
  return `${ME_TEXT.shortNo}: ${no}`;
}
