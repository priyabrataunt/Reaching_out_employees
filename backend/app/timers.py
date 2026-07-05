"""Follow-up timer logic. All due-state is derived at read time (PRD 6.5)."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.models import ThreadStatus

CLOSE_DAYS = 7
TZ = ZoneInfo("America/Chicago")


def today_local() -> date:
    return datetime.now(TZ).date()


def followup_due(sent_at: datetime, followup_days: int) -> date:
    return (sent_at + timedelta(days=followup_days)).date()


def close_due(followup_sent_at: datetime) -> date:
    return (followup_sent_at + timedelta(days=CLOSE_DAYS)).date()


def derive_thread_status(*, sent_at: datetime, followup_sent_at: datetime | None,
                         replied_at: datetime | None, stored_status: ThreadStatus,
                         today: date, followup_days: int) -> ThreadStatus:
    if stored_status == ThreadStatus.CLOSED:
        return ThreadStatus.CLOSED
    if replied_at is not None:
        return ThreadStatus.REPLIED
    if followup_sent_at is not None:
        if today > close_due(followup_sent_at):
            return ThreadStatus.NO_RESPONSE
        return ThreadStatus.FOLLOWED_UP
    if today >= followup_due(sent_at, followup_days):
        return ThreadStatus.FOLLOWUP_DUE
    return ThreadStatus.MESSAGED


def is_fresh_posting(date_posted: date | None, date_applied: date | None,
                     today: date) -> bool:
    if date_posted is None or date_applied is not None:
        return False
    return (today - date_posted).days <= 2
