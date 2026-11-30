"""Central settings. Every guardrail threshold lives here so it is easy to audit and change."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _default_data_file() -> Path:
    if os.getenv("PSGBOA_DATA_FILE"):
        return Path(os.getenv("PSGBOA_DATA_FILE"))
    if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        return Path("/tmp/user_data.json")
    try:
        data_dir = ROOT / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        test_file = data_dir / ".write_test"
        test_file.touch()
        test_file.unlink()
        return data_dir / "user_data.json"
    except (OSError, PermissionError):
        return Path("/tmp/user_data.json")


@dataclass(frozen=True)
class Settings:
    # Forecast
    horizon_days: int = 14

    # Guardrails (all amounts in rupees)
    per_action_cap: int = 10_000      # max money moved by a single approved action
    daily_cap: int = 25_000           # max money moved by the agent in one day

    # Detection
    overdraft_fee: int = 450                  # estimated fee used in shortfall alerts
    price_hike_threshold_pct: float = 15.0    # alert only at or above this jump
    silent_tolerance_pct: float = 5.0         # below this, a change is logged silently
    unused_after_days: int = 60               # "forgotten subscription" threshold

    # Where the user's own data is saved (local JSON file). Override with PSGBOA_DATA_FILE.
    data_file: Path = _default_data_file()


    # Optional LLM wording layer (never decides amounts or actions)
    anthropic_api_key: str | None = os.getenv("ANTHROPIC_API_KEY") or None
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")

    frontend_dir: Path = ROOT / "frontend"


settings = Settings()
