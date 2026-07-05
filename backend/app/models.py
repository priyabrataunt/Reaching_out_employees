from datetime import date, datetime, timezone
from enum import Enum
from typing import Optional

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Tier(str, Enum):
    T1 = "T1"
    T2 = "T2"
    BENCH = "bench"


class CompanyStatus(str, Enum):
    RESEARCHING = "researching"
    ACTIVE = "active"
    INTERVIEWING = "interviewing"
    OFFER = "offer"
    REJECTED = "rejected"
    BENCHED = "benched"
    DROPPED = "dropped"


class Sponsorship(str, Enum):
    VERIFIED = "verified"
    LIKELY = "likely"
    UNVERIFIED = "unverified"
    DOES_NOT_SPONSOR = "does_not_sponsor"
    CAP_EXEMPT = "cap_exempt"


class SizeBand(str, Enum):
    XS = "1-49"
    S = "50-249"
    M = "250-999"
    L = "1000-4999"
    XL = "5000+"


class RoleStatus(str, Enum):
    OPEN_NOT_APPLIED = "open_not_applied"
    APPLIED = "applied"
    OA = "oa"
    SCREEN = "screen"
    ONSITE = "onsite"
    OFFER = "offer"
    REJECTED = "rejected"
    CLOSED = "closed"


class ContactType(str, Enum):
    ALUMNI = "alumni"
    ENGINEER = "engineer"
    HIRING_MANAGER = "hiring_manager"
    RECRUITER = "recruiter"
    OTHER = "other"


class Channel(str, Enum):
    LINKEDIN = "linkedin"
    EMAIL = "email"
    OTHER = "other"


class ThreadStatus(str, Enum):
    MESSAGED = "messaged"
    FOLLOWUP_DUE = "followup_due"  # derived-only, never stored
    FOLLOWED_UP = "followed_up"
    REPLIED = "replied"
    NO_RESPONSE = "no_response"
    CLOSED = "closed"


class Outcome(str, Enum):
    CALL_BOOKED = "call_booked"
    REFERRAL_ASKED = "referral_asked"
    REFERRED = "referred"
    DECLINED = "declined"


class TaskType(str, Enum):
    RECHECK = "recheck"
    REJECTION_REPLY = "rejection_reply"
    CUSTOM = "custom"


class Company(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    website: Optional[str] = None
    careers_url: Optional[str] = None
    theme_tags: str = ""  # comma-separated
    tier: Tier = Tier.BENCH
    status: CompanyStatus = CompanyStatus.RESEARCHING
    hq_location: Optional[str] = None
    size_band: Optional[SizeBand] = None
    sponsorship_status: Sponsorship = Sponsorship.UNVERIFIED
    sponsorship_evidence_url: Optional[str] = None
    sponsorship_note: Optional[str] = None
    recheck_date: Optional[date] = None
    notes: str = ""
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class Role(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="company.id", index=True)
    title: str
    url: Optional[str] = None
    location: Optional[str] = None
    date_posted: Optional[date] = None
    date_applied: Optional[date] = None
    source: Optional[str] = None
    resume_version: Optional[str] = None
    status: RoleStatus = RoleStatus.OPEN_NOT_APPLIED
    notes: str = ""
    updated_at: datetime = Field(default_factory=utcnow)


class Contact(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="company.id", index=True)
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


class Thread(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    contact_id: int = Field(foreign_key="contact.id", index=True)
    role_id: Optional[int] = Field(default=None, foreign_key="role.id")
    channel: Channel = Channel.LINKEDIN
    template_id: Optional[int] = Field(default=None, foreign_key="template.id")
    hook_text: str = ""
    body_snapshot: str = ""
    sent_at: datetime = Field(default_factory=utcnow)
    followup_sent_at: Optional[datetime] = None
    replied_at: Optional[datetime] = None
    outcome: Optional[Outcome] = None
    status: ThreadStatus = ThreadStatus.MESSAGED


class Template(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    audience_type: ContactType = ContactType.OTHER
    body: str = ""
    variables: str = ""  # comma-separated


class TaskItem(SQLModel, table=True):
    __tablename__ = "task"
    id: Optional[int] = Field(default=None, primary_key=True)
    type: TaskType = TaskType.CUSTOM
    entity_type: Optional[str] = None  # "company" | "role" | "contact"
    entity_id: Optional[int] = None
    due_date: Optional[date] = None
    done: bool = False
    note: str = ""


class Setting(SQLModel, table=True):
    key: str = Field(primary_key=True)
    value: str
