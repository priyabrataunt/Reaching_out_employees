from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db import get_session
from app.models import Channel, Contact, Outcome, Thread, ThreadStatus, utcnow
from app.settings import get_setting
from app.timers import close_due, derive_thread_status, followup_due, today_local

router = APIRouter(prefix="/threads", tags=["threads"])

OPEN_STATUSES = (ThreadStatus.MESSAGED, ThreadStatus.FOLLOWED_UP)


class ThreadCreate(BaseModel):
    contact_id: int
    role_id: Optional[int] = None
    channel: Channel = Channel.LINKEDIN
    template_id: Optional[int] = None
    hook_text: str = ""
    body_snapshot: str = ""


class ReplyBody(BaseModel):
    outcome: Optional[Outcome] = None


def thread_view(thread: Thread, session: Session, today: Optional[date] = None,
                followup_days: Optional[int] = None) -> dict:
    today = today or today_local()
    if followup_days is None:
        followup_days = get_setting(session, "followup_days")
    derived = derive_thread_status(
        sent_at=thread.sent_at, followup_sent_at=thread.followup_sent_at,
        replied_at=thread.replied_at, stored_status=thread.status,
        today=today, followup_days=followup_days)
    if derived == ThreadStatus.NO_RESPONSE and thread.status != ThreadStatus.NO_RESPONSE:
        thread.status = ThreadStatus.NO_RESPONSE
        session.add(thread)
        session.commit()
        session.refresh(thread)
    return {
        **thread.model_dump(mode="json"),
        "status": derived,
        "followup_due": followup_due(thread.sent_at, followup_days).isoformat(),
        "close_due": (close_due(thread.followup_sent_at).isoformat()
                      if thread.followup_sent_at else None),
    }


def _get_or_404(session: Session, thread_id: int) -> Thread:
    thread = session.get(Thread, thread_id)
    if thread is None:
        raise HTTPException(404, "thread not found")
    return thread


@router.post("", status_code=201)
def create_thread(body: ThreadCreate, force: bool = False,
                  session: Session = Depends(get_session)):
    contact = session.get(Contact, body.contact_id)
    if contact is None:
        raise HTTPException(404, "contact not found")
    if not force:
        prior = session.exec(
            select(Thread).where(Thread.contact_id == body.contact_id,
                                 Thread.role_id == body.role_id)
        ).first()
        if prior is not None:
            raise HTTPException(409, detail={
                "error": "duplicate_ask",
                "message": "You already have a thread with this person for this ask. "
                           "Never message the same person twice with the same ask.",
                "prior_thread": prior.model_dump(mode="json"),
            })
    thread = Thread(**body.model_dump())
    session.add(thread)
    contact.status = "messaged"
    session.add(contact)
    session.commit()
    session.refresh(thread)
    return thread_view(thread, session)


@router.get("")
def list_threads(due_only: bool = False, session: Session = Depends(get_session)):
    threads = session.exec(select(Thread).order_by(Thread.sent_at.desc())).all()
    today = today_local()
    followup_days = get_setting(session, "followup_days")
    views = [thread_view(t, session, today, followup_days) for t in threads]
    if due_only:
        views = [v for v in views if v["status"] == ThreadStatus.FOLLOWUP_DUE]
    return views


@router.get("/{thread_id}")
def get_thread(thread_id: int, session: Session = Depends(get_session)):
    return thread_view(_get_or_404(session, thread_id), session)


@router.post("/{thread_id}/followup")
def log_followup(thread_id: int, session: Session = Depends(get_session)):
    thread = _get_or_404(session, thread_id)
    if thread.followup_sent_at is not None:
        raise HTTPException(409, detail={
            "error": "duplicate_followup",
            "message": "One follow-up per thread — after that, move on (playbook rule)."})
    if thread.replied_at is not None or thread.status not in OPEN_STATUSES:
        raise HTTPException(409, detail={"error": "thread_not_open"})
    thread.followup_sent_at = utcnow()
    thread.status = ThreadStatus.FOLLOWED_UP
    session.add(thread)
    session.commit()
    session.refresh(thread)
    return thread_view(thread, session)


@router.post("/{thread_id}/reply")
def log_reply(thread_id: int, body: ReplyBody,
              session: Session = Depends(get_session)):
    thread = _get_or_404(session, thread_id)
    thread.replied_at = utcnow()
    thread.status = ThreadStatus.REPLIED
    thread.outcome = body.outcome
    session.add(thread)
    session.commit()
    session.refresh(thread)
    return thread_view(thread, session)
