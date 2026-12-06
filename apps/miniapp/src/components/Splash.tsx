// apps/miniapp/src/components/Splash.tsx
// Заставка при открытии Mini App (t5n-1e, R-2026-11-26 §6): аватар участника (нет аватара или
// Telegram его не отдал — первая буква имени), приветствие по часам телефона и first_name.
// Имя и адрес аватара — только показ: не хранятся, не логируются, на сервер не уходят.
// Файл без SDK, без запросов к серверу и без хранилищ: данные приходят параметрами.
import { useState } from 'react';

/** Заставка держится не меньше этого времени (только при первой попытке, App.tsx). */
export const SPLASH_MIN_MS = 5000;

/** Заглушки до 0-Б: часы 05–11, 12–17, 18–22, 23–04. */
export const GREETINGS = {
  morning: 'Доброе утро',
  day: 'Добрый день',
  evening: 'Добрый вечер',
  night: 'Доброй ночи',
} as const;

/** Приветствие по часу (0–23) на часах телефона. */
export function greetingFor(hour: number): string {
  if (hour >= 5 && hour <= 11) return GREETINGS.morning;
  if (hour >= 12 && hour <= 17) return GREETINGS.day;
  if (hour >= 18 && hour <= 22) return GREETINGS.evening;
  return GREETINGS.night;
}

/** Первая буква имени (после trim, с учётом суррогатных пар), заглавная; пустое имя → ''. */
export function initialOf(firstName: string): string {
  const first = Array.from(firstName.trim())[0];
  return first === undefined ? '' : first.toUpperCase();
}

/** Результат p не раньше, чем через ms (и значение, и отказ). */
export function holdAtLeast<T>(p: Promise<T>, ms: number): Promise<T> {
  const wait = new Promise<void>((resolve) => setTimeout(resolve, ms));
  return p.then(
    (v) => wait.then(() => v),
    (e: unknown) =>
      wait.then(() => {
        throw e;
      }),
  );
}

interface SplashViewProps {
  greeting: string;
  name: string;
  photoUrl: string | null;
  onImageError?: () => void;
}

const SIZE = 96;

export function SplashView({ greeting, name, photoUrl, onImageError }: SplashViewProps) {
  return (
    <div
      className="page"
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: '60vh',
        gap: 12,
      }}
    >
      {photoUrl ? (
        <img
          src={photoUrl}
          alt=""
          width={SIZE}
          height={SIZE}
          style={{ borderRadius: '50%', objectFit: 'cover' }}
          referrerPolicy="no-referrer"
          onError={onImageError}
        />
      ) : (
        <div
          style={{
            width: SIZE,
            height: SIZE,
            borderRadius: '50%',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            background: 'var(--tg-theme-button-color, #2ea6ff)',
            color: 'var(--tg-theme-button-text-color, #fff)',
            fontSize: 40,
          }}
        >
          {initialOf(name)}
        </div>
      )}
      <p>{greeting}</p>
      <p>{name}</p>
    </div>
  );
}

export function Splash({ firstName, photoUrl }: { firstName: string; photoUrl: string | null }) {
  const [imgFailed, setImgFailed] = useState(false);
  const greeting = greetingFor(new Date().getHours());
  return (
    <SplashView
      greeting={greeting}
      name={firstName}
      photoUrl={imgFailed ? null : photoUrl}
      onImageError={() => setImgFailed(true)}
    />
  );
}
