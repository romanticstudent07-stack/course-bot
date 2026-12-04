// apps/miniapp/src/components/nav.ts — тексты и пункты «Главной» и «Меню» (t5n-1a; R-2026-11-26 §3).
// Без React и без импортов из api: данных участника здесь нет.
export const HOME_TEXT = { title: 'Главная', body: 'О проекте — текст появится позже.' } as const;

export const MENU_TITLE = 'Меню';

export interface MenuItem {
  id: string;
  label: string;
  to: string;
}

export const MENU_ITEMS: readonly MenuItem[] = [
  { id: 'card', label: 'Моя карточка', to: '/me' },
  { id: 'change-map', label: 'Карта изменений', to: '/me/change-map' },
  { id: 'consents', label: 'Мои согласия', to: '/me/consents' },
  { id: 'pause', label: 'Пауза', to: '/paused' },
  { id: 'help', label: 'Помощь', to: '/help' },
];
