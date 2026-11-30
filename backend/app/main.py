"""FastAPI entry point: serves the JSON API under /api and the website (frontend/) at /."""
from __future__ import annotations

import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .routes import router

app = FastAPI(
    title="SpendGuard AI — Proactive Spend-Guard Agent",
    description="Predictive cash-flow protection and bill optimization with explicit user consent.",
    version="1.1.0",
)

# Enable CORS for all origins (seamless for Vercel preview URLs and custom domains)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def root_health() -> dict:
    return {"status": "ok", "app": "SpendGuard AI", "version": "1.1.0"}


# Resolve frontend directory gracefully without throwing if missing in serverless bundles
def _resolve_frontend_dir() -> Path | None:
    candidates = [
        settings.frontend_dir,
        Path.cwd() / "frontend",
        Path(__file__).resolve().parents[2] / "frontend",
        Path("/var/task/frontend"),
    ]
    for c in candidates:
        if c.is_dir():
            return c
    return None


frontend_path = _resolve_frontend_dir()
if frontend_path:
    # Mounted last so /api and /docs keep working
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
else:
    @app.get("/")
    def fallback_root():
        return {
            "status": "ok",
            "app": "SpendGuard AI API",
            "docs": "/docs",
            "health": "/health",
        }
