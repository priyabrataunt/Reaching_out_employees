from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, func, select

from app.db import get_session
from app.models import (
    Company, CompanyStatus, Contact, Role, SizeBand, Sponsorship, TaskItem,
    TaskType, Tier, utcnow,
)
from app.timers import today_local

router = APIRouter(prefix="/companies", tags=["companies"])

BLOCKED_IN_TIERS = {Sponsorship.UNVERIFIED, Sponsorship.DOES_NOT_SPONSOR}
VERIFY_SOURCES = [
    "https://www.uscis.gov/tools/reports-and-studies/h-1b-employer-data-hub",
    "https://h1bdata.info", "https://h1bgrader.com", "https://www.myvisajobs.com",
]


class CompanyCreate(BaseModel):
    name: str
    website: Optional[str] = None
    careers_url: Optional[str] = None
    theme_tags: str = ""
    tier: Tier = Tier.BENCH
    status: CompanyStatus = CompanyStatus.RESEARCHING
    hq_location: Optional[str] = None
    size_band: Optional[SizeBand] = None
    sponsorship_status: Sponsorship = Sponsorship.UNVERIFIED
    sponsorship_evidence_url: Optional[str] = None
    sponsorship_note: Optional[str] = None
    recheck_date: Optional[date] = None
    notes: str = ""


class CompanyPatch(BaseModel):
    model_config = {"extra": "forbid"}
    name: Optional[str] = None
    website: Optional[str] = None
    careers_url: Optional[str] = None
    theme_tags: Optional[str] = None
    tier: Optional[Tier] = None
    status: Optional[CompanyStatus] = None
    hq_location: Optional[str] = None
    size_band: Optional[SizeBand] = None
    sponsorship_status: Optional[Sponsorship] = None
    sponsorship_evidence_url: Optional[str] = None
    sponsorship_note: Optional[str] = None
    recheck_date: Optional[date] = None
    notes: Optional[str] = None


class MoveBody(BaseModel):
    tier: Tier


def _gate_tier(tier: Tier, sponsorship: Sponsorship) -> None:
    if tier in (Tier.T1, Tier.T2) and sponsorship in BLOCKED_IN_TIERS:
        raise HTTPException(422, detail={
            "error": "verify_sponsorship_first",
            "message": "Verify sponsorship before adding to Tier 1/2.",
            "sources": VERIFY_SOURCES,
        })


def company_warnings(session: Session, company: Company) -> list[str]:
    warnings: list[str] = []
    t1 = session.exec(select(func.count()).select_from(Company)
                      .where(Company.tier == Tier.T1)).one()
    t2 = session.exec(select(func.count()).select_from(Company)
                      .where(Company.tier == Tier.T2)).one()
    if t1 > 5:
        warnings.append(f"Tier 1 has {t1} companies (max 5) — your focus is diluting.")
    if t2 > 25:
        warnings.append(f"Tier 2 has {t2} companies (max 25) — your focus is diluting.")
    if company.size_band == SizeBand.XS and company.sponsorship_status != Sponsorship.VERIFIED:
        warnings.append("small startup — confirm sponsorship before investing effort.")
    return warnings


def _get_or_404(session: Session, company_id: int) -> Company:
    company = session.get(Company, company_id)
    if company is None:
        raise HTTPException(404, "company not found")
    return company


@router.get("")
def list_companies(tier: Optional[Tier] = None, status: Optional[CompanyStatus] = None,
                   q: Optional[str] = None, session: Session = Depends(get_session)):
    stmt = select(Company)
    if tier:
        stmt = stmt.where(Company.tier == tier)
    if status:
        stmt = stmt.where(Company.status == status)
    if q:
        stmt = stmt.where(func.lower(Company.name).contains(q.lower()))
    return session.exec(stmt.order_by(Company.tier, Company.name)).all()


@router.post("", status_code=201)
def create_company(body: CompanyCreate, session: Session = Depends(get_session)):
    _gate_tier(body.tier, body.sponsorship_status)
    company = Company(**body.model_dump())
    session.add(company)
    session.commit()
    session.refresh(company)
    return {"company": company, "warnings": company_warnings(session, company)}


@router.get("/{company_id}")
def get_company(company_id: int, session: Session = Depends(get_session)):
    company = _get_or_404(session, company_id)
    roles = session.exec(select(Role).where(Role.company_id == company_id)).all()
    contacts = session.exec(select(Contact).where(Contact.company_id == company_id)).all()
    return {"company": company, "roles": roles, "contacts": contacts,
            "warnings": company_warnings(session, company)}


@router.patch("/{company_id}")
def patch_company(company_id: int, body: CompanyPatch,
                  session: Session = Depends(get_session)):
    company = _get_or_404(session, company_id)
    data = body.model_dump(exclude_unset=True)
    new_tier = data.get("tier", company.tier)
    new_sponsor = data.get("sponsorship_status", company.sponsorship_status)
    _gate_tier(Tier(new_tier), Sponsorship(new_sponsor))
    for k, v in data.items():
        setattr(company, k, v)
    company.updated_at = utcnow()
    session.add(company)
    session.commit()
    session.refresh(company)
    return {"company": company, "warnings": company_warnings(session, company)}


@router.post("/{company_id}/move")
def move_company(company_id: int, body: MoveBody,
                 session: Session = Depends(get_session)):
    company = _get_or_404(session, company_id)
    _gate_tier(body.tier, company.sponsorship_status)
    company.tier = body.tier
    if body.tier == Tier.BENCH:
        company.status = CompanyStatus.BENCHED
        company.recheck_date = today_local() + timedelta(days=30)
        session.add(TaskItem(type=TaskType.RECHECK, entity_type="company",
                             entity_id=company_id, due_date=company.recheck_date,
                             note=f"Monthly recheck: {company.name}"))
    company.updated_at = utcnow()
    session.add(company)
    session.commit()
    session.refresh(company)
    return {"company": company, "warnings": company_warnings(session, company)}


@router.delete("/{company_id}", status_code=204)
def delete_company(company_id: int, session: Session = Depends(get_session)):
    session.delete(_get_or_404(session, company_id))
    session.commit()
