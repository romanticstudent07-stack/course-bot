"""Страж ключа замка participant:pid (lock-1a): бот берёт тот же ключ, что api (hashtext). Без БД."""
from pathlib import Path

from bot import life, pause, restart, revive

# Литерал = BOT_LOCK_SQL в apps/api/tests/test_participant_lock_bot.py — менять вместе.
EXPECTED_LOCK = "SELECT pg_advisory_xact_lock(hashtext('participant:' || %s))"


def test_lock_literal():
    # литерал = BOT_LOCK_SQL в apps/api/tests/test_participant_lock_bot.py — менять вместе
    assert life.LOCK == EXPECTED_LOCK
    assert life.LOCK.count("%s") == 1


def test_modules_share_lock():
    assert pause.LOCK is life.LOCK
    assert restart.LOCK is life.LOCK
    assert revive.LOCK is life.LOCK


def test_no_extended_participant_key():
    bot_dir = Path(life.__file__).resolve().parent
    files = sorted(bot_dir.glob("*.py"))
    assert files
    offenders = [
        f.name for f in files if "hashtextextended('participant:'" in f.read_text(encoding="utf-8")
    ]
    assert offenders == []
