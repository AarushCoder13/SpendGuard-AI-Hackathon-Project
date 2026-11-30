"""FastAPI entry point: serves the JSON API under /api and the website at /."""
from __future__ import annotations

import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import ROOT, settings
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


# Resolve frontend/public directory for local run, Docker, and Render
def _resolve_frontend_dir() -> Path | None:
    for c in [
        settings.frontend_dir,
        ROOT / "public",
        ROOT / "frontend",
        Path.cwd() / "public",
        Path.cwd() / "frontend",
    ]:
        if c.is_dir():
            return c
    return None


frontend_path = _resolve_frontend_dir()
# Only mount StaticFiles if not running in Vercel serverless environment (where Vercel CDN serves public/)
if frontend_path and not os.getenv("VERCEL"):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
