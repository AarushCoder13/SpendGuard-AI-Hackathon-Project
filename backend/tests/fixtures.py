"""TEST-ONLY sample data (never shipped to users of the app). Dates are relative to today so the demo always looks fresh.

Flags:
  overdraft  -> Case A: rent debit exceeds the checking balance within 48 hours
  pricehike  -> Case B: a streaming mandate jumps 40% above its previous cycles
  duplicate  -> the same music service is billed through two mandates
"""
from __future__ import annotations

from datetime import date, timedelta

from backend.app.bank.models import Account, Inflow, Mandate
from backend.app.bank.store import BankStore

SCENARIOS: dict[str, dict] = {
    "demo": {"label": "Full demo (all cases)", "overdraft": True, "pricehike": True, "duplicate": True},
    "overdraft": {"label": "Case A: Overdraft prevention", "overdraft": True, "pricehike": False, "duplicate": False},
    "pricehike": {"label": "Case B: Silent price hike", "overdraft": False, "pricehike": True, "duplicate": False},
    "duplicate": {"label": "Duplicate subscription", "overdraft": False, "pricehike": False, "duplicate": True},
    "clean": {"label": "No issues (all clear)", "overdraft": False, "pricehike": False, "duplicate": False},
}


def build(name: str = "demo", today: date | None = None) -> BankStore:
    if name not in SCENARIOS:
        raise KeyError(name)
    flags = SCENARIOS[name]
    today = today or date.today()
    day = lambda n: today + timedelta(days=n)  # noqa: E731

    store = BankStore(today)
    store.configured = True

    # Checking balance: just short of the rent debit in Case A, comfortable otherwise.
    store.checking = Account("chk", "Everyday Checking", 24_350 if flags["overdraft"] else 58_000, mask="4821")

    store.buckets = {
        "bill_buffer": Account("bill_buffer", "Bill Buffer", 8_000, kind="bucket", protect_rank=1),
        "travel": Account("travel", "Travel Fund", 12_000, kind="bucket", protect_rank=2),
        "emergency": Account("emergency", "Emergency Reserve", 80_000, kind="bucket", protect_rank=3),
    }

    stream_amount = 490 if flags["pricehike"] else 350  # 350 -> 490 is exactly +40%
    mandates = [
        Mandate("m_rent", "HomeNest Rentals", "homenest", "Rent", "UPI AutoPay", 25_000, day(2),
                essential=True, history=[25_000, 25_000, 25_000]),
        Mandate("m_stream", "StreamFlix", "streamflix", "Entertainment", "UPI AutoPay", stream_amount, day(6),
                last_used_days=3, history=[350, 350, 350]),
        Mandate("m_power", "CityPower Electricity", "citypower", "Utilities", "Utility bill", 1_860, day(7),
                essential=True, history=[1_770, 1_810, 1_780]),
        Mandate("m_gym", "FitPass Gym", "fitpass", "Fitness", "UPI AutoPay", 1_200, day(8),
                last_used_days=74, history=[1_200, 1_200, 1_200]),
        Mandate("m_music1", "MusicWave Premium", "musicwave", "Entertainment", "UPI AutoPay", 119, day(9),
                last_used_days=2, history=[119, 119, 119]),
        Mandate("m_fiber", "FiberNet Broadband", "fibernet", "Utilities", "UPI AutoPay", 999, day(10),
                essential=True, history=[999, 999, 999]),
    ]
    if flags["duplicate"]:
        mandates.append(
            Mandate("m_music2", "MusicWave Duo", "musicwave", "Entertainment", "UPI AutoPay", 149, day(11),
                    last_used_days=41, history=[149, 149, 149])
        )
    store.mandates = {m.id: m for m in mandates}

    # Salary lands after the rent debit: this gap is what creates the Case A shortfall.
    store.inflows = [Inflow("Salary", 62_000, day(5))]
    return store
