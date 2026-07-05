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
