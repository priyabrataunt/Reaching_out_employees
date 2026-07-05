from sqlmodel import Session

from app.models import Setting

DEFAULTS = {"followup_days": 6, "weekly_goal": 8, "weekly_warn": 15}


def get_setting(session: Session, key: str) -> int:
    row = session.get(Setting, key)
    if row is not None:
        return int(row.value)
    return DEFAULTS[key]


def set_setting(session: Session, key: str, value: int) -> None:
    row = session.get(Setting, key)
    if row is None:
        row = Setting(key=key, value=str(value))
    else:
        row.value = str(value)
    session.add(row)
    session.commit()
