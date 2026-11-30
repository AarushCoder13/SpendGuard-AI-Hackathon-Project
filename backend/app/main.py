"""FastAPI entry point: serves the JSON API under /api and the website (frontend/) at /."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .config import settings
from .routes import router

app = FastAPI(
    title="SpendGuard AI — Proactive Spend-Guard Agent",
    description="Predictive cash-flow protection and bill optimization with explicit user consent.",
    version="1.1.0",
)
app.include_router(router)


@app.get("/health")
def root_health() -> dict:
    return {"status": "ok", "app": "SpendGuard AI", "version": "1.1.0"}


# Must be mounted last so /api and /docs keep working.
app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")
