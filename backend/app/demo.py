"""Synthetic, date-relative dataset for repeatable hackathon demonstrations."""
from __future__ import annotations

from datetime import date, timedelta

from .bank.models import Account, Inflow, Mandate
from .bank.store import BankStore


def build_demo_store(today: date | None = None) -> BankStore:
    today = today or date.today()
    day = lambda n: today + timedelta(days=n)
    store = BankStore(today)
    store.configured = True
    store.checking = Account("chk", "Everyday Checking", 24_350, mask="4821")
    store.buckets = {
        "bill_buffer": Account("bill_buffer", "Bill Buffer", 8_000, kind="bucket", protect_rank=1),
        "travel": Account("travel", "Travel Fund", 12_000, kind="bucket", protect_rank=2),
        "emergency": Account("emergency", "Emergency Reserve", 80_000, kind="bucket", protect_rank=3),
    }
    mandates = [
        Mandate("m_rent", "HomeNest Rentals", "homenest", "Rent", "UPI AutoPay", 25_000, day(2), essential=True, history=[25_000, 25_000, 25_000]),
        Mandate("m_stream", "StreamFlix", "streamflix", "Entertainment", "UPI AutoPay", 490, day(6), last_used_days=3, history=[350, 350, 350]),
        Mandate("m_power", "CityPower Electricity", "citypower", "Utilities", "Utility bill", 1_860, day(7), essential=True, history=[1_770, 1_810, 1_780]),
        Mandate("m_gym", "FitPass Gym", "fitpass", "Fitness", "UPI AutoPay", 1_200, day(8), last_used_days=74, history=[1_200, 1_200, 1_200]),
        Mandate("m_music1", "MusicWave Premium", "musicwave", "Entertainment", "UPI AutoPay", 119, day(9), last_used_days=2, history=[119, 119, 119]),
        Mandate("m_fiber", "FiberNet Broadband", "fibernet", "Utilities", "UPI AutoPay", 999, day(10), essential=True, history=[999, 999, 999]),
        Mandate("m_music2", "MusicWave Duo", "musicwave", "Entertainment", "UPI AutoPay", 149, day(11), last_used_days=41, history=[149, 149, 149]),
    ]
    store.mandates = {item.id: item for item in mandates}
    store.inflows = [Inflow("Salary", 62_000, day(5))]
    return store
