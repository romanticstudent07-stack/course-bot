# miniapp-d52-1 — «Назад» в Чек-Апе ведёт на предыдущий вопрос (D-52)

## 1. Задача
- PR: fix(miniapp): «Назад» в Чек-Апе — на предыдущий вопрос (D-52)
- Ветка: fix/miniapp-d52-1 · Режим: Р0+ (КОДЕР) · Зависит от: нет
- Код сверен по main 067a24d64624e8216e76af6b29d587e1d9d0b259.
- Правило К — docs/process/CANON-CHECK.md. Сначала прочитай docs/decisions/DECISIONS.md целиком.

## 2. Цель
Сейчас «Назад» на шаге checkup ведёт на form. Анкета уже на сервере, OnbForm сразу вызывает onDone, Checkup монтируется заново, ответы пропадают.
Нужно: «Назад» возвращает на предыдущий вопрос, все ответы сохраняются. Кнопка одна — та, что рисует LaterStepView.

## 3. Решения
- Автор, 27.12, дословно: «мне нужно чтобы была возможность вернуться на шаг назад, то-есть например с вопроса чек апа 5 на вопрос 4. при этом ничего из отвеченного не должно теряться!»
- Вопрос N > 1 → вопрос N−1, ответы сохраняются. [Автор 27.12; канон 04:54]
- «Исправить» остаётся на своих местах. [канон 04:54]
- На вопросе 1 «Назад» неактивна, перехода checkup → form больше нет. [ШТАБ-тех]
- Закрыл приложение → с вопроса 1, ответы только в памяти. [Автор, DECISIONS Р-18] Не меняем.
- Связь — проп onBackChange (Checkup → LaterSteps) и проп checkupBack (LaterSteps → LaterStepView). [ШТАБ-тех]
- checkup.ts не меняется: действие fix уже делает index − 1 и не трогает answers. [ШТАБ-тех]

## 4. Канон и решения
- (а) docs/architecture/04-onboarding.md:54 — «Обязательны „Назад/Исправить“» (git grep ШТАБа). 05-checkup.md про «Назад» молчит (grep ШТАБа).
- (б) Противоречий с DECISIONS.md нет: Р-18 про «Назад» молчит.
- (в), (г) Правок канона нет.

## 5. ЧТО ПРОЧИТАТЬ
| Файл | Байт | Зачем |
|---|---|---|
| docs/process/CODER.md | 6 111 | правила |
| docs/process/PACK.md | 12 885 | правила |
| AGENT-BRIEF.md | 17 346 | запреты |
| docs/decisions/DECISIONS.md | 8 160 | решения |
| docs/process/CANON-CHECK.md | 4 856 | правило К |
| apps/miniapp/src/components/LaterSteps.tsx | 12 626 | правка |
| apps/miniapp/src/components/Checkup.tsx | 9 852 | правка |
| apps/miniapp/src/components/checkup.ts | 4 778 | только чтение |
| apps/miniapp/src/components/OnboardingFlow.test.ts | 19 483 | правка |

Итого 96 097 Б + эта карточка (≈ 13 КБ) ≈ 109 КБ. Лимит КОДЕРА ≈ 130–140 КБ.

## 6. Файлы
РАЗРЕШЕНО изменить (создавать и удалять нечего):
- apps/miniapp/src/components/LaterSteps.tsx
- apps/miniapp/src/components/Checkup.tsx
- apps/miniapp/src/components/OnboardingFlow.test.ts

Пакет КОДЕРА — 3 части: 1 — Checkup.tsx; 2 — LaterSteps.tsx; 3 — OnboardingFlow.test.ts.

## 7. Контракт
API не меняется. Меняются только пропсы и поведение кнопки.

### 7.1 Checkup.tsx
1. CheckupProps и CheckupRunProps: обязательный проп onBackChange: (back: (() => void) | null) => void. Checkup передаёт его в CheckupRun как есть.
2. onFix обернуть в useCallback с пустым списком зависимостей. Первая строка тела: if (sendingRef.current) return; Дальше как сейчас: opIdRef.current = null, setNotice(null), dispatch fix.
3. В CheckupRun, ДО первого раннего return:

    const canBack = !restart && result === null && !submitting && state.index > 0;
    useEffect(() => {
      onBackChange(canBack ? onFix : null);
      return () => onBackChange(null);
    }, [canBack, onFix, onBackChange]);

4. Обе кнопки «Исправить» остаются и вызывают тот же onFix.
5. Шапка файла: дописать, что «Назад» вызывает onFix через onBackChange.

Почему onFix, а не только dispatch: он сбрасывает op_id. Иначе изменённые ответы уйдут со старым op_id, и сервер вернёт прежний результат без пересчёта.

### 7.2 LaterSteps.tsx
1. laterReducer, case 'back': на шаге checkup вернуть state (тот же объект). Другие шаги — как сейчас. prevStep не менять.
2. LaterStepViewProps: необязательный проп checkupBack?: (() => void) | null.
3. Кнопка «Назад» в LaterStepView:

    const onCheckup = draft.step === 'checkup';
    disabled={draft.step === 'offer' || (onCheckup && !checkupBack)}
    onClick={() => (onCheckup ? checkupBack?.() : onAction({ type: 'back' }))}

4. В LaterSteps, ДО ранних return:

    const [checkupBack, setCheckupBack] = useState<(() => void) | null>(null);
    const onBackChange = useCallback((back: (() => void) | null) => {
      setCheckupBack(() => back);
    }, []);

   Именно setCheckupBack(() => back): при setCheckupBack(back) React вызовет функцию вместо сохранения.
5. Передать onBackChange в Checkup, checkupBack — в LaterStepView.
6. Шапка файла: исправить строки про «Назад» (на checkup — предыдущий вопрос, на вопросе 1 неактивна).

### 7.3 Когда «Назад» активна на шаге checkup
| Экран | «Назад» | Метка |
|---|---|---|
| Вопрос 1 | неактивна | [ШТАБ-тех] |
| Вопрос N > 1 | вопрос N−1, прежний ответ отмечен | [Автор 27.12; канон 04:54] |
| «Ответы готовы», в том числе с плашкой ошибки | последний вопрос, плашка убрана | [ШТАБ-тех] |
| Идёт отправка | неактивна | [ШТАБ-тех] |
| Зона (результат) | неактивна, дальше — «Далее» | [ШТАБ-тех] |
| Загрузка, ошибка загрузки, restart | неактивна | [ШТАБ-тех] |

## 8. БД
Нет.

## 9. Тесты
Цель: bash tools/check.sh miniapp. Сборку vite и docker проверяет CI.

### Задетые тесты (правило «Т»)
- OnboardingFlow.test.ts, тест «„Назад“ на шаг раньше; с offer назад некуда»: для at('checkup') ожидание 'form' → 'checkup'. Строки про form и finished оставить.
- checkup.test.ts не задет. Других тестов с laterReducer нет (git grep ШТАБа).
- Упал тест вне списка → не чинить, написать «тест X вне списка» в ИТОГ.

### Новые тесты (2, в OnboardingFlow.test.ts, describe «LaterSteps: порядок шагов»)
1. checkup без checkupBack: renderLater(at('checkup')) подходит под BUTTON_DISABLED_RE.
2. checkup с checkupBack: кнопка активна; нажатие вызывает checkupBack 1 раз, onAction не вызван. LaterStepView вызвать как функцию, кнопку найти помощником:

    function findButton(node: unknown, label: string): { disabled?: boolean; onClick?: () => void } | null {
      if (Array.isArray(node)) {
        for (const item of node) {
          const found = findButton(item, label);
          if (found) return found;
        }
        return null;
      }
      if (typeof node !== 'object' || node === null || !('props' in node)) return null;
      const el = node as { type: unknown; props: { children?: unknown; disabled?: boolean; onClick?: () => void } };
      if (el.type === 'button' && el.props.children === label) return el.props;
      return findButton(el.props.children, label);
    }

Связку через useEffect тесты не покрывают (нет DOM) — её проверяет раздел 10.

## 10. Живая проверка
После мержа и выката miniapp. Бэкап и миграция не нужны.
Аккаунт: свежий, без Чек-Апа; метку выбирает ШТАБ с согласия Автора (кандидат А4). А2 и А3 не подходят: Чек-Ап уже пройден.
1. Вопрос 1 → «Назад» неактивна.
2. Ответить на вопросы 1–4, на вопросе 5 нажать «Назад» → вопрос 4, прежний ответ отмечен.
3. Нажимать «Назад» до вопроса 1 → все ответы отмечены, экран анкеты не появился.
4. Пройти вперёд до «ответы готовы», нажать «Назад» → последний вопрос, ответ отмечен.
5. Закрыть и открыть приложение → снова вопрос 1 (Р-18).
«Отправить» для проверки D-52 не нужно: после отправки аккаунт для повтора не подойдёт.

## 11. ЗАПРЕЩЕНО
- Менять любые файлы вне раздела 6, в том числе checkup.ts, checkup.test.ts, OnbForm.tsx, drafts.ts, App.tsx, docs/**, .github/**.
- Добавлять вторую кнопку «Назад», убирать «Исправить», добавлять действие back в checkupReducer.
- Хранить ответы на устройстве, в логе или URL. Тест D-19 ищет запрещённые слова и в комментариях LaterSteps.tsx и Checkup.tsx (список — BANNED_STORAGE).
- Новые зависимости.
- Чинить заодно потерю неотправленной анкеты и «Назад» на шаге rules.

## 12. Критерии готовности
- tsc и vitest зелёные, CI зелёный.
- Поведение совпадает с таблицей 7.3.
- Изменены ровно 3 файла из раздела 6.
- D-52 закрывает ШТАБ после живой проверки.

## 13. Оценка
Кредиты: 0. Часы Автора: ставит ШТАБ, данных для оценки в карточке нет.

## 14. РЕВЬЮЕР
Нет: initData, 18+, согласия, rate-limit, роли БД и оплата не затронуты.
