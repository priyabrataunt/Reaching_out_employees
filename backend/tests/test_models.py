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
