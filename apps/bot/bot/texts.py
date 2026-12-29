"""apps/bot/bot/texts.py — ВРЕМЕННЫЕ тексты бота (Итерация 0-А).

По И4 единственный источник текстов — text_registry ({домен}.{имя}, три тона,
legal_status). Он появится в Итерации 1; тогда эти строки переедут туда.
Ключи ниже — предварительные имена в формате {домен}.{имя}.
"""
from __future__ import annotations

# bot.start_welcome
START_WELCOME = (
    "Здравствуйте! Это бот курса.\n\n"
    "Всё обучение проходит в Mini App — откройте его кнопкой меню внизу "
    "или кнопкой под этим сообщением."
)

# bot.miniapp_button
MINIAPP_BUTTON = "Открыть Mini App"

# bot.fallback_update_telegram (DIVISION.md, «Fallback-заглушка»)
FALLBACK_UPDATE_TELEGRAM = (
    "Установите последнюю версию Telegram и откройте кнопку меню."
)

# bot.miniapp_not_connected — WEBAPP_URL пуст или не HTTPS: публичный
# HTTPS-вход для Mini App ещё не подключён. Совет «обновите Telegram» здесь
# НЕ даём — причина на нашей стороне, а не в клиенте пользователя.
# TODO(Итерация 1): перенести в text_registry.
MINIAPP_NOT_CONNECTED = (
    "Здравствуйте! Это бот курса.\n\n"
    "Mini App ещё не подключён. Когда он заработает, здесь появится кнопка для входа."
)

# bot.unknown_input — непонятный ввод в личке (В1 = А, R-2026-11-26 §2)
UNKNOWN_INPUT = "[заглушка] Всё обучение — в Mini App. Откройте его кнопкой ниже."


# --- Доступ по промокоду (bot-access-1, Р-2). Заглушки на «Вы». ---

# bot.access_prompt
ACCESS_PROMPT = "Введите, пожалуйста, промокод."
# bot.access_request_sent
ACCESS_REQUEST_SENT = "Спасибо! Заявка отправлена, дождитесь ответа."
# bot.access_pending
ACCESS_PENDING = "Ваша заявка на проверке, дождитесь ответа."
# bot.access_send_text
ACCESS_SEND_TEXT = "Отправьте кодовое слово текстом."
# bot.access_granted
ACCESS_GRANTED = "Доступ открыт, можно продолжать."
# bot.access_denied_retry — {n}: сколько попыток осталось
ACCESS_DENIED_RETRY = "Код не подошёл. Попробуйте ещё раз. Осталось попыток: {n}."
# bot.access_denied_last
ACCESS_DENIED_LAST = "Код не подошёл. Осталась 1 попытка."
# bot.access_locked — {until}: «дд.мм.гггг чч:мм МСК»
ACCESS_LOCKED = "Попытки закончились. Попробуйте после {until}."
# bot.access_try_later
ACCESS_TRY_LATER = "Не удалось отправить заявку, попробуйте позже."

# --- Админ-тема Рабочей группы (HTML; подстановки экранирует bot/access.py) ---

# bot.access_admin_request — {word}: кодовое слово, {who}: «Имя (@username · ID N) → написать»
ACCESS_ADMIN_REQUEST = "Заявка на доступ\nКод: <code>{word}</code>\n{who}"
# bot.access_admin_write — текст ссылки tg://user?id
ACCESS_ADMIN_WRITE = "написать"
# bot.access_button_grant
ACCESS_BUTTON_GRANT = "Выдать доступ"
# bot.access_button_deny
ACCESS_BUTTON_DENY = "Запретить"
# bot.access_admin_granted — {time}: «дд.мм.гггг чч:мм МСК»
ACCESS_ADMIN_GRANTED = "Выдан доступ · {time}"
# bot.access_admin_denied — {k} из {max}, {time}
ACCESS_ADMIN_DENIED = "Запрещено {k} из {max} · {time}"
# bot.access_already_granted
ACCESS_ALREADY_GRANTED = "Доступ уже выдан."
# bot.access_already_decided
ACCESS_ALREADY_DECIDED = "Уже решено."
# bot.access_reply_required
ACCESS_REPLY_REQUIRED = "Ответьте командой на сообщение-заявку."
# bot.access_request_not_found
ACCESS_REQUEST_NOT_FOUND = "Заявка не найдена: ответьте на сообщение-заявку бота."

# --- Темы Рабочей группы (bot-group-1, Р-15). HTML; подстановки экранирует bot/outbox.py ---

# bot.group_who — {num}: short_no из 6 цифр или «—», {tg_id}: числовой id, {link}: ссылка tg://user?id
GROUP_WHO = "Участник #{num} (ID {tg_id}) → {link}"
# bot.group_write — текст ссылки tg://user?id
GROUP_WRITE = "написать"
# bot.group_day2_alert — {who}: подпись GROUP_WHO
GROUP_DAY2_ALERT = "[заглушка] День 2: пришёл, но не отправил.\n{who}"
# bot.group_reflection — {s}, {m}, {d}: этап, модуль, день; {time}: «дд.мм.гггг чч:мм МСК»; {body}: текст
GROUP_REFLECTION = "[заглушка] Рефлексия · этап {s} · модуль {m} · день {d} · {time}\n{who}\n\n{body}"

# --- Карточка (bot-i3-1). Заглушки. HTML; подстановки из БД экранирует bot/card.py ---

# bot.card_button — кнопка под постами (ставит bot-i3-2)
CARD_BUTTON = "📇 Карточка"
# bot.card_ask_id
CARD_ASK_ID = "[заглушка] Уточните участника: /card #NNNNNN или ответом на пост бота."
# bot.card_not_found
CARD_NOT_FOUND = "[заглушка] Участник не найден."
# bot.card_try_later
CARD_TRY_LATER = "[заглушка] Не удалось собрать карточку, попробуйте позже."
# bot.card_sent
CARD_SENT = "[заглушка] Карточка отправлена в тему «Карточки»."
# bot.card_title
CARD_TITLE = "[заглушка] Карточка участника"
# bot.card_no_data
CARD_NO_DATA = "нет данных"
# bot.card_tz — {tz}: IANA-пояс или «нет данных»
CARD_TZ = "[заглушка] Часовой пояс: {tz}"
# bot.card_weight — {start}, {current}: вес или «нет данных»
CARD_WEIGHT = "[заглушка] Вес: {start} → {current}"
# bot.card_zone — {start}, {last}: код зоны; {mark}: пометка или пусто
CARD_ZONE = "[заглушка] Чек-Ап-зона: {start} → {last}{mark}"
# bot.card_zone_better
CARD_ZONE_BETTER = "[заглушка] улучшение"
# bot.card_zone_worse
CARD_ZONE_WORSE = "[заглушка] ухудшение"
# bot.card_zone_same
CARD_ZONE_SAME = "[заглушка] зона прежняя"
# bot.card_position — {s}, {m}, {d}: этап, модуль, день
CARD_POSITION = "[заглушка] Позиция: этап {s} · модуль {m}.{d}"
# bot.card_status_active
CARD_STATUS_ACTIVE = "Заглушка: активен"
# bot.card_status_sleeping
CARD_STATUS_SLEEPING = "Заглушка: спящий"
# bot.card_status_raw — {code}: lifecycle_phase как есть (экранирован)
CARD_STATUS_RAW = "статус: {code}"
# bot.card_lives — {n}: осталось жизней
CARD_LIVES = "Жизни: осталось {n}"
# bot.card_lives_log
CARD_LIVES_LOG = "Заглушка: журнал списаний — позже"
# bot.card_access — {value} (15.11, было «Оплаты»)
CARD_ACCESS = "[заглушка] Доступ: {value}"
# bot.card_pauses — {value}
CARD_PAUSES = "[заглушка] Паузы: {value}"
# bot.card_returns — {value}
CARD_RETURNS = "[заглушка] Возвраты на закрепление: {value}"
# bot.card_registered — {date}: «дд.мм.гггг чч:мм МСК»
CARD_REGISTERED = "[заглушка] Дата регистрации: {date}"

# --- Поддержка (bot-sup-1, Р-19). Заглушки; кнопки — без префикса ---

# bot.group_support_question — HTML; {time}: «дд.мм.гггг чч:мм МСК», {who}: GROUP_WHO, {body}: вопрос (экранирует outbox.py)
GROUP_SUPPORT_QUESTION = "[заглушка] Вопрос в поддержку · {time}\n{who}\n\n{body}"
# bot.support_prompt — {n}: номер вопроса; первая строка промпта ✉️ (по ней бот находит N)
SUPPORT_PROMPT = "[заглушка] Ответ на вопрос {n}: напишите ответом на это сообщение"
# bot.support_preview — {n}; первая строка предпросмотра, после пустой строки — текст ответа
SUPPORT_PREVIEW = "[заглушка] Предпросмотр (вопрос {n}):"
# bot.support_delivered — {n}
SUPPORT_DELIVERED = "[заглушка] Доставлено (вопрос {n}):"
# bot.support_not_delivered — {n}
SUPPORT_NOT_DELIVERED = "[заглушка] Не доставлено (вопрос {n}):"
# bot.support_send_text
SUPPORT_SEND_TEXT = "[заглушка] Пришлите ответ текстом."
# bot.support_too_long
SUPPORT_TOO_LONG = "[заглушка] Ответ длиннее 2000 знаков."
# bot.support_try_later
SUPPORT_TRY_LATER = "[заглушка] Не удалось, попробуйте позже."
# bot.support_answer_prefix — первая строка ответа участнику в личке
SUPPORT_ANSWER_PREFIX = "[заглушка] Ответ поддержки:"
# bot.support_button_reply
SUPPORT_BUTTON_REPLY = "✉️ Ответить"
# bot.support_button_send
SUPPORT_BUTTON_SEND = "Отправить"
# bot.support_button_cancel
SUPPORT_BUTTON_CANCEL = "Отмена"

# --- Жизни: /life +N | -N (bot-life-1, Р-20). Заглушки; участнику ничего не пишется ---

# bot.life_usage
LIFE_USAGE = "[заглушка] Формат: /life #NNNNNN +N | -N (N = 1…3) или /life +N ответом на пост бота."
# bot.life_not_found
LIFE_NOT_FOUND = "[заглушка] Участник не найден."
# bot.life_preview — {num}: номер из 6 цифр; {before}, {after}: жизни сейчас → после
LIFE_PREVIEW = "[заглушка] Жизни участника #{num}: {before} → {after}. Подтвердить?"
# bot.life_button_confirm
LIFE_BUTTON_CONFIRM = "Подтвердить"
# bot.life_button_cancel
LIFE_BUTTON_CANCEL = "Отмена"
# bot.life_refuse_phase
LIFE_REFUSE_PHASE = "[заглушка] Отказ: в этой фазе жизни менять нельзя."
# bot.life_refuse_revive
LIFE_REFUSE_REVIVE = "[заглушка] Отказ: жизней 0 или блок жизней — используй revive."
# bot.life_refuse_above_max
LIFE_REFUSE_ABOVE_MAX = "[заглушка] Отказ: жизней будет больше 3."
# bot.life_refuse_below_zero
LIFE_REFUSE_BELOW_ZERO = "[заглушка] Отказ: жизней будет меньше 0."
# bot.life_stale
LIFE_STALE = "[заглушка] Предпросмотр устарел, повтори /life."
# bot.life_already
LIFE_ALREADY = "[заглушка] Уже записано."
# bot.life_done
LIFE_DONE = "[заглушка] Записано, применит проектор."
# bot.life_cancelled
LIFE_CANCELLED = "[заглушка] Отменено."
# bot.life_try_later
LIFE_TRY_LATER = "[заглушка] Не удалось, попробуйте позже."

# --- Рестарт по промокоду (bot-restart-1, Р-20, Р-2). Заглушки ---

# bot.restart_request — HTML; {num}: номер из 6 цифр, {stage}: Этап, {word}: кодовое слово (экранирует bot/restart.py)
RESTART_REQUEST = "[заглушка] Заявка на рестарт\nУчастник #{num} · Этап {stage}\nКод: <code>{word}</code>"
# bot.restart_button_grant
RESTART_BUTTON_GRANT = "Выдать рестарт"
# bot.restart_button_deny
RESTART_BUTTON_DENY = "Запретить"
# bot.restart_request_sent
RESTART_REQUEST_SENT = "[заглушка] Заявка на рестарт отправлена, дождитесь ответа."
# bot.restart_already_today
RESTART_ALREADY_TODAY = "[заглушка] Заявка на рестарт сегодня уже отправлена."
# bot.restart_try_later
RESTART_TRY_LATER = "[заглушка] Не удалось, попробуйте позже."
# bot.restart_done — {time}: «дд.мм.гггг чч:мм МСК»
RESTART_DONE = "[заглушка] Рестарт выдан · {time}"
# bot.restart_denied_admin — {time}
RESTART_DENIED_ADMIN = "[заглушка] Рестарт запрещён · {time}"
# bot.restart_granted
RESTART_GRANTED = "[заглушка] Рестарт выдан: с 00:00 начнётся день 1 модуля 1."
# bot.restart_denied
RESTART_DENIED = "[заглушка] Код для рестарта не подошёл."
# bot.restart_already — {result}: RESTART_RESULT_*
RESTART_ALREADY = "[заглушка] Уже решено: {result}."
# bot.restart_result_granted
RESTART_RESULT_GRANTED = "выдан"
# bot.restart_result_denied
RESTART_RESULT_DENIED = "запрещён"
# bot.restart_refused_phase
RESTART_REFUSED_PHASE = "[заглушка] Отказ: в этой фазе рестарт выдать нельзя."
# bot.restart_refused_state
RESTART_REFUSED_STATE = "[заглушка] Отказ: участник не найден или нет блока жизней."
# bot.restart_stale
RESTART_STALE = "[заглушка] Заявка старше 48 ч — решение не записано."

# --- Revive: /revive (bot-revive-1, Р-20). Заглушки; участнику — только REVIVE_USER при «записано» ---

# bot.revive_usage
REVIVE_USAGE = "[заглушка] Формат: /revive #NNNNNN [М.Д] или /revive [М.Д] ответом на пост бота (М, Д = 1…999)."
# bot.revive_not_found
REVIVE_NOT_FOUND = "[заглушка] Участник не найден."
# bot.revive_preview — {num}: номер из 6 цифр; {s}, {m}, {d}: позиция сейчас; {ts}, {tm}, {td}: откат;
# {returned}: lives_returned; {after}: min(3, 1 + returned)
REVIVE_PREVIEW = (
    "[заглушка] Revive участника #{num}\n"
    "Позиция сейчас: {s}.{m}.{d}\n"
    "Откат на: {ts}.{tm}.{td}\n"
    "Возврат жизней: {returned}\n"
    "Станет жизней: {after}\n"
    "Подтвердить?"
)
# bot.revive_button_confirm
REVIVE_BUTTON_CONFIRM = "Подтвердить"
# bot.revive_button_cancel
REVIVE_BUTTON_CANCEL = "Отмена"
# bot.revive_refuse_phase
REVIVE_REFUSE_PHASE = "[заглушка] Отказ: в этой фазе revive нельзя."
# bot.revive_refuse_not_blocked
REVIVE_REFUSE_NOT_BLOCKED = "[заглушка] Отказ: нет блока жизней; для прибавки — /life."
# bot.revive_refuse_no_position
REVIVE_REFUSE_NO_POSITION = "[заглушка] Отказ: позиция участника не задана."
# bot.revive_refuse_stage
REVIVE_REFUSE_STAGE = "[заглушка] Отказ: откат только внутри текущего Этапа."
# bot.revive_refuse_ahead
REVIVE_REFUSE_AHEAD = "[заглушка] Отказ: точка отката впереди текущей позиции."
# bot.revive_stale
REVIVE_STALE = "[заглушка] Предпросмотр устарел, повтори /revive."
# bot.revive_already
REVIVE_ALREADY = "[заглушка] Уже записано."
# bot.revive_done
REVIVE_DONE = "[заглушка] Записано, применит проектор."
# bot.revive_cancelled
REVIVE_CANCELLED = "[заглушка] Отменено."
# bot.revive_try_later
REVIVE_TRY_LATER = "[заглушка] Не удалось, попробуйте позже."
# bot.revive_user — участнику в личку после записи
REVIVE_USER = "[заглушка] Автор вернул вас в строй. Продолжение — с 00:00 по вашему поясу."

# --- Паузы (bot-pause-1, Р-6а). Заглушки; даты — «дд.мм», при поясе UTC — с « (UTC)» ---

# bot.pause_card — {who}: «#NNNNNN»; {first}, {last}: даты; {days}: N
PAUSE_CARD = "[заглушка] Заявка на паузу: {who}, с {first} по {last} включительно ({days} дн.)."
# bot.pause_btn_approve
PAUSE_BTN_APPROVE = "[заглушка] ✅ Одобрить"
# bot.pause_btn_reject
PAUSE_BTN_REJECT = "[заглушка] ✖ Отклонить"
# bot.pause_done_approved
PAUSE_DONE_APPROVED = "[заглушка] Одобрено."
# bot.pause_done_rejected
PAUSE_DONE_REJECTED = "[заглушка] Отклонено."
# bot.pause_already
PAUSE_ALREADY = "[заглушка] Уже решено."
# bot.pause_not_open
PAUSE_NOT_OPEN = "[заглушка] Решение не записано: заявка уже не ждёт ответа."
# bot.pause_gone
PAUSE_GONE = "[заглушка] Заявка не найдена."
# bot.pause_try_later
PAUSE_TRY_LATER = "[заглушка] Не удалось, попробуйте позже."
# bot.pause_auto_alert — {who}, {first}, {last}
PAUSE_AUTO_ALERT = "[заглушка] Пауза {who} началась без решения Автора: с {first} по {last}."
# bot.pause_moved_alert — {who}, {first}, {last}
PAUSE_MOVED_ALERT = "[заглушка] Пауза {who} перенесена: с {first} по {last}."
# bot.pause_user_approved — {first}, {last}
PAUSE_USER_APPROVED = "[заглушка] Пауза одобрена: с {first} по {last}."
# bot.pause_user_rejected
PAUSE_USER_REJECTED = "[заглушка] Заявка на паузу отклонена."
# bot.pause_user_cancelled
PAUSE_USER_CANCELLED = "[заглушка] Заявка на паузу не действует."
# bot.pause_user_active — {last}
PAUSE_USER_ACTIVE = "[заглушка] Пауза активна до {last} включительно."
# bot.pause_user_long_warn — при N ≥ 3 дописывается к PAUSE_USER_ACTIVE через пустую строку
PAUSE_USER_LONG_WARN = "[заглушка] Во время паузы упражнения не выполняются; длительный перерыв рискует прогрессом."
# bot.pause_user_ending — {resume}: местная дата planned_end_at «дд.мм»; {zone}: « по вашему поясу» или « (UTC)»
PAUSE_USER_ENDING = "[заглушка] Пауза заканчивается: продолжение с {resume} 00:00{zone}."
# bot.pause_user_ended
PAUSE_USER_ENDED = "[заглушка] Пауза закончилась."

# --- Панель Автора (panel-core-bot). Заглушки, правит Автор; видны только в Рабочей группе ---

# bot.panel_not_ready
PANEL_NOT_READY = "Команда пока не готова."
# bot.panel_try_later
PANEL_TRY_LATER = "Не получилось. Попробуйте позже."
# bot.panel_expired
PANEL_EXPIRED = "Мастер устарел или отменён."
# bot.panel_stale
PANEL_STALE = "Данные изменились. Ничего не сделано, начните заново."
# bot.panel_already
PANEL_ALREADY = "Уже принято раньше."
# bot.panel_cancelled
PANEL_CANCELLED = "Отменено."
# bot.panel_target_required
PANEL_TARGET_REQUIRED = "Укажите участника: ответом на сообщение или #номер."
# bot.panel_place_removed
PANEL_PLACE_REMOVED = "Команда /place удалена."
# bot.panel_button_cancel
PANEL_BUTTON_CANCEL = "Отмена"
# bot.panel_button_yes
PANEL_BUTTON_YES = "Да"
