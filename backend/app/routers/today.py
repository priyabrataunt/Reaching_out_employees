from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db import get_session
from app.models import (
    Company, Contact, Outcome, Role, RoleStatus, TaskItem, TaskType, Thread,
    ThreadStatus, utcnow,
)
from app.routers.roles import role_view
from app.routers.threads import thread_view
from app.settings import get_setting, set_setting
from app.timers import today_local

router = APIRouter(tags=["today"])

INTERVIEW_STATUSES = (RoleStatus.OA, RoleStatus.SCREEN, RoleStatus.ONSITE,
                      RoleStatus.OFFER)


class SettingsBody(BaseModel):
    followup_days: Optional[int] = None
    weekly_goal: Optional[int] = None
    weekly_warn: Optional[int] = None


class TaskPatch(BaseModel):
    done: Optional[bool] = None
    note: Optional[str] = None


@router.get("/today")
def today(session: Session = Depends(get_session)):
    today_ = today_local()
    followup_days = get_setting(session, "followup_days")
    weekly_goal = get_setting(session, "weekly_goal")
    weekly_warn = get_setting(session, "weekly_warn")

    companies = {c.id: c for c in session.exec(select(Company)).all()}
    contacts = {c.id: c for c in session.exec(select(Contact)).all()}

    # 1. follow-ups due
    followups = []
    for t in session.exec(select(Thread)).all():
        v = thread_view(t, session, today_, followup_days)
        if v["status"] == ThreadStatus.FOLLOWUP_DUE:
            contact = contacts[t.contact_id]
            v["contact_name"] = contact.name
            v["company_name"] = companies[contact.company_id].name
            followups.append(v)
    followups.sort(key=lambda v: v["followup_due"])

    # 2. fresh postings (<=48h, not applied)
    fresh = []
    for r in session.exec(select(Role)).all():
        v = role_view(r, today_)
        if v["fresh"]:
            v["company_name"] = companies[r.company_id].name
            fresh.append(v)

    # 3. weekly outreach progress (threads sent since Monday, local)
    monday = today_ - timedelta(days=today_.weekday())
    monday_dt = datetime(monday.year, monday.month, monday.day)
    sent_this_week = len(session.exec(
        select(Thread).where(Thread.sent_at >= monday_dt)).all())
    warning = None
    if sent_this_week > weekly_warn:
        warning = f"{sent_this_week} sends this week — quality over spray."

    # 4 + 5. due tasks
    def _tasks(kind: TaskType):
        return session.exec(
            select(TaskItem).where(TaskItem.type == kind,
                                   TaskItem.done == False,  # noqa: E712
                                   TaskItem.due_date <= today_)).all()

    # funnel — rolling 28 days
    cutoff = utcnow() - timedelta(days=28)
    window = session.exec(select(Thread).where(Thread.sent_at >= cutoff)).all()
    sends = len(window)
    replies = len([t for t in window if t.replied_at is not None])
    referrals = len([t for t in window if t.outcome == Outcome.REFERRED])
    interviews = len(session.exec(
        select(Role).where(Role.status.in_(INTERVIEW_STATUSES))).all())

    return {
        "followups_due": followups,
        "fresh_postings": fresh,
        "weekly": {"sent": sent_this_week, "goal": weekly_goal, "warning": warning},
        "rechecks_due": _tasks(TaskType.RECHECK),
        "rejection_replies": _tasks(TaskType.REJECTION_REPLY),
        "funnel": {
            "sends": sends, "replies": replies, "referrals": referrals,
            "interviews": interviews,
            "reply_rate": round(100 * replies / sends, 1) if sends else 0.0,
        },
    }


@router.patch("/tasks/{task_id}")
def patch_task(task_id: int, body: TaskPatch, session: Session = Depends(get_session)):
    task = session.get(TaskItem, task_id)
    if task is None:
        raise HTTPException(404, "task not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(task, k, v)
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


@router.get("/settings")
def get_settings(session: Session = Depends(get_session)):
    return {k: get_setting(session, k)
            for k in ("followup_days", "weekly_goal", "weekly_warn")}


@router.put("/settings")
def put_settings(body: SettingsBody, session: Session = Depends(get_session)):
    data = body.model_dump(exclude_unset=True)
    if "followup_days" in data and not 5 <= data["followup_days"] <= 7:
        raise HTTPException(422, "followup_days must be 5-7 (playbook rule)")
    for k, v in data.items():
        set_setting(session, k, v)
    return {k: get_setting(session, k)
            for k in ("followup_days", "weekly_goal", "weekly_warn")}
