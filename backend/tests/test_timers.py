from datetime import date, datetime

from app.models import ThreadStatus
from app.timers import (
    close_due, derive_thread_status, followup_due, is_fresh_posting, today_local,
)

SENT = datetime(2026, 7, 1, 15, 30)


def test_followup_due_default_6_days():
    assert followup_due(SENT, 6) == date(2026, 7, 7)


def test_close_due_is_plus_7():
    assert close_due(datetime(2026, 7, 7, 9, 0)) == date(2026, 7, 14)


def _derive(today, followup_sent_at=None, replied_at=None,
            stored=ThreadStatus.MESSAGED):
    return derive_thread_status(
        sent_at=SENT, followup_sent_at=followup_sent_at, replied_at=replied_at,
        stored_status=stored, today=today, followup_days=6,
    )


def test_messaged_before_due():
    assert _derive(date(2026, 7, 4)) == ThreadStatus.MESSAGED


def test_followup_due_on_due_date():
    assert _derive(date(2026, 7, 7)) == ThreadStatus.FOLLOWUP_DUE


def test_followed_up_before_close():
    fu = datetime(2026, 7, 7, 9, 0)
    assert _derive(date(2026, 7, 10), followup_sent_at=fu) == ThreadStatus.FOLLOWED_UP


def test_no_response_after_close_due():
    fu = datetime(2026, 7, 7, 9, 0)
    assert _derive(date(2026, 7, 15), followup_sent_at=fu) == ThreadStatus.NO_RESPONSE


def test_reply_cancels_all_timers():
    fu = datetime(2026, 7, 7, 9, 0)
    r = datetime(2026, 7, 20, 9, 0)
    assert _derive(date(2026, 7, 25), followup_sent_at=fu, replied_at=r,
                   stored=ThreadStatus.REPLIED) == ThreadStatus.REPLIED


def test_closed_stays_closed():
    assert _derive(date(2026, 8, 1), stored=ThreadStatus.CLOSED) == ThreadStatus.CLOSED


def test_fresh_posting_within_48h_not_applied():
    assert is_fresh_posting(date(2026, 7, 2), None, date(2026, 7, 4)) is True


def test_not_fresh_after_2_days():
    assert is_fresh_posting(date(2026, 7, 1), None, date(2026, 7, 4)) is False


def test_not_fresh_when_applied():
    assert is_fresh_posting(date(2026, 7, 3), date(2026, 7, 4), date(2026, 7, 4)) is False


def test_not_fresh_without_date_posted():
    assert is_fresh_posting(None, None, date(2026, 7, 4)) is False


def test_today_local_returns_date():
    assert isinstance(today_local(), date)
