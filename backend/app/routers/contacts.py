from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, func, select

from app.db import get_session
from app.models import Company, Contact, ContactType

router = APIRouter(tags=["contacts"])

CONTACT_PRIORITY = {
    ContactType.ALUMNI: 0,
    ContactType.ENGINEER: 1,
    ContactType.HIRING_MANAGER: 2,
    ContactType.OTHER: 3,
    ContactType.RECRUITER: 4,
}


class ContactCreate(BaseModel):
    name: str
    position: Optional[str] = None
    type: ContactType = ContactType.OTHER
    linkedin_url: Optional[str] = None
    email: Optional[str] = None
    same_school: bool = False
    former_intl_student: bool = False
    source: Optional[str] = None
    status: str = "to_contact"
    notes: str = ""


class ContactPatch(BaseModel):
    model_config = {"extra": "forbid"}
    name: Optional[str] = None
    position: Optional[str] = None
    type: Optional[ContactType] = None
    linkedin_url: Optional[str] = None
    email: Optional[str] = None
    same_school: Optional[bool] = None
    former_intl_student: Optional[bool] = None
    source: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None


@router.post("/companies/{company_id}/contacts", status_code=201)
def create_contact(company_id: int, body: ContactCreate,
                   session: Session = Depends(get_session)):
    if session.get(Company, company_id) is None:
        raise HTTPException(404, "company not found")
    contact = Contact(company_id=company_id, **body.model_dump())
    session.add(contact)
    session.commit()
    session.refresh(contact)
    n = session.exec(select(func.count()).select_from(Contact)
                     .where(Contact.company_id == company_id)).one()
    warnings = []
    if n >= 20:
        warnings.append(f"{n} contacts — 20 is a ceiling even for large companies.")
    elif n > 5:
        warnings.append(f"{n} contacts here — typical is 3-5 before moving on.")
    return {"contact": contact, "warnings": warnings}


@router.get("/companies/{company_id}/contacts")
def list_contacts(company_id: int, session: Session = Depends(get_session)):
    contacts = session.exec(select(Contact)
                            .where(Contact.company_id == company_id)).all()
    return sorted(contacts,
                  key=lambda c: (CONTACT_PRIORITY[c.type], not c.same_school, c.name))


@router.patch("/contacts/{contact_id}")
def patch_contact(contact_id: int, body: ContactPatch,
                  session: Session = Depends(get_session)):
    contact = session.get(Contact, contact_id)
    if contact is None:
        raise HTTPException(404, "contact not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(contact, k, v)
    session.add(contact)
    session.commit()
    session.refresh(contact)
    return contact


@router.delete("/contacts/{contact_id}", status_code=204)
def delete_contact(contact_id: int, session: Session = Depends(get_session)):
    contact = session.get(Contact, contact_id)
    if contact is None:
        raise HTTPException(404, "contact not found")
    session.delete(contact)
    session.commit()
