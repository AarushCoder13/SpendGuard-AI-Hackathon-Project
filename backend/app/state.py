"""Process-wide state: the user's data and audit ledger, saved to a local JSON file after every change."""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from .audit.ledger import Ledger
from .bank.store import BankStore
from .config import settings

LOCK = threading.RLock()


class AppState:
    def __init__(self, path: Path | None) -> None:
        self.path = path
        self.store = BankStore()
        self.ledger = Ledger()
        self.load()

    def load(self) -> None:
        if not self.path or not Path(self.path).exists():
            return
        try:
            raw = json.loads(Path(self.path).read_text(encoding="utf-8"))
            self.store = BankStore.from_dict(raw.get("store", {}))
            self.ledger.load(raw.get("receipts", []))
        except Exception:
            # Unreadable file: keep it for inspection and start clean instead of crashing.
            Path(self.path).replace(Path(self.path).with_suffix(".corrupt.json"))
            self.store, self.ledger = BankStore(), Ledger()

    def save(self) -> None:
        if not self.path:
            return
        path = Path(self.path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"store": self.store.to_dict(), "receipts": self.ledger.export()}, indent=2), encoding="utf-8")
        os.replace(tmp, path)

    def clear(self) -> None:
        self.store, self.ledger = BankStore(), Ledger()
        self.save()


state = AppState(settings.data_file)
