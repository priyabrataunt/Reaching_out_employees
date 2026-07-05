import re
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db import get_session
from app.models import ContactType, Template

router = APIRouter(prefix="/templates", tags=["templates"])


class TemplateCreate(BaseModel):
    name: str
    audience_type: ContactType = ContactType.OTHER
    body: str = ""
    variables: str = ""


class TemplatePatch(BaseModel):
    model_config = {"extra": "forbid"}
    name: Optional[str] = None
    audience_type: Optional[ContactType] = None
    body: Optional[str] = None
    variables: Optional[str] = None


class FillBody(BaseModel):
    variables: dict[str, str] = {}


def _get_or_404(session: Session, template_id: int) -> Template:
    template = session.get(Template, template_id)
    if template is None:
        raise HTTPException(404, "template not found")
    return template


@router.get("")
def list_templates(session: Session = Depends(get_session)):
    return session.exec(select(Template)).all()


@router.post("", status_code=201)
def create_template(body: TemplateCreate, session: Session = Depends(get_session)):
    template = Template(**body.model_dump())
    session.add(template)
    session.commit()
    session.refresh(template)
    return template


@router.patch("/{template_id}")
def patch_template(template_id: int, body: TemplatePatch,
                   session: Session = Depends(get_session)):
    template = _get_or_404(session, template_id)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(template, k, v)
    session.add(template)
    session.commit()
    session.refresh(template)
    return template


@router.delete("/{template_id}", status_code=204)
def delete_template(template_id: int, session: Session = Depends(get_session)):
    session.delete(_get_or_404(session, template_id))
    session.commit()


@router.post("/{template_id}/fill")
def fill_template(template_id: int, body: FillBody,
                  session: Session = Depends(get_session)):
    template = _get_or_404(session, template_id)
    text = template.body
    for key, value in body.variables.items():
        text = text.replace("{" + key + "}", value)
    missing = sorted(set(re.findall(r"\{([a-zA-Z_]+)\}", text)))
    return {"body": text, "missing": missing}
