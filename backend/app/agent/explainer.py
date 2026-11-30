"""Plain-language explanation for each alert.

A deterministic template is always produced. If ANTHROPIC_API_KEY is set, Claude rewrites it more naturally.
The model only writes wording from facts we pass in: it never picks amounts, options or actions.
"""
from __future__ import annotations

import json

import httpx

from ..config import settings
from ..formatting import inr, short_date

_cache: dict[str, dict] = {}


def _template(f: dict) -> str:
    d = f["data"]
    t = f["type"]
    if t == "shortfall":
        who = f"{d['culprit']} ({inr(d['culprit_amount'])})" if d["culprit"] else "an upcoming debit"
        return (
            f"{who} will leave your checking account {inr(d['shortfall'])} short {d['when']}, "
            f"which would likely trigger an overdraft fee of about {inr(d['fee'])}. Your next income arrives after that."
        )
    if t == "pricehike":
        return (
            f"{d['merchant']} usually bills {inr(d['baseline'])}, but the debit on {short_date(d['debit_date'])} "
            f"is {inr(d['new_amount'])}, which is {d['pct']:.0f}% more. You can stop it before it is charged."
        )
    if t == "duplicate":
        return (
            f"{d['keep_merchant']} and {d['redundant_merchant']} are both active, so you are paying for {d['service']} twice. "
            f"{d['redundant_merchant']} was used least recently."
        )
    return (
        f"{d['merchant']} has not been used for {d['last_used_days']} days but still costs {inr(d['amount'])} per cycle."
    )


def _llm(f: dict, fallback: str) -> str | None:
    if not settings.anthropic_api_key:
        return None
    try:
        resp = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.anthropic_api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": settings.anthropic_model,
                "max_tokens": 160,
                "system": (
                    "You write short alerts for a retail banking app. Use two plain sentences at most. "
                    "Use only the facts provided, keep every rupee figure exactly as given, and do not "
                    "recommend actions beyond what the facts imply."
                ),
                "messages": [
                    {
                        "role": "user",
                        "content": f"Facts: {json.dumps(f['data'])}\nDraft: {fallback}\nRewrite the draft so it reads naturally.",
                    }
                ],
            },
            timeout=8.0,
        )
        resp.raise_for_status()
        text = resp.json()["content"][0]["text"].strip()
        return text or None
    except Exception:  # network, auth or parsing problems: fall back silently to the template
        return None


def explain(f: dict) -> dict:
    key = f["id"] + json.dumps(f["data"], sort_keys=True, default=str)
    if key not in _cache:
        base = _template(f)
        rewritten = _llm(f, base)
        _cache[key] = {"text": rewritten or base, "source": "claude" if rewritten else "template"}
    return _cache[key]
