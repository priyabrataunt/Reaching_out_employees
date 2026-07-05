# Runway MVP (Week 1, P0) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Week-1 MVP of Runway — a single-user referral/outreach tracker with FastAPI + SQLite backend, React/Vite/Tailwind frontend, seeded from the PRD's Appendix A/B, centered on the follow-up timer engine and Today view.

**Architecture:** A FastAPI REST backend (SQLModel over SQLite) exposes CRUD for companies/roles/contacts/threads/templates plus a `/today` aggregation endpoint. All due-date logic is derived at read time by pure functions in `app/timers.py` (no workers). A React SPA consumes the API: Today view, Companies table, Company detail with outreach logging.

**Tech Stack:** Python 3.11+, FastAPI, SQLModel, SQLite, pytest, httpx (TestClient) · React 18 + Vite + Tailwind v4 + react-router-dom, vitest.

## Global Constraints (from PRD)

- The app **never sends messages** — log-and-draft only (Risk R1). No LinkedIn automation of any kind.
- Follow-up default **6 days** (configurable 5–7); close-out **7 days** after follow-up; **exactly one follow-up per thread** — the API must not offer a second.
- Sponsorship enum exactly: `verified | likely | unverified | does_not_sponsor | cap_exempt`. A company **cannot enter Tier 1/2 while `unverified`** (hard block, HTTP 422).
- Tier guardrail **warnings** (not blocks): Tier 1 > 5, Tier 2 > 25 → "your focus is diluting".
- Size band `1-49` ⇒ "small startup — confirm sponsorship before investing effort" flag.
- Dedup guard: same contact + same role/ask ⇒ hard warning (HTTP 409 with prior thread); override only via explicit `force=true`.
- Weekly outreach goal 5–8; gentle warning above **15/week** ("quality over spray").
- Fresh posting = `today − date_posted ≤ 2 days` and not applied.
- Bench move auto-creates a **+30-day recheck** task. Role → rejected auto-creates a rejection-reply task (template B5 nudge).
- Timezone for "today": **America/Chicago**.
- Single user, no auth in v1. SQLite file `runway.db` (env-overridable for tests).

## File Structure

```
Reaching-out-employees/
├── PRD-runway-outreach-tracker.md      (existing)
├── .gitignore
├── README.md                           (Task 12)
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py            # FastAPI app, CORS, router mounting, init_db
│   │   ├── db.py              # engine, init_db(), get_session()
│   │   ├── models.py          # SQLModel tables + all enums
│   │   ├── timers.py          # pure date-derivation functions (core logic)
│   │   ├── settings.py        # get_setting/set_setting helpers with defaults
│   │   ├── seed.py            # python -m app.seed → Appendix A + B data
│   │   └── routers/
│   │       ├── __init__.py
│   │       ├── companies.py   # CRUD + tier gate + warnings + bench move
│   │       ├── roles.py       # CRUD + freshness + rejection task
│   │       ├── contacts.py    # CRUD + priority sort + soft cap
│   │       ├── threads.py     # create w/ dedup, followup, reply, list w/ derived state
│   │       ├── templates.py   # CRUD + fill
│   │       └── today.py       # dashboard aggregation + funnel + settings
│   └── tests/
│       ├── conftest.py        # in-memory DB + TestClient fixtures
│       ├── test_health.py
│       ├── test_models.py
│       ├── test_timers.py
│       ├── test_companies.py
│       ├── test_roles.py
│       ├── test_contacts.py
│       ├── test_threads.py
│       ├── test_templates.py
│       └── test_today.py
└── frontend/
    ├── package.json, vite.config.js, index.html
    └── src/
        ├── main.jsx, App.jsx, index.css
        ├── api.js             # fetch helpers → http://localhost:8000
        ├── lib/format.js      # date/due formatting (+ vitest test)
        ├── lib/format.test.js
        ├── components/Badge.jsx
        └── pages/Today.jsx, Companies.jsx, CompanyDetail.jsx
```

---

### Task 1: Repo + backend scaffold + health endpoint

**Files:**
- Create: `.gitignore`, `backend/requirements.txt`, `backend/app/__init__.py`, `backend/app/main.py`, `backend/tests/test_health.py`, `backend/tests/__init__.py`

**Interfaces:**
- Produces: FastAPI `app` object importable as `from app.main import app`; `GET /health` → `{"status": "ok"}`.

- [ ] **Step 1: git init + .gitignore + first commit of the PRD**

```bash
cd /Users/priyabrata/Developer/Reaching-out-employees
git init -b main
```

Create `.gitignore`:

```
__pycache__/
*.pyc
.venv/
runway.db
node_modules/
dist/
.DS_Store
```

```bash
git add PRD-runway-outreach-tracker.md .gitignore docs/
git commit -m "chore: add PRD and implementation plan"
```

- [ ] **Step 2: Python env + deps**

Create `backend/requirements.txt`:

```
fastapi>=0.115
sqlmodel>=0.0.22
uvicorn[standard]>=0.30
httpx>=0.27
pytest>=8.0
```

```bash
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Expected: all packages install without error.

- [ ] **Step 3: Write the failing test** — `backend/tests/test_health.py`:

```python
from fastapi.testclient import TestClient
from app.main import app


def test_health():
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
```

Also create empty `backend/app/__init__.py` and `backend/tests/__init__.py`.

- [ ] **Step 4: Run test to verify it fails**

Run: `cd backend && .venv/bin/python -m pytest tests/test_health.py -v`
Expected: FAIL (ModuleNotFoundError / app.main missing).

- [ ] **Step 5: Minimal implementation** — `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Runway")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}
```

- [ ] **Step 6: Run test to verify it passes**

Run: `cd backend && .venv/bin/python -m pytest tests/test_health.py -v`
Expected: 1 passed.

- [ ] **Step 7: Commit**

```bash
git add backend && git commit -m "feat: FastAPI scaffold with health endpoint"
```

---

### Task 2: Data model + DB session + test fixtures

**Files:**
- Create: `backend/app/models.py`, `backend/app/db.py`, `backend/app/settings.py`, `backend/tests/conftest.py`, `backend/tests/test_models.py`
- Modify: `backend/app/main.py` (init_db on startup)

**Interfaces:**
- Produces: SQLModel tables `Company`, `Role`, `Contact`, `Thread`, `Template`, `TaskItem`, `Setting`; enums `Tier, CompanyStatus, Sponsorship, SizeBand, RoleStatus, ContactType, Channel, ThreadStatus, Outcome, TaskType`; `db.get_session` FastAPI dependency; `db.init_db()`; `settings.get_setting(session, key)` with defaults `followup_days=6, weekly_goal=8, weekly_warn=15`; pytest fixtures `session` and `client` (in-memory DB, dependency override).

- [ ] **Step 1: Write the failing test** — `backend/tests/test_models.py`:

```python
from app.models import (
    Company, Contact, Role, Thread, Template, TaskItem,
    Tier, Sponsorship, CompanyStatus, RoleStatus, ContactType,
    Channel, ThreadStatus, TaskType,
)
from app.settings import get_setting


def test_create_company_defaults(session):
    c = Company(name="Decagon")
    session.add(c)
    session.commit()
    session.refresh(c)
    assert c.id is not None
    assert c.tier == Tier.BENCH
    assert c.status == CompanyStatus.RESEARCHING
    assert c.sponsorship_status == Sponsorship.UNVERIFIED


def test_full_graph_links(session):
    c = Company(name="Notion", tier=Tier.T2, sponsorship_status=Sponsorship.VERIFIED)
    session.add(c)
    session.commit()
    role = Role(company_id=c.id, title="SWE New Grad AI", url="https://x")
    person = Contact(company_id=c.id, name="Ada", type=ContactType.ALUMNI)
    session.add(role)
    session.add(person)
    session.commit()
    t = Thread(contact_id=person.id, role_id=role.id, channel=Channel.LINKEDIN,
               body_snapshot="hi")
    session.add(t)
    session.commit()
    session.refresh(t)
    assert t.status == ThreadStatus.MESSAGED
    assert t.sent_at is not None


def test_settings_defaults(session):
    assert get_setting(session, "followup_days") == 6
    assert get_setting(session, "weekly_goal") == 8
    assert get_setting(session, "weekly_warn") == 15
```

- [ ] **Step 2: conftest** — `backend/tests/conftest.py`:

```python
import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool

from app.db import get_session
from app.main import app


@pytest.fixture()
def session():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


@pytest.fixture()
def client(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()
```

- [ ] **Step 3: Run test to verify it fails**

Run: `cd backend && .venv/bin/python -m pytest tests/test_models.py -v`
Expected: FAIL (ImportError: app.models).

- [ ] **Step 4: Implement** — `backend/app/models.py`:

```python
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
    FOLLOWUP_DUE = "followup_due"   # derived-only, never stored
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
```

`backend/app/db.py`:

```python
import os

from sqlmodel import Session, SQLModel, create_engine

DB_URL = os.environ.get("RUNWAY_DB", "sqlite:///runway.db")
engine = create_engine(DB_URL, connect_args={"check_same_thread": False})


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
```

`backend/app/settings.py`:

```python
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
```

Modify `backend/app/main.py` — add after `app = FastAPI(...)` block:

```python
from app import models  # noqa: F401  (register tables)
from app.db import init_db


@app.on_event("startup")
def _startup() -> None:
    init_db()
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd backend && .venv/bin/python -m pytest tests/ -v`
Expected: all pass (health + 3 model tests).

- [ ] **Step 6: Commit**

```bash
git add backend && git commit -m "feat: SQLModel schema, DB session, settings helpers"
```

---

### Task 3: Timer engine (pure functions)

**Files:**
- Create: `backend/app/timers.py`, `backend/tests/test_timers.py`

**Interfaces:**
- Produces:
  - `today_local() -> date` — today in America/Chicago.
  - `followup_due(sent_at: datetime, followup_days: int) -> date`
  - `close_due(followup_sent_at: datetime) -> date` — always +7 days.
  - `derive_thread_status(*, sent_at, followup_sent_at, replied_at, stored_status, today, followup_days) -> ThreadStatus`
  - `is_fresh_posting(date_posted: date | None, date_applied: date | None, today: date) -> bool`
- Consumed by: Tasks 5 (roles), 7 (threads), 8 (today).

- [ ] **Step 1: Write the failing tests** — `backend/tests/test_timers.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && .venv/bin/python -m pytest tests/test_timers.py -v`
Expected: FAIL (ImportError: app.timers).

- [ ] **Step 3: Implement** — `backend/app/timers.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && .venv/bin/python -m pytest tests/test_timers.py -v`
Expected: 13 passed.

- [ ] **Step 5: Commit**

```bash
git add backend && git commit -m "feat: timer engine — derived follow-up/close/freshness logic"
```

---

### Task 4: Companies API (CRUD + sponsorship gate + tier warnings + bench move)

**Files:**
- Create: `backend/app/routers/__init__.py`, `backend/app/routers/companies.py`, `backend/tests/test_companies.py`
- Modify: `backend/app/main.py` (mount router)

**Interfaces:**
- Consumes: models, `get_session` (Task 2).
- Produces:
  - `GET /companies?tier=&status=&q=` → `[Company]`
  - `POST /companies` body=Company fields → 201 `{"company": {...}, "warnings": [str]}`; 422 `{"detail": {"error": "verify_sponsorship_first", ...}}` when tier T1/T2 with sponsorship `unverified` or `does_not_sponsor`.
  - `GET /companies/{id}` → `{"company", "roles", "contacts", "warnings"}`
  - `PATCH /companies/{id}` partial body → same envelope as POST.
  - `POST /companies/{id}/move` body `{"tier": "bench"|"T2"|"T1"}` → envelope; moving to bench sets `status=benched`, `recheck_date=today+30`, creates `TaskItem(type=recheck, entity_type="company")`.
  - `DELETE /companies/{id}` → 204.
  - Helper `company_warnings(session) -> list[str]` reused by PATCH/POST.

- [ ] **Step 1: Write the failing tests** — `backend/tests/test_companies.py`:

```python
from datetime import date, timedelta

from sqlmodel import select

from app.models import Company, Sponsorship, TaskItem, TaskType, Tier


def _mk(client, name, tier="bench", sponsorship="unverified", **kw):
    return client.post("/companies", json={
        "name": name, "tier": tier, "sponsorship_status": sponsorship, **kw})


def test_create_and_list(client):
    r = _mk(client, "Palantir", tier="T1", sponsorship="verified")
    assert r.status_code == 201
    assert r.json()["company"]["name"] == "Palantir"
    assert client.get("/companies").json()[0]["name"] == "Palantir"


def test_unverified_blocked_from_tiers(client):
    r = _mk(client, "Sierra", tier="T2", sponsorship="unverified")
    assert r.status_code == 422
    assert r.json()["detail"]["error"] == "verify_sponsorship_first"


def test_does_not_sponsor_blocked_from_tiers(client):
    r = _mk(client, "NoVisa Inc", tier="T1", sponsorship="does_not_sponsor")
    assert r.status_code == 422


def test_unverified_allowed_on_bench(client):
    assert _mk(client, "Sierra", tier="bench").status_code == 201


def test_tier1_overflow_warns(client):
    for i in range(5):
        assert _mk(client, f"T1-{i}", tier="T1", sponsorship="verified").status_code == 201
    r = _mk(client, "T1-6", tier="T1", sponsorship="verified")
    assert r.status_code == 201
    assert any("diluting" in w for w in r.json()["warnings"])


def test_small_startup_flag(client):
    r = _mk(client, "TinyAI", size_band="1-49")
    assert any("small startup" in w for w in r.json()["warnings"])


def test_patch_gate_applies(client):
    cid = _mk(client, "Harvey").json()["company"]["id"]
    r = client.patch(f"/companies/{cid}", json={"tier": "T2"})
    assert r.status_code == 422
    client.patch(f"/companies/{cid}", json={"sponsorship_status": "verified"})
    assert client.patch(f"/companies/{cid}", json={"tier": "T2"}).status_code == 200


def test_bench_move_creates_recheck(client, session):
    cid = _mk(client, "Writer", tier="T2", sponsorship="likely").json()["company"]["id"]
    r = client.post(f"/companies/{cid}/move", json={"tier": "bench"})
    assert r.status_code == 200
    c = r.json()["company"]
    assert c["status"] == "benched"
    assert c["recheck_date"] == str(date.today() + timedelta(days=30))
    task = session.exec(select(TaskItem).where(TaskItem.type == TaskType.RECHECK)).one()
    assert task.entity_id == cid


def test_search(client):
    _mk(client, "Databricks", tier="T1", sponsorship="verified")
    _mk(client, "Notion")
    hits = client.get("/companies", params={"q": "brick"}).json()
    assert [c["name"] for c in hits] == ["Databricks"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && .venv/bin/python -m pytest tests/test_companies.py -v`
Expected: FAIL (404s — router missing).

- [ ] **Step 3: Implement** — `backend/app/routers/__init__.py` (empty) and `backend/app/routers/companies.py`:

```python
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, func, select

from app.db import get_session
from app.models import (
    Company, CompanyStatus, Contact, Role, Sponsorship, TaskItem, TaskType, Tier,
    utcnow,
)
from app.timers import today_local

router = APIRouter(prefix="/companies", tags=["companies"])

BLOCKED_IN_TIERS = {Sponsorship.UNVERIFIED, Sponsorship.DOES_NOT_SPONSOR}
VERIFY_SOURCES = [
    "https://www.uscis.gov/tools/reports-and-studies/h-1b-employer-data-hub",
    "https://h1bdata.info", "https://h1bgrader.com", "https://www.myvisajobs.com",
]


class CompanyPatch(BaseModel):
    model_config = {"extra": "forbid"}
    name: Optional[str] = None
    website: Optional[str] = None
    careers_url: Optional[str] = None
    theme_tags: Optional[str] = None
    tier: Optional[Tier] = None
    status: Optional[CompanyStatus] = None
    hq_location: Optional[str] = None
    size_band: Optional[str] = None
    sponsorship_status: Optional[Sponsorship] = None
    sponsorship_evidence_url: Optional[str] = None
    sponsorship_note: Optional[str] = None
    recheck_date: Optional[str] = None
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
    if company.size_band == "1-49" and company.sponsorship_status != Sponsorship.VERIFIED:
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
def create_company(body: Company, session: Session = Depends(get_session)):
    _gate_tier(body.tier, body.sponsorship_status)
    body.id = None
    session.add(body)
    session.commit()
    session.refresh(body)
    return {"company": body, "warnings": company_warnings(session, body)}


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
```

Modify `backend/app/main.py` — add:

```python
from app.routers import companies

app.include_router(companies.router)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && .venv/bin/python -m pytest tests/ -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add backend && git commit -m "feat: companies API with sponsorship gate, tier warnings, bench move"
```

---

### Task 5: Roles API (CRUD + freshness + rejection-reply task)

**Files:**
- Create: `backend/app/routers/roles.py`, `backend/tests/test_roles.py`
- Modify: `backend/app/main.py` (mount router)

**Interfaces:**
- Consumes: `is_fresh_posting`, `today_local` (Task 3); models (Task 2).
- Produces:
  - `POST /companies/{cid}/roles` body=Role fields → 201 Role JSON + `"fresh"` bool.
  - `GET /companies/{cid}/roles` → `[{...role, "fresh": bool}]`
  - `PATCH /roles/{id}` partial → same shape; setting `status="rejected"` creates `TaskItem(type=rejection_reply, entity_type="role")`.
  - `DELETE /roles/{id}` → 204.
  - Helper `role_view(role, today) -> dict` (role fields + `fresh`), reused by Task 8's today endpoint.

- [ ] **Step 1: Write the failing tests** — `backend/tests/test_roles.py`:

```python
from datetime import date, timedelta

from sqlmodel import select

from app.models import TaskItem, TaskType


def _company(client, name="Decagon"):
    return client.post("/companies", json={"name": name}).json()["company"]["id"]


def test_create_and_list_roles(client):
    cid = _company(client)
    r = client.post(f"/companies/{cid}/roles", json={
        "title": "Agent SWE New Grad",
        "url": "https://jobs.ashbyhq.com/decagon/x",
        "date_posted": str(date.today() - timedelta(days=1)),
    })
    assert r.status_code == 201
    assert r.json()["fresh"] is True
    roles = client.get(f"/companies/{cid}/roles").json()
    assert len(roles) == 1 and roles[0]["title"] == "Agent SWE New Grad"


def test_stale_posting_not_fresh(client):
    cid = _company(client)
    r = client.post(f"/companies/{cid}/roles", json={
        "title": "SWE", "date_posted": str(date.today() - timedelta(days=10))})
    assert r.json()["fresh"] is False


def test_applied_role_not_fresh(client):
    cid = _company(client)
    r = client.post(f"/companies/{cid}/roles", json={
        "title": "SWE", "date_posted": str(date.today()),
        "date_applied": str(date.today()), "status": "applied"})
    assert r.json()["fresh"] is False


def test_patch_status(client):
    cid = _company(client)
    rid = client.post(f"/companies/{cid}/roles", json={"title": "SWE"}).json()["id"]
    r = client.patch(f"/roles/{rid}", json={"status": "applied",
                                            "date_applied": str(date.today())})
    assert r.status_code == 200 and r.json()["status"] == "applied"


def test_rejection_creates_reply_task(client, session):
    cid = _company(client)
    rid = client.post(f"/companies/{cid}/roles", json={"title": "SWE"}).json()["id"]
    client.patch(f"/roles/{rid}", json={"status": "rejected"})
    task = session.exec(select(TaskItem)
                        .where(TaskItem.type == TaskType.REJECTION_REPLY)).one()
    assert task.entity_id == rid and task.done is False


def test_delete_role(client):
    cid = _company(client)
    rid = client.post(f"/companies/{cid}/roles", json={"title": "SWE"}).json()["id"]
    assert client.delete(f"/roles/{rid}").status_code == 204
    assert client.get(f"/companies/{cid}/roles").json() == []
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && .venv/bin/python -m pytest tests/test_roles.py -v`
Expected: FAIL (404 — router missing).

- [ ] **Step 3: Implement** — `backend/app/routers/roles.py`:

```python
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db import get_session
from app.models import Company, Role, RoleStatus, TaskItem, TaskType, utcnow
from app.timers import is_fresh_posting, today_local

router = APIRouter(tags=["roles"])


class RolePatch(BaseModel):
    model_config = {"extra": "forbid"}
    title: Optional[str] = None
    url: Optional[str] = None
    location: Optional[str] = None
    date_posted: Optional[str] = None
    date_applied: Optional[str] = None
    source: Optional[str] = None
    resume_version: Optional[str] = None
    status: Optional[RoleStatus] = None
    notes: Optional[str] = None


def role_view(role: Role, today=None) -> dict:
    today = today or today_local()
    return {**role.model_dump(),
            "fresh": is_fresh_posting(role.date_posted, role.date_applied, today)}


@router.post("/companies/{company_id}/roles", status_code=201)
def create_role(company_id: int, body: Role, session: Session = Depends(get_session)):
    if session.get(Company, company_id) is None:
        raise HTTPException(404, "company not found")
    body.id = None
    body.company_id = company_id
    session.add(body)
    session.commit()
    session.refresh(body)
    return role_view(body)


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
```

Note: Pydantic coerces ISO date strings in `RolePatch`/`Role` bodies to `date` objects via SQLModel field types; `date_posted`/`date_applied` arrive as strings in PATCH and are set as strings — SQLite accepts ISO strings, but to keep types clean convert in patch: replace the `for k, v in data.items()` loop with:

```python
    from datetime import date as _date
    for k, v in data.items():
        if k in ("date_posted", "date_applied") and isinstance(v, str):
            v = _date.fromisoformat(v)
        setattr(role, k, v)
```

Modify `backend/app/main.py` — extend imports/mounts:

```python
from app.routers import companies, roles

app.include_router(companies.router)
app.include_router(roles.router)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && .venv/bin/python -m pytest tests/ -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add backend && git commit -m "feat: roles API with freshness nudge and rejection-reply task"
```

---

### Task 6: Contacts API (CRUD + priority sort + soft cap)

**Files:**
- Create: `backend/app/routers/contacts.py`, `backend/tests/test_contacts.py`
- Modify: `backend/app/main.py` (mount router)

**Interfaces:**
- Consumes: models (Task 2).
- Produces:
  - `POST /companies/{cid}/contacts` → 201 `{"contact": {...}, "warnings": [str]}` (warning when company now has >20 contacts, reminder at >5).
  - `GET /companies/{cid}/contacts` → `[Contact]` sorted alumni→engineer→hiring_manager→other→recruiter, `same_school` first within type.
  - `PATCH /contacts/{id}`, `DELETE /contacts/{id}`.
  - `CONTACT_PRIORITY: dict[ContactType, int]` importable by frontend-facing docs/tests.

- [ ] **Step 1: Write the failing tests** — `backend/tests/test_contacts.py`:

```python
def _company(client, name="Notion"):
    return client.post("/companies", json={"name": name}).json()["company"]["id"]


def _mk(client, cid, name, type_, same_school=False):
    return client.post(f"/companies/{cid}/contacts", json={
        "name": name, "type": type_, "same_school": same_school})


def test_priority_sort(client):
    cid = _company(client)
    _mk(client, cid, "Rec", "recruiter")
    _mk(client, cid, "Eng", "engineer")
    _mk(client, cid, "Alum", "alumni")
    _mk(client, cid, "HM", "hiring_manager")
    names = [c["name"] for c in client.get(f"/companies/{cid}/contacts").json()]
    assert names == ["Alum", "Eng", "HM", "Rec"]


def test_same_school_first_within_type(client):
    cid = _company(client)
    _mk(client, cid, "OtherAlum", "alumni")
    _mk(client, cid, "MySchool", "alumni", same_school=True)
    names = [c["name"] for c in client.get(f"/companies/{cid}/contacts").json()]
    assert names == ["MySchool", "OtherAlum"]


def test_soft_cap_warnings(client):
    cid = _company(client)
    for i in range(5):
        r = _mk(client, cid, f"C{i}", "engineer")
        assert r.json()["warnings"] == []
    r = _mk(client, cid, "C6", "engineer")
    assert any("typical is 3-5" in w for w in r.json()["warnings"])
    for i in range(14):
        r = _mk(client, cid, f"D{i}", "engineer")
    assert any("ceiling" in w for w in r.json()["warnings"])


def test_patch_and_delete(client):
    cid = _company(client)
    con = _mk(client, cid, "Ada", "engineer").json()["contact"]
    r = client.patch(f"/contacts/{con['id']}", json={"status": "messaged"})
    assert r.status_code == 200 and r.json()["status"] == "messaged"
    assert client.delete(f"/contacts/{con['id']}").status_code == 204
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && .venv/bin/python -m pytest tests/test_contacts.py -v`
Expected: FAIL (404 — router missing).

- [ ] **Step 3: Implement** — `backend/app/routers/contacts.py`:

```python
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
def create_contact(company_id: int, body: Contact,
                   session: Session = Depends(get_session)):
    if session.get(Company, company_id) is None:
        raise HTTPException(404, "company not found")
    body.id = None
    body.company_id = company_id
    session.add(body)
    session.commit()
    session.refresh(body)
    n = session.exec(select(func.count()).select_from(Contact)
                     .where(Contact.company_id == company_id)).one()
    warnings = []
    if n > 20:
        warnings.append(f"{n} contacts — 20 is a ceiling even for large companies.")
    elif n > 5:
        warnings.append(f"{n} contacts here — typical is 3-5 before moving on.")
    return {"contact": body, "warnings": warnings}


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
```

Modify `backend/app/main.py` mounts:

```python
from app.routers import companies, contacts, roles

app.include_router(companies.router)
app.include_router(roles.router)
app.include_router(contacts.router)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && .venv/bin/python -m pytest tests/ -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add backend && git commit -m "feat: contacts API with outreach-priority sort and soft cap"
```

---

### Task 7: Threads API (dedup guard, one follow-up, reply, derived state)

**Files:**
- Create: `backend/app/routers/threads.py`, `backend/tests/test_threads.py`
- Modify: `backend/app/main.py` (mount router)

**Interfaces:**
- Consumes: `derive_thread_status`, `followup_due`, `close_due`, `today_local` (Task 3); `get_setting` (Task 2).
- Produces:
  - `thread_view(thread, today, followup_days) -> dict` — thread fields + `followup_due`, `close_due`, derived `status`. **Persists** `no_response` when derived (read-time auto-close). Reused by Task 9.
  - `POST /threads?force=false` body `{contact_id, role_id?, channel, template_id?, hook_text, body_snapshot}` → 201 thread_view; 409 `{"detail": {"error": "duplicate_ask", "prior_thread": {...}}}` when an existing thread has same contact + same role_id (None==None counts) — unless `force=true`.
  - `POST /threads/{id}/followup` → thread_view; 409 `duplicate_followup` if already followed up, 409 `thread_not_open` if replied/closed. Sets contact.status="messaged" on create.
  - `POST /threads/{id}/reply` body `{"outcome": "referred"|...|null}` → thread_view with status `replied`.
  - `GET /threads?due_only=false` → `[thread_view]` (due_only → only FOLLOWUP_DUE ones).

- [ ] **Step 1: Write the failing tests** — `backend/tests/test_threads.py`:

```python
from datetime import datetime, timedelta

from app.models import Thread, ThreadStatus


def _setup(client, company="Glean"):
    cid = client.post("/companies", json={"name": company}).json()["company"]["id"]
    con = client.post(f"/companies/{cid}/contacts",
                      json={"name": "Ada", "type": "engineer"}).json()["contact"]
    role = client.post(f"/companies/{cid}/roles", json={"title": "FDE"}).json()
    return cid, con["id"], role["id"]


def _send(client, contact_id, role_id=None, force=False):
    return client.post(f"/threads?force={str(force).lower()}", json={
        "contact_id": contact_id, "role_id": role_id, "channel": "linkedin",
        "hook_text": "loved the eval blog post", "body_snapshot": "hi..."})


def test_create_thread_starts_timer(client):
    _, con, role = _setup(client)
    r = _send(client, con, role)
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "messaged"
    assert body["followup_due"] is not None
    assert body["close_due"] is None


def test_dedup_same_role_blocked(client):
    _, con, role = _setup(client)
    _send(client, con, role)
    r = _send(client, con, role)
    assert r.status_code == 409
    assert r.json()["detail"]["error"] == "duplicate_ask"
    assert r.json()["detail"]["prior_thread"]["contact_id"] == con


def test_dedup_no_role_ask_blocked(client):
    _, con, _ = _setup(client)
    _send(client, con, None)
    assert _send(client, con, None).status_code == 409


def test_new_role_is_new_thread(client):
    cid, con, role = _setup(client)
    _send(client, con, role)
    role2 = client.post(f"/companies/{cid}/roles", json={"title": "SWE"}).json()
    assert _send(client, con, role2["id"]).status_code == 201


def test_force_overrides_dedup(client):
    _, con, role = _setup(client)
    _send(client, con, role)
    assert _send(client, con, role, force=True).status_code == 201


def test_exactly_one_followup(client):
    _, con, role = _setup(client)
    tid = _send(client, con, role).json()["id"]
    r = client.post(f"/threads/{tid}/followup")
    assert r.status_code == 200
    assert r.json()["status"] == "followed_up"
    assert r.json()["close_due"] is not None
    r2 = client.post(f"/threads/{tid}/followup")
    assert r2.status_code == 409


def test_reply_cancels_timers(client):
    _, con, role = _setup(client)
    tid = _send(client, con, role).json()["id"]
    r = client.post(f"/threads/{tid}/reply", json={"outcome": "referred"})
    assert r.json()["status"] == "replied"
    assert r.json()["outcome"] == "referred"
    assert client.post(f"/threads/{tid}/followup").status_code == 409


def test_no_response_persisted_on_read(client, session):
    _, con, role = _setup(client)
    tid = _send(client, con, role).json()["id"]
    t = session.get(Thread, tid)
    t.sent_at = datetime.utcnow() - timedelta(days=20)
    t.followup_sent_at = datetime.utcnow() - timedelta(days=10)
    t.status = ThreadStatus.FOLLOWED_UP
    session.add(t)
    session.commit()
    listed = client.get("/threads").json()
    assert listed[0]["status"] == "no_response"
    session.refresh(t)
    assert t.status == ThreadStatus.NO_RESPONSE


def test_due_only_filter(client, session):
    _, con, role = _setup(client)
    tid = _send(client, con, role).json()["id"]
    assert client.get("/threads?due_only=true").json() == []
    t = session.get(Thread, tid)
    t.sent_at = datetime.utcnow() - timedelta(days=6)
    session.add(t)
    session.commit()
    due = client.get("/threads?due_only=true").json()
    assert [d["id"] for d in due] == [tid]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && .venv/bin/python -m pytest tests/test_threads.py -v`
Expected: FAIL (404 — router missing).

- [ ] **Step 3: Implement** — `backend/app/routers/threads.py`:

```python
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db import get_session
from app.models import (
    Channel, Contact, Outcome, Thread, ThreadStatus, utcnow,
)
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


def thread_view(thread: Thread, session: Session, today=None,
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
        **thread.model_dump(),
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
```

Modify `backend/app/main.py` mounts:

```python
from app.routers import companies, contacts, roles, threads

app.include_router(companies.router)
app.include_router(roles.router)
app.include_router(contacts.router)
app.include_router(threads.router)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && .venv/bin/python -m pytest tests/ -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add backend && git commit -m "feat: threads API — dedup guard, single follow-up, reply, read-time timers"
```

---

### Task 8: Templates API (CRUD + fill)

**Files:**
- Create: `backend/app/routers/templates.py`, `backend/tests/test_templates.py`
- Modify: `backend/app/main.py` (mount router)

**Interfaces:**
- Consumes: models (Task 2).
- Produces:
  - `GET /templates`, `POST /templates` (201), `PATCH /templates/{id}`, `DELETE /templates/{id}` (204).
  - `POST /templates/{id}/fill` body `{"variables": {"name": "Ada", ...}}` → `{"body": str, "missing": [str]}` — replaces `{var}` occurrences; unknown vars stay literal and are listed in `missing`.

- [ ] **Step 1: Write the failing tests** — `backend/tests/test_templates.py`:

```python
def test_crud_and_fill(client):
    r = client.post("/templates", json={
        "name": "B2 engineer", "audience_type": "engineer",
        "body": "Hi {name} - saw {company}'s work. Here: {link}",
        "variables": "name,company,link"})
    assert r.status_code == 201
    tid = r.json()["id"]
    assert len(client.get("/templates").json()) == 1

    filled = client.post(f"/templates/{tid}/fill", json={
        "variables": {"name": "Ada", "company": "Glean"}}).json()
    assert filled["body"] == "Hi Ada - saw Glean's work. Here: {link}"
    assert filled["missing"] == ["link"]

    r = client.patch(f"/templates/{tid}", json={"name": "B2 v2"})
    assert r.json()["name"] == "B2 v2"
    assert client.delete(f"/templates/{tid}").status_code == 204
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && .venv/bin/python -m pytest tests/test_templates.py -v`
Expected: FAIL (404 — router missing).

- [ ] **Step 3: Implement** — `backend/app/routers/templates.py`:

```python
import re
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db import get_session
from app.models import ContactType, Template

router = APIRouter(prefix="/templates", tags=["templates"])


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
def create_template(body: Template, session: Session = Depends(get_session)):
    body.id = None
    session.add(body)
    session.commit()
    session.refresh(body)
    return body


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
```

Modify `backend/app/main.py` mounts (add `templates`):

```python
from app.routers import companies, contacts, roles, templates, threads

app.include_router(companies.router)
app.include_router(roles.router)
app.include_router(contacts.router)
app.include_router(threads.router)
app.include_router(templates.router)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && .venv/bin/python -m pytest tests/ -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add backend && git commit -m "feat: templates API with variable fill"
```

---

### Task 9: Today view + funnel + settings endpoints

**Files:**
- Create: `backend/app/routers/today.py`, `backend/tests/test_today.py`
- Modify: `backend/app/main.py` (mount router)

**Interfaces:**
- Consumes: `thread_view` (Task 7), `role_view` (Task 5), timers (Task 3), settings (Task 2).
- Produces:
  - `GET /today` → `{"followups_due": [thread_view + contact_name + company_name], "fresh_postings": [role_view + company_name], "weekly": {"sent": int, "goal": int, "warning": str|null}, "rechecks_due": [TaskItem], "rejection_replies": [TaskItem], "funnel": {"sends": int, "replies": int, "referrals": int, "interviews": int, "reply_rate": float}}`
  - Weekly = threads with `sent_at` since Monday (America/Chicago); warning when sent > weekly_warn (15): "quality over spray".
  - Funnel window = rolling 28 days; `interviews` = roles currently in `oa|screen|onsite|offer`.
  - `GET /settings` → `{"followup_days": int, "weekly_goal": int, "weekly_warn": int}`; `PUT /settings` accepts same keys, validates `5 <= followup_days <= 7`.

- [ ] **Step 1: Write the failing tests** — `backend/tests/test_today.py`:

```python
from datetime import date, datetime, timedelta

from sqlmodel import select

from app.models import TaskItem, TaskType, Thread


def _wire(client, session):
    cid = client.post("/companies", json={"name": "Decagon"}).json()["company"]["id"]
    con = client.post(f"/companies/{cid}/contacts",
                      json={"name": "Ada", "type": "alumni"}).json()["contact"]
    role = client.post(f"/companies/{cid}/roles", json={
        "title": "Agent SWE", "date_posted": str(date.today())}).json()
    tid = client.post("/threads", json={
        "contact_id": con["id"], "role_id": role["id"], "channel": "linkedin",
        "body_snapshot": "hi"}).json()["id"]
    t = session.get(Thread, tid)
    t.sent_at = datetime.utcnow() - timedelta(days=6)
    session.add(t)
    session.commit()
    return cid, con, role, tid


def test_today_sections(client, session):
    cid, con, role, tid = _wire(client, session)
    session.add(TaskItem(type=TaskType.RECHECK, entity_type="company", entity_id=cid,
                         due_date=date.today() - timedelta(days=1)))
    session.add(TaskItem(type=TaskType.REJECTION_REPLY, entity_type="role",
                         entity_id=role["id"], due_date=date.today()))
    session.commit()
    body = client.get("/today").json()
    assert [t["id"] for t in body["followups_due"]] == [tid]
    assert body["followups_due"][0]["contact_name"] == "Ada"
    assert body["followups_due"][0]["company_name"] == "Decagon"
    assert [r["title"] for r in body["fresh_postings"]] == ["Agent SWE"]
    assert body["weekly"]["goal"] == 8
    assert len(body["rechecks_due"]) == 1
    assert len(body["rejection_replies"]) == 1
    assert body["funnel"]["sends"] == 1
    assert body["funnel"]["replies"] == 0


def test_funnel_counts_reply_and_referral(client, session):
    _, con, role, tid = _wire(client, session)
    client.post(f"/threads/{tid}/reply", json={"outcome": "referred"})
    f = client.get("/today").json()["funnel"]
    assert f == {"sends": 1, "replies": 1, "referrals": 1, "interviews": 0,
                 "reply_rate": 100.0}


def test_weekly_spray_warning(client, session):
    cid = client.post("/companies", json={"name": "Spray"}).json()["company"]["id"]
    for i in range(16):
        con = client.post(f"/companies/{cid}/contacts",
                          json={"name": f"P{i}", "type": "engineer"}).json()["contact"]
        client.post("/threads", json={"contact_id": con["id"], "channel": "email",
                                      "body_snapshot": "x"})
    w = client.get("/today").json()["weekly"]
    assert w["sent"] == 16 and "quality over spray" in w["warning"]


def test_settings_roundtrip(client):
    assert client.get("/settings").json()["followup_days"] == 6
    r = client.put("/settings", json={"followup_days": 7, "weekly_goal": 10})
    assert r.status_code == 200
    assert client.get("/settings").json()["followup_days"] == 7
    assert client.put("/settings", json={"followup_days": 9}).status_code == 422
```

Note on `test_weekly_spray_warning`: if run on a Monday the 16 threads all land "since Monday" — they're created now, so this always holds.

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && .venv/bin/python -m pytest tests/test_today.py -v`
Expected: FAIL (404 — router missing).

- [ ] **Step 3: Implement** — `backend/app/routers/today.py`:

```python
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db import get_session
from app.models import (
    Company, Contact, Outcome, Role, RoleStatus, TaskItem, TaskType, Thread,
    ThreadStatus,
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
            select(TaskItem).where(TaskItem.type == kind, TaskItem.done == False,  # noqa: E712
                                   TaskItem.due_date <= today_)).all()

    # funnel — rolling 28 days
    cutoff = datetime.utcnow() - timedelta(days=28)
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
```

Modify `backend/app/main.py` mounts (add `today`):

```python
from app.routers import companies, contacts, roles, templates, threads, today

app.include_router(companies.router)
app.include_router(roles.router)
app.include_router(contacts.router)
app.include_router(threads.router)
app.include_router(templates.router)
app.include_router(today.router)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && .venv/bin/python -m pytest tests/ -v`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add backend && git commit -m "feat: Today dashboard, funnel metrics, settings endpoints"
```

---

### Task 10: Seed script (Appendix A companies + Appendix B templates)

**Files:**
- Create: `backend/app/seed.py`

**Interfaces:**
- Consumes: models, `engine`/`init_db` (Task 2).
- Produces: `python -m app.seed` — idempotent (aborts if any Company exists). Seeds 5 T1 + 21 T2 + 23 bench companies, 5 templates (B1–B5), one recheck task per benched company (+30d). All notes carry "as of Jul 3, 2026 — re-verify".

- [ ] **Step 1: Implement** — `backend/app/seed.py` (data task — verify by running, no unit test):

```python
"""Seed Runway from PRD Appendix A (companies) + Appendix B (templates).

Snapshot researched July 3, 2026 — every entry must be re-verified at use time.
Run: python -m app.seed
"""
from datetime import timedelta

from sqlmodel import Session, select

from app.db import engine, init_db
from app.models import Company, ContactType, TaskItem, TaskType, Template, Tier
from app.timers import today_local

ASOF = "as of Jul 3, 2026 — re-verify"

# (name, tier, sponsorship, size_band, note)
T1 = [
    ("Palantir", "verified", "5000+",
     "Invented FDE; AIP. LIVE: FDSE New Grad Commercial (NYC/Chi/DC) + SWE New Grad Prod Infra (DC). Commercial track only — no Defense (ITAR)."),
    ("OpenAI", "verified", "1000-4999",
     "Agents/FDE + Residency (~$220K). No classic new-grad program; Residency + warm intros."),
    ("Anthropic", "verified", "1000-4999",
     "Claude Agent SDK / MCP — exact flagship stack. Roles skew senior; OSS/project work is the wedge."),
    ("Databricks", "verified", "5000+",
     "339/339 H-1B approvals FY25. New-grad SWE cycles Aug-Sep; solutions org is FDE-adjacent entry."),
    ("Perplexity", "verified", "250-999",
     "AI-native search/agents. No formal new-grad program; project-first outreach."),
]

T2 = [
    ("Decagon", "unverified", "50-249",
     "AI support agents. LIVE: Agent SWE New Grad (2026 Start) on Ashby — bullseye."),
    ("Notion", "verified", "250-999", "AI features. LIVE: SWE New Grad AI (SF)."),
    ("Glean", "verified", "250-999", "Enterprise search + agents; active FDE hirer."),
    ("Sierra", "unverified", "250-999", "Bret Taylor agents co; heavy FDE motion."),
    ("Harvey", "unverified", "250-999", "Legal AI; FDE hirer; NYC-heavy."),
    ("Writer", "unverified", "250-999", "Enterprise genAI platform; FDE hirer."),
    ("Cresta", "unverified", "250-999", "Contact-center agents; FDE hirer."),
    ("Hebbia", "unverified", "50-249", "AI finance/doc workflows; FDE; NYC."),
    ("NVIDIA", "verified", "5000+", "LIVE new-grad roles; more in fall wave."),
    ("Snowflake", "verified", "5000+", "Cortex/agents; SWE new-grad cycles in fall."),
    ("Together AI", "unverified", "250-999", "Open-model inference/infra."),
    ("CoreWeave", "verified", "1000-4999", "GPU cloud + W&B LLM tooling."),
    ("Amazon", "verified", "5000+", "Bedrock/Agents; ~10,000+ FY25 approvals; LIVE SWE-1."),
    ("Microsoft", "verified", "5000+", "Copilot ecosystem; ~5,200 FY25; fall wave."),
    ("Meta", "verified", "5000+", "Llama; ~5,100 FY25; LIVE DE University Grad."),
    ("Google", "verified", "5000+", "Gemini/agents; ~4,200 FY25; fall waves."),
    ("Salesforce", "verified", "5000+", "Agentforce; LIVE AMTS SWE incl. Dallas."),
    ("Adobe", "verified", "5000+", "Firefly + Forward Deployed AI Engineer roles."),
    ("Oracle", "verified", "5000+", "OCI GenAI (Austin); ~2,100 FY25; fall wave."),
    ("ServiceNow", "verified", "5000+", "Agentic workflows; some AI roles citizenship-flagged."),
    ("Uber", "verified", "5000+", "ML platform / GenAI; fall new-grad cycles."),
]

BENCH = [
    ("Stripe", "verified", "5000+", "100% LCA approval FY25; US new-grad in fall."),
    ("Intuit", "verified", "5000+", "LIVE SWE-1, GenAI OS."),
    ("Figma", "likely", "1000-4999", ""),
    ("Vercel", "likely", "250-999", "AI SDK."),
    ("Pinecone", "likely", "50-249", ""),
    ("Anyscale", "likely", "50-249", ""),
    ("Modal", "unverified", "50-249", ""),
    ("Baseten", "unverified", "50-249", ""),
    ("Fireworks AI", "unverified", "50-249", ""),
    ("Cognition", "unverified", "50-249", ""),
    ("Cursor (Anysphere)", "unverified", "50-249", ""),
    ("Cohere", "likely", "250-999", ""),
    ("Mistral (US)", "unverified", "250-999", ""),
    ("C3.ai", "likely", "1000-4999", ""),
    ("Samsara", "likely", "1000-4999", ""),
    ("Rubrik", "likely", "1000-4999", ""),
    ("TikTok", "verified", "5000+", "Heavy sponsor."),
    ("Roblox", "likely", "1000-4999", ""),
    ("Waymo", "likely", "1000-4999", "Mostly PhD research roles."),
    ("Walmart Global Tech", "verified", "5000+", "~2,400 approvals; TX/AR."),
    ("Texas Instruments", "verified", "5000+",
     "LIVE New College Grad IT SW Dev, Dallas — verify sponsorship for this program."),
    ("Toyota Connected", "unverified", "250-999", "Plano TX."),
    ("EY", "likely", "5000+", "Major FDE hiring push Apr 2026 (consulting-flavored)."),
]

TEMPLATES = [
    ("B1 Alumni", ContactType.ALUMNI, "name,university,program,year,company,project,link,role_type,role_link",
     "Hi {name} — I'm a {university} grad ({program}, '{year}) heading into the job market as an international student, and I saw you're at {company}. I built {project} ({link}) and I'm targeting {role_type} roles. Would you be open to a 15-minute chat about your path there — or, if the fit looks right, a referral for {role_link}? Happy to send my resume. Thanks either way!"),
    ("B2 Engineer/HM", ContactType.ENGINEER, "name,company,feature,project,link,detail,role_link",
     "Hi {name} — I've been following {company}'s work on {feature}. I ran into a similar problem building {project} ({link}) — {detail}. I'm applying to {role_link} and would really value 15 minutes, or a referral if you think there's a fit. Resume attached."),
    ("B3 Recruiter", ContactType.RECRUITER, "name,role_link,qualification,project,link",
     "Hi {name} — I applied to {role_link}. Quick context: {qualification} + shipped {project} ({link}). I'm an international candidate (F-1 OPT, STEM-eligible). If there's a fit, I'd love to be considered — happy to share anything else you need."),
    ("B4 Follow-up", ContactType.OTHER, "name,company,link",
     "Hi {name} — floating this back up in case it got buried. Still very interested in {company}; here's the project again: {link}. Totally understand if now isn't the right time."),
    ("B5 Rejection reply", ContactType.OTHER, "company,role_type",
     "Thanks for letting me know — I appreciate the consideration. {company} is high on my list, so if a better-fit {role_type} opening comes up, I'd love to be considered. Wishing the team well!"),
]


def seed() -> None:
    init_db()
    with Session(engine) as session:
        if session.exec(select(Company)).first() is not None:
            print("DB already has companies — skipping seed.")
            return
        recheck = today_local() + timedelta(days=30)
        for tier, rows, status in ((Tier.T1, T1, "active"), (Tier.T2, T2, "active"),
                                   (Tier.BENCH, BENCH, "benched")):
            for name, sponsorship, size_band, note in rows:
                company = Company(
                    name=name, tier=tier, status=status,
                    sponsorship_status=sponsorship, size_band=size_band,
                    theme_tags="ai-agents,llm",
                    notes=f"{note} [{ASOF}]".strip(),
                    recheck_date=recheck if tier == Tier.BENCH else None)
                session.add(company)
                session.flush()
                if tier == Tier.BENCH:
                    session.add(TaskItem(type=TaskType.RECHECK, entity_type="company",
                                         entity_id=company.id, due_date=recheck,
                                         note=f"Monthly recheck: {name}"))
        for name, audience, variables, body in TEMPLATES:
            session.add(Template(name=name, audience_type=audience,
                                 variables=variables, body=body))
        session.commit()
        n = len(session.exec(select(Company)).all())
        print(f"Seeded {n} companies + {len(TEMPLATES)} templates.")


if __name__ == "__main__":
    seed()
```

Note: seed intentionally sets tier T1/T2 directly on the model (bypassing the API gate) for `unverified` Tier-2 candidates like Decagon/Sierra — they carry ⚠️ in the PRD and the UI will surface the verify flag; tightening them to bench would contradict Appendix A. This is seed-only; the API gate still blocks user edits that keep `unverified`.

- [ ] **Step 2: Run seed against a throwaway DB and verify**

Run: `cd backend && RUNWAY_DB=sqlite:///seed_check.db .venv/bin/python -m app.seed`
Expected output: `Seeded 49 companies + 5 templates.`

Run again (idempotency): same command → `DB already has companies — skipping seed.`
Cleanup: `rm backend/seed_check.db`

- [ ] **Step 3: Run full test suite (no regressions)**

Run: `cd backend && .venv/bin/python -m pytest tests/ -q`
Expected: all pass.

- [ ] **Step 4: Commit**

```bash
git add backend && git commit -m "feat: seed script — Appendix A company list + Appendix B templates"
```

---

### Task 11: Frontend scaffold (Vite + Tailwind v4 + router + API client + format lib)

**Files:**
- Create: `frontend/` via Vite react template; `frontend/src/api.js`, `frontend/src/lib/format.js`, `frontend/src/lib/format.test.js`, `frontend/src/components/Badge.jsx`, rewrite `frontend/src/App.jsx`, `frontend/src/main.jsx`, `frontend/src/index.css`, `frontend/vite.config.js`

**Interfaces:**
- Produces: `api.get(path)`, `api.post(path, body)`, `api.patch(path, body)`, `api.del(path)` — all return parsed JSON (or null for 204) and throw `ApiError {status, detail}` on non-2xx; `fmtDate(iso)`, `dueLabel(isoDate, today)` → `"due today" | "overdue Nd" | "in Nd"`; `<Badge kind label>` with sponsorship/tier color map.
- Consumed by: Task 12 pages.

- [ ] **Step 1: Scaffold + deps**

```bash
cd /Users/priyabrata/Developer/Reaching-out-employees
npm create vite@latest frontend -- --template react
cd frontend
npm install
npm install react-router-dom
npm install -D tailwindcss @tailwindcss/vite vitest jsdom @testing-library/react @testing-library/jest-dom
```

- [ ] **Step 2: Config** — replace `frontend/vite.config.js`:

```js
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  test: { environment: 'jsdom' },
})
```

Replace `frontend/src/index.css` entirely with:

```css
@import "tailwindcss";
```

Delete `frontend/src/App.css` and the Vite logo imports. Add to `frontend/package.json` scripts: `"test": "vitest run"`.

- [ ] **Step 3: Failing test** — `frontend/src/lib/format.test.js`:

```js
import { describe, expect, it } from 'vitest'
import { dueLabel, fmtDate } from './format'

describe('format', () => {
  it('formats ISO dates short', () => {
    expect(fmtDate('2026-07-04')).toBe('Jul 4')
  })
  it('labels due today / overdue / upcoming', () => {
    const today = new Date(2026, 6, 4)
    expect(dueLabel('2026-07-04', today)).toBe('due today')
    expect(dueLabel('2026-07-01', today)).toBe('overdue 3d')
    expect(dueLabel('2026-07-07', today)).toBe('in 3d')
  })
})
```

Run: `cd frontend && npm test` → Expected: FAIL (format.js missing).

- [ ] **Step 4: Implement** — `frontend/src/lib/format.js`:

```js
const MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']

export function fmtDate(iso) {
  if (!iso) return ''
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  return `${MONTHS[m - 1]} ${d}`
}

export function dueLabel(isoDate, today = new Date()) {
  const [y, m, d] = isoDate.slice(0, 10).split('-').map(Number)
  const due = new Date(y, m - 1, d)
  const base = new Date(today.getFullYear(), today.getMonth(), today.getDate())
  const days = Math.round((due - base) / 86400000)
  if (days === 0) return 'due today'
  if (days < 0) return `overdue ${-days}d`
  return `in ${days}d`
}
```

`frontend/src/api.js`:

```js
const BASE = 'http://localhost:8000'

export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : detail?.message || 'API error')
    this.status = status
    this.detail = detail
  }
}

async function request(method, path, body) {
  const res = await fetch(BASE + path, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)
  if (!res.ok) throw new ApiError(res.status, data?.detail ?? data)
  return data
}

export const api = {
  get: (p) => request('GET', p),
  post: (p, b) => request('POST', p, b),
  patch: (p, b) => request('PATCH', p, b),
  del: (p) => request('DELETE', p),
}
```

`frontend/src/components/Badge.jsx`:

```jsx
const COLORS = {
  verified: 'bg-green-100 text-green-800',
  likely: 'bg-lime-100 text-lime-800',
  unverified: 'bg-amber-100 text-amber-800',
  does_not_sponsor: 'bg-red-100 text-red-800',
  cap_exempt: 'bg-sky-100 text-sky-800',
  T1: 'bg-purple-100 text-purple-800',
  T2: 'bg-blue-100 text-blue-800',
  bench: 'bg-gray-100 text-gray-600',
  default: 'bg-gray-100 text-gray-700',
}

export default function Badge({ kind, label }) {
  return (
    <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${COLORS[kind] || COLORS.default}`}>
      {label ?? kind}
    </span>
  )
}
```

`frontend/src/main.jsx`:

```jsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App.jsx'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>,
)
```

`frontend/src/App.jsx` (shell with placeholder pages; Task 12 replaces the placeholders):

```jsx
import { NavLink, Route, Routes } from 'react-router-dom'
import Today from './pages/Today.jsx'
import Companies from './pages/Companies.jsx'
import CompanyDetail from './pages/CompanyDetail.jsx'

const tabs = [
  { to: '/', label: 'Today' },
  { to: '/companies', label: 'Companies' },
]

export default function App() {
  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <nav className="border-b bg-white px-4 py-3 flex items-center gap-4">
        <span className="font-bold text-lg">Runway</span>
        {tabs.map((t) => (
          <NavLink key={t.to} to={t.to} end={t.to === '/'}
            className={({ isActive }) =>
              `text-sm ${isActive ? 'font-semibold text-blue-700' : 'text-gray-600'}`}>
            {t.label}
          </NavLink>
        ))}
      </nav>
      <main className="mx-auto max-w-5xl p-4">
        <Routes>
          <Route path="/" element={<Today />} />
          <Route path="/companies" element={<Companies />} />
          <Route path="/companies/:id" element={<CompanyDetail />} />
        </Routes>
      </main>
    </div>
  )
}
```

For this task create minimal placeholders so it compiles — `frontend/src/pages/Today.jsx`, `Companies.jsx`, `CompanyDetail.jsx` each as:

```jsx
export default function Today() { return <div>Today</div> }
```

(adjust component name per file).

- [ ] **Step 5: Verify**

Run: `cd frontend && npm test` → Expected: 2 passed.
Run: `cd frontend && npm run build` → Expected: builds without errors.

- [ ] **Step 6: Commit**

```bash
git add frontend && git commit -m "feat: frontend scaffold — Vite, Tailwind v4, router, API client"
```

---

### Task 12: Pages (Today, Companies, Company detail + outreach logging) + README

**Files:**
- Modify: `frontend/src/pages/Today.jsx`, `frontend/src/pages/Companies.jsx`, `frontend/src/pages/CompanyDetail.jsx` (replace placeholders)
- Create: `README.md`

**Interfaces:**
- Consumes: `api`, `ApiError` (Task 11), `Badge`, `fmtDate`, `dueLabel`; backend endpoints from Tasks 4–9.

- [ ] **Step 1: Today page** — `frontend/src/pages/Today.jsx`:

```jsx
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import Badge from '../components/Badge.jsx'
import { dueLabel } from '../lib/format'

function Section({ title, count, children }) {
  return (
    <section className="mb-6">
      <h2 className="mb-2 font-semibold">{title} <span className="text-gray-400">({count})</span></h2>
      {count === 0 ? <p className="text-sm text-gray-400">Nothing here 🎉</p> : children}
    </section>
  )
}

export default function Today() {
  const [data, setData] = useState(null)
  const [err, setErr] = useState(null)
  const load = () => api.get('/today').then(setData).catch((e) => setErr(e.message))
  useEffect(() => { load() }, [])

  if (err) return <p className="text-red-600">Backend unreachable: {err}</p>
  if (!data) return <p className="text-gray-400">Loading…</p>
  const { followups_due, fresh_postings, weekly, rechecks_due, rejection_replies, funnel } = data

  const followup = async (id) => { await api.post(`/threads/${id}/followup`); load() }
  const reply = async (id) => { await api.post(`/threads/${id}/reply`, { outcome: null }); load() }
  const doneTask = () => load()

  return (
    <div>
      <div className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-5">
        {[['Sends', funnel.sends], ['Replies', funnel.replies],
          ['Referrals', funnel.referrals], ['Interviews', funnel.interviews],
          ['Reply rate', `${funnel.reply_rate}%`]].map(([k, v]) => (
          <div key={k} className="rounded-lg border bg-white p-3 text-center">
            <div className="text-xl font-bold">{v}</div>
            <div className="text-xs text-gray-500">{k} · 4wk</div>
          </div>
        ))}
      </div>

      <div className="mb-6 rounded-lg border bg-white p-3 text-sm">
        Weekly outreach: <b>{weekly.sent}</b> / goal {weekly.goal}
        {weekly.warning && <span className="ml-2 text-amber-700">⚠ {weekly.warning}</span>}
      </div>

      <Section title="① Follow-ups due" count={followups_due.length}>
        <ul className="space-y-2">
          {followups_due.map((t) => (
            <li key={t.id} className="flex items-center justify-between rounded-lg border bg-white p-3 text-sm">
              <span><b>{t.contact_name}</b> · {t.company_name} · <span className="text-amber-700">{dueLabel(t.followup_due)}</span></span>
              <span className="flex gap-2">
                <button onClick={() => followup(t.id)} className="rounded bg-blue-600 px-2 py-1 text-xs text-white">Log follow-up</button>
                <button onClick={() => reply(t.id)} className="rounded border px-2 py-1 text-xs">Got reply</button>
              </span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="② Fresh postings (≤48h — apply now)" count={fresh_postings.length}>
        <ul className="space-y-2">
          {fresh_postings.map((r) => (
            <li key={r.id} className="rounded-lg border bg-white p-3 text-sm">
              <Link className="text-blue-700 underline" to={`/companies/${r.company_id}`}>{r.company_name}</Link>
              {' — '}{r.title} {r.url && <a href={r.url} target="_blank" rel="noreferrer" className="text-xs text-gray-500 underline">posting ↗</a>}
            </li>
          ))}
        </ul>
      </Section>

      <TaskList title="④ Bench rechecks due" items={rechecks_due} onDone={doneTask} />
      <TaskList title="⑤ Rejection replies pending (template B5)" items={rejection_replies} onDone={doneTask} />
    </div>
  )
}

function TaskList({ title, items, onDone }) {
  const done = async (id) => { await api.patch(`/tasks/${id}`, { done: true }); onDone() }
  return (
    <Section title={title} count={items.length}>
      <ul className="space-y-2">
        {items.map((t) => (
          <li key={t.id} className="flex items-center justify-between rounded-lg border bg-white p-3 text-sm">
            <span>{t.note || t.type} <Badge kind="default" label={t.due_date} /></span>
            <button onClick={() => done(t.id)} className="rounded border px-2 py-1 text-xs">Done</button>
          </li>
        ))}
      </ul>
    </Section>
  )
}
```

**Backend addition required by this page:** `PATCH /tasks/{id}` — add to `backend/app/routers/today.py`:

```python
class TaskPatch(BaseModel):
    done: Optional[bool] = None
    note: Optional[str] = None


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
```

…and a test in `backend/tests/test_today.py`:

```python
def test_mark_task_done(client, session):
    from datetime import date
    session.add(TaskItem(type=TaskType.RECHECK, due_date=date.today()))
    session.commit()
    task_id = client.get("/today").json()["rechecks_due"][0]["id"]
    assert client.patch(f"/tasks/{task_id}", json={"done": True}).json()["done"] is True
    assert client.get("/today").json()["rechecks_due"] == []
```

- [ ] **Step 2: Companies page** — `frontend/src/pages/Companies.jsx`:

```jsx
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import Badge from '../components/Badge.jsx'

const TIERS = ['', 'T1', 'T2', 'bench']

export default function Companies() {
  const [rows, setRows] = useState([])
  const [tier, setTier] = useState('')
  const [q, setQ] = useState('')

  useEffect(() => {
    const params = new URLSearchParams()
    if (tier) params.set('tier', tier)
    if (q) params.set('q', q)
    api.get(`/companies?${params}`).then(setRows)
  }, [tier, q])

  return (
    <div>
      <div className="mb-3 flex items-center gap-2">
        {TIERS.map((t) => (
          <button key={t} onClick={() => setTier(t)}
            className={`rounded-full border px-3 py-1 text-sm ${tier === t ? 'bg-blue-600 text-white' : 'bg-white'}`}>
            {t || 'All'}
          </button>
        ))}
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search…"
          className="ml-auto rounded border px-2 py-1 text-sm" />
      </div>
      <div className="overflow-x-auto rounded-lg border bg-white">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-left text-xs uppercase text-gray-500">
            <tr><th className="p-2">Company</th><th className="p-2">Tier</th>
                <th className="p-2">Status</th><th className="p-2">Sponsorship</th>
                <th className="p-2">Size</th></tr>
          </thead>
          <tbody>
            {rows.map((c) => (
              <tr key={c.id} className="border-t hover:bg-gray-50">
                <td className="p-2"><Link className="font-medium text-blue-700" to={`/companies/${c.id}`}>{c.name}</Link></td>
                <td className="p-2"><Badge kind={c.tier} /></td>
                <td className="p-2">{c.status}</td>
                <td className="p-2"><Badge kind={c.sponsorship_status} /></td>
                <td className="p-2 text-gray-500">{c.size_band || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
```

- [ ] **Step 3: Company detail page** — `frontend/src/pages/CompanyDetail.jsx`:

```jsx
import { useCallback, useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import Badge from '../components/Badge.jsx'
import { fmtDate } from '../lib/format'

export default function CompanyDetail() {
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [tab, setTab] = useState('contacts')
  const load = useCallback(() => api.get(`/companies/${id}`).then(setData), [id])
  useEffect(() => { load() }, [load])

  if (!data) return <p className="text-gray-400">Loading…</p>
  const { company, roles, contacts, warnings } = data

  return (
    <div>
      <div className="mb-1 flex items-center gap-2">
        <h1 className="text-xl font-bold">{company.name}</h1>
        <Badge kind={company.tier} />
        <Badge kind={company.sponsorship_status} />
        <span className="text-sm text-gray-500">{company.status}</span>
      </div>
      {warnings.map((w) => (
        <p key={w} className="mb-1 rounded bg-amber-50 px-2 py-1 text-sm text-amber-800">⚠ {w}</p>
      ))}
      {company.notes && <p className="mb-3 text-sm text-gray-600">{company.notes}</p>}

      <div className="mb-3 flex gap-2">
        {['contacts', 'roles'].map((t) => (
          <button key={t} onClick={() => setTab(t)}
            className={`rounded px-3 py-1 text-sm ${tab === t ? 'bg-blue-600 text-white' : 'border bg-white'}`}>
            {t} ({t === 'contacts' ? contacts.length : roles.length})
          </button>
        ))}
      </div>

      {tab === 'contacts'
        ? <Contacts companyId={id} contacts={contacts} reload={load} />
        : <Roles roles={roles} reload={load} />}
    </div>
  )
}

function Contacts({ companyId, contacts, reload }) {
  const [name, setName] = useState('')
  const [type, setType] = useState('alumni')

  const add = async (e) => {
    e.preventDefault()
    const r = await api.post(`/companies/${companyId}/contacts`, { name, type })
    if (r.warnings.length) alert(r.warnings.join('\n'))
    setName(''); reload()
  }

  const logOutreach = async (contact, force = false) => {
    const body = { contact_id: contact.id, channel: 'linkedin', body_snapshot: '' }
    try {
      await api.post(`/threads?force=${force}`, body)
      alert(`Thread started with ${contact.name} — follow-up timer running.`)
      reload()
    } catch (e) {
      if (e instanceof ApiError && e.status === 409 && !force) {
        const prior = e.detail.prior_thread
        if (confirm(`${e.detail.message}\n\nPrior thread sent ${fmtDate(prior.sent_at)} (status: ${prior.status}).\n\nSend anyway?`)) {
          logOutreach(contact, true)
        }
      } else { alert(e.message) }
    }
  }

  return (
    <div>
      <form onSubmit={add} className="mb-3 flex gap-2">
        <input required value={name} onChange={(e) => setName(e.target.value)}
          placeholder="Name" className="rounded border px-2 py-1 text-sm" />
        <select value={type} onChange={(e) => setType(e.target.value)}
          className="rounded border px-2 py-1 text-sm">
          {['alumni', 'engineer', 'hiring_manager', 'recruiter', 'other'].map((t) =>
            <option key={t}>{t}</option>)}
        </select>
        <button className="rounded bg-blue-600 px-3 py-1 text-sm text-white">Add contact</button>
      </form>
      <ul className="space-y-2">
        {contacts.map((c) => (
          <li key={c.id} className="flex items-center justify-between rounded-lg border bg-white p-3 text-sm">
            <span><b>{c.name}</b> · {c.type}{c.same_school ? ' · 🎓 same school' : ''} · {c.status}</span>
            <button onClick={() => logOutreach(c)}
              className="rounded bg-blue-600 px-2 py-1 text-xs text-white">Log outreach</button>
          </li>
        ))}
      </ul>
    </div>
  )
}

function Roles({ roles, reload }) {
  const setStatus = async (role, status) => {
    await api.patch(`/roles/${role.id}`, { status })
    reload()
  }
  return (
    <ul className="space-y-2">
      {roles.map((r) => (
        <li key={r.id} className="flex items-center justify-between rounded-lg border bg-white p-3 text-sm">
          <span>
            {r.fresh && <Badge kind="verified" label="apply now" />} <b>{r.title}</b>
            {r.date_posted && <span className="text-gray-500"> · posted {fmtDate(r.date_posted)}</span>}
          </span>
          <select value={r.status} onChange={(e) => setStatus(r, e.target.value)}
            className="rounded border px-2 py-1 text-xs">
            {['open_not_applied', 'applied', 'oa', 'screen', 'onsite', 'offer', 'rejected', 'closed']
              .map((s) => <option key={s}>{s}</option>)}
          </select>
        </li>
      ))}
    </ul>
  )
}
```

- [ ] **Step 4: README** — `README.md`:

```markdown
# Runway — referral & outreach tracker

Single-user tracker for an international new-grad job search. Encodes the
playbook in `PRD-runway-outreach-tracker.md`: tiered target list, sponsorship
verification gate, one-follow-up outreach threads, Today dashboard.
**The app never sends messages — log and draft only.**

## Run

Backend (http://localhost:8000, docs at /docs):

    cd backend
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python -m app.seed        # one-time: Appendix A/B seed data
    .venv/bin/uvicorn app.main:app --reload

Frontend (http://localhost:5173):

    cd frontend && npm install && npm run dev

## Tests

    cd backend && .venv/bin/python -m pytest tests/ -q
    cd frontend && npm test
```

- [ ] **Step 5: Verify end-to-end**

```bash
cd backend && .venv/bin/python -m pytest tests/ -q          # all pass
cd frontend && npm test && npm run build                     # pass + build ok
```

Then start both servers, seed, and check with curl:

```bash
cd backend && .venv/bin/python -m app.seed && .venv/bin/uvicorn app.main:app --port 8000 &
curl -s localhost:8000/today | python3 -m json.tool | head -30
curl -s "localhost:8000/companies?tier=T1" | python3 -m json.tool | grep '"name"'
```

Expected: `/today` returns the 5 sections + funnel; T1 list shows Palantir, OpenAI, Anthropic, Databricks, Perplexity. Open http://localhost:5173 — Today view renders, Companies table shows 49 seeded companies with badges, company detail allows adding a contact and logging outreach (dedup modal on second attempt).

- [ ] **Step 6: Commit**

```bash
git add -A && git commit -m "feat: Today/Companies/CompanyDetail pages, task completion endpoint, README"
```

---

## Deferred to Week 2+ plans (per PRD milestones)

- Thread composer screen with template fill + "copy filled template" (PRD 6.7/8.4) — Week 2 (basic template API already done).
- Metrics history screen, CSV import/export — Week 2.
- AI draft generator + Langfuse tracing — Week 3.
- AWS deploy + SES digest — Week 4.
- Settings screen (API exists; UI deferred).
- Global search across contacts/roles (PRD 6.8 — company search shipped in Week 1; contact/role search Week 2).
- One-click Tier 2 ⇄ Bench button in the UI (move API ships in Task 4; button lands with the kanban view in Week 2).

## Self-review notes

- PRD 6.1–6.7 P0 coverage: companies CRUD+guardrails (T4), sponsorship gate (T4), roles+freshness+rejection nudge (T5), contacts+priority+cap (T6), threads+timers+dedup+single-followup (T7), templates+fill API (T8), Today 5 sections+funnel (T9), seed (T10), screens Today/Companies/Detail (T11–12).
- "Consider Bench swap" card hint (PRD 6.5.5) is implicitly covered by no_response auto-close + bench move; explicit UI hint deferred to Week 2 — noted, acceptable for MVP.
- Type consistency checked: `thread_view`/`role_view` signatures match between Tasks 7/5 and Task 9 imports; `TaskItem` naming consistent throughout.
