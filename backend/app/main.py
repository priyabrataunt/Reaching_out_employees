from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  (register tables)
from app.db import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Runway", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


from app.routers import (  # noqa: E402
    companies, contacts, roles, templates, threads, today,
)

app.include_router(companies.router)
app.include_router(roles.router)
app.include_router(contacts.router)
app.include_router(threads.router)
app.include_router(templates.router)
app.include_router(today.router)


@app.get("/health")
def health():
    return {"status": "ok"}
