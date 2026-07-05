from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db import get_session
from app.models import Company, Role, RoleStatus, TaskItem, TaskType, utcnow
from app.timers import is_fresh_posting, today_local

router = APIRouter(tags=["roles"])


class RoleCreate(BaseModel):
    title: str
    url: Optional[str] = None
    location: Optional[str] = None
    date_posted: Optional[date] = None
    date_applied: Optional[date] = None
    source: Optional[str] = None
    resume_version: Optional[str] = None
    status: RoleStatus = RoleStatus.OPEN_NOT_APPLIED
    notes: str = ""


class RolePatch(BaseModel):
    model_config = {"extra": "forbid"}
    title: Optional[str] = None
    url: Optional[str] = None
    location: Optional[str] = None
    date_posted: Optional[date] = None
    date_applied: Optional[date] = None
    source: Optional[str] = None
    resume_version: Optional[str] = None
    status: Optional[RoleStatus] = None
    notes: Optional[str] = None


def role_view(role: Role, today: Optional[date] = None) -> dict:
    today = today or today_local()
    return {**role.model_dump(),
            "fresh": is_fresh_posting(role.date_posted, role.date_applied, today)}


@router.post("/companies/{company_id}/roles", status_code=201)
def create_role(company_id: int, body: RoleCreate,
                session: Session = Depends(get_session)):
    if session.get(Company, company_id) is None:
        raise HTTPException(404, "company not found")
    role = Role(company_id=company_id, **body.model_dump())
    session.add(role)
    session.commit()
    session.refresh(role)
    return role_view(role)


@router.get("/companies/{company_id}/roles")
def list_roles(company_id: int, session: Session = Depends(get_session)):
    roles = session.exec(select(Role).where(Role.company_id == company_id)).all()
    today = today_local()
    return [role_view(r, today) for r in roles]


@router.patch("/roles/{role_id}")
def patch_role(role_id: int, body: RolePatch, session: Session = Depends(get_session)):
    role = session.get(Role, role_id)
    if role is None:
        raise HTTPException(404, "role not found")
    data = body.model_dump(exclude_unset=True)
    became_rejected = (data.get("status") == RoleStatus.REJECTED
                       and role.status != RoleStatus.REJECTED)
    for k, v in data.items():
        setattr(role, k, v)
    role.updated_at = utcnow()
    if became_rejected:
        session.add(TaskItem(type=TaskType.REJECTION_REPLY, entity_type="role",
                             entity_id=role_id, due_date=today_local(),
                             note=f"Send keep-me-in-mind reply (template B5): {role.title}"))
    session.add(role)
    session.commit()
    session.refresh(role)
    return role_view(role)


@router.delete("/roles/{role_id}", status_code=204)
def delete_role(role_id: int, session: Session = Depends(get_session)):
    role = session.get(Role, role_id)
    if role is None:
        raise HTTPException(404, "role not found")
    session.delete(role)
    session.commit()
