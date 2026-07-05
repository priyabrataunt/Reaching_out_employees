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

# (name, sponsorship, size_band, note)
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
    ("B1 Alumni — referral ask", ContactType.ALUMNI,
     "name,university,program,year,company,project,link,role_type,role_link",
     "Hi {name} — I'm a {university} grad ({program}, '{year}) heading into the job market as an international student, and I saw you're at {company}. I built {project} ({link}) and I'm targeting {role_type} roles. Would you be open to a 15-minute chat about your path there — or, if the fit looks right, a referral for {role_link}? Happy to send my resume. Thanks either way!"),
    ("B2 Engineer — project hook (role open)", ContactType.ENGINEER,
     "name,company,feature,project,link,detail,role_link",
     "Hi {name} — I've been following {company}'s work on {feature}. I ran into a similar problem building {project} ({link}) — {detail}. I'm applying to {role_link} and would really value 15 minutes, or a referral if you think there's a fit. Resume attached."),
    ("B3 Recruiter — LinkedIn (applied already)", ContactType.RECRUITER,
     "name,role_link,qualification,project,link",
     "Hi {name} — I applied to {role_link}. Quick context: {qualification} + shipped {project} ({link}). I'm an international candidate (F-1 OPT, STEM-eligible). If there's a fit, I'd love to be considered — happy to share anything else you need."),
    ("B4 Follow-up (one only, day 5-7)", ContactType.OTHER, "name,company,link",
     "Hi {name} — floating this back up in case it got buried. Still very interested in {company}; here's the project again: {link}. Totally understand if now isn't the right time."),
    ("B5 Rejection reply", ContactType.OTHER, "company,role_type",
     "Thanks for letting me know — I appreciate the consideration. {company} is high on my list, so if a better-fit {role_type} opening comes up, I'd love to be considered. Wishing the team well!"),
    ("B6 Alumni — former intl student angle", ContactType.ALUMNI,
     "name,university,program,year,company,role_type,project,link",
     "Hi {name} — fellow international student from {university} here ({program}, '{year}). I saw you made the jump to {company}, and I'd genuinely value hearing how you navigated the process — I'm targeting {role_type} roles now and recently shipped {project} ({link}). Would you have 15 minutes for a quick call sometime this week? Even a couple of pointers over message would mean a lot. Thanks either way!"),
    ("B7 Alumni — coffee chat (no live role)", ContactType.ALUMNI,
     "name,university,year,company,project,link",
     "Hi {name} — I'm a {university} grad ('{year}) and noticed you're at {company}. I don't see an opening that fits me right now, but {company} is high on my target list — I built {project} ({link}) on a very similar stack. Could I grab 15 minutes to hear about your team and what they look for when junior roles open up? Thanks!"),
    ("B8 1st connection — direct referral ask", ContactType.OTHER,
     "name,context,company,role_link,project,link",
     "Hi {name} — hope you've been well since {context}! I'm deep in my job search and just applied to {role_link} at {company}. Since we know each other, I wanted to ask directly: would you be comfortable referring me? I shipped {project} ({link}), which lines up well with the role. Happy to send my resume plus a short blurb so it's zero effort on your end. Totally fine if not!"),
    ("B9 1st connection — reconnect first", ContactType.OTHER,
     "name,context,company,project,link",
     "Hi {name} — it's been a while since {context}; hope things are going great at {company}! I'm in the middle of my new-grad search and {company} is on my shortlist — I recently built {project} ({link}). If you have 15 minutes in the next week or two, I'd love to catch up and hear what your team is working on. No big ask, just perspective."),
    ("B10 Cold engineer — no role posted", ContactType.ENGINEER,
     "name,company,feature,content,project,link",
     "Hi {name} — I've been following {company}'s work on {feature} and really enjoyed {content}. I build in the same space: {project} ({link}). I know there's no junior opening posted right now, but I'd love 15 minutes to hear how the team works and what you'd want to see from an early-career candidate when one opens. Thanks for considering!"),
    ("B11 Hiring manager — direct pitch", ContactType.HIRING_MANAGER,
     "name,team,company,role_link,project,link,detail",
     "Hi {name} — I saw you lead {team} at {company} and that {role_link} is open. Rather than only applying cold: I built {project} ({link}) — {detail} — which maps directly onto what the posting describes. I'm an international new grad (F-1 OPT, STEM-eligible, ~3 years of runway before any sponsorship decision). If the profile looks close, I'd welcome 15 minutes or a pointer into your process. Resume attached."),
    ("B12 Cold email — any employee", ContactType.OTHER,
     "name,university,role_type,company,source,role_link,project,link,detail,my_name,my_linkedin",
     "Subject: {university} grad — quick question about {role_type} at {company}\n\nHi {name},\n\nI found your email via {source} — I'll keep this short. I'm applying to {role_link} and built {project} ({link}), which {detail}. One question: what would make a junior candidate stand out to your team? If a reply is a hassle, I'm happy to jump on a 10-minute call instead.\n\nEither way, thanks for reading.\n\n{my_name}\n{my_linkedin}"),
    ("B13 Recruiter — email (sponsorship upfront)", ContactType.RECRUITER,
     "name,role_title,role_link,date_applied,qualification,project,link,my_name",
     "Subject: Application follow-up — {role_title}\n\nHi {name},\n\nI applied to {role_title} ({role_link}) on {date_applied}. Three quick facts to make screening easy: (1) {qualification}; (2) I shipped {project} ({link}); (3) I'm an international candidate on F-1 OPT with STEM extension eligibility — up to 3 years of work authorization before any sponsorship decision is needed. If the role is still open, I'd love to be considered.\n\nThank you!\n{my_name}"),
    ("B14 LinkedIn connect note (300-char limit)", ContactType.OTHER,
     "name,university,role_type,project,company",
     "Hi {name} — {university} grad targeting {role_type} roles. I built {project}, and {company} is top of my list. Would love to connect and ask one quick question about your team."),
    ("B15 Thank-you after chat + referral nudge", ContactType.OTHER,
     "name,takeaway,role_link,link",
     "Hi {name} — thank you again for the time today; the point about {takeaway} was genuinely useful. As mentioned, I'm applying to {role_link} — if after our chat you'd be comfortable referring me, here's everything in one place: resume attached, project at {link}. And if a referral isn't the right move, no worries at all — the conversation alone was worth it."),
]


# pre-v1.1 template names → current names (bodies unchanged; user edits preserved)
RENAMED = {
    "B1 Alumni": "B1 Alumni — referral ask",
    "B2 Engineer/HM": "B2 Engineer — project hook (role open)",
    "B3 Recruiter": "B3 Recruiter — LinkedIn (applied already)",
    "B4 Follow-up": "B4 Follow-up (one only, day 5-7)",
    "B5 Rejection reply": "B5 Rejection reply",
}


def seed_templates(session: Session) -> int:
    """Insert any TEMPLATES not already present (matched by name). Idempotent."""
    rows = session.exec(select(Template)).all()
    for t in rows:
        if t.name in RENAMED:
            t.name = RENAMED[t.name]
            session.add(t)
    existing = {t.name for t in rows}
    added = 0
    for name, audience, variables, body in TEMPLATES:
        if name not in existing:
            session.add(Template(name=name, audience_type=audience,
                                 variables=variables, body=body))
            added += 1
    return added


def seed() -> None:
    init_db()
    with Session(engine) as session:
        if session.exec(select(Company)).first() is not None:
            added = seed_templates(session)
            session.commit()
            print(f"DB already has companies — skipped companies, "
                  f"added {added} new templates.")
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
        seed_templates(session)
        session.commit()
        n = len(session.exec(select(Company)).all())
        print(f"Seeded {n} companies + {len(TEMPLATES)} templates.")


if __name__ == "__main__":
    seed()
