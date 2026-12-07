// apps/miniapp/src/components/pauseMenu.ts — видимость пункта «Пауза» в «Меню» (t5n-1f-a; R-2026-11-26 §1).
// скрытие — не защита, отказ на сервере (V53): POST /pause/request → 409 PAUSE_REFUSED.
// Без React, без часов и таймеров; из api — только тип. HIDDEN_REFUSALS берёт и t5n-1f-b (экран /paused).
import type { PauseStatus } from '../api/client.ts';

export const PAUSE_MENU_ITEM_ID = 'pause';

/** Коды refusal, при которых пункт скрыт, если открытой паузы нет. */
export const HIDDEN_REFUSALS = ['block_lives', 'state'] as const;

/** true тогда и только тогда, когда pause === null и refusal входит в HIDDEN_REFUSALS. */
export function isPauseHidden(s: Pick<PauseStatus, 'pause' | 'refusal'>): boolean {
  if (s.pause !== null || s.refusal === null) {
    return false;
  }
  return (HIDDEN_REFUSALS as readonly string[]).includes(s.refusal);
}
