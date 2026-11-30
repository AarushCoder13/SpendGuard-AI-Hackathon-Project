"""Stage 5: append-only audit receipts, linked by a SHA-256 hash chain so tampering is detectable."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone


class Ledger:
    def __init__(self) -> None:
        self._receipts: list[dict] = []

    def record(
        self,
        *,
        kind: str,
        status: str,
        summary: str,
        details: dict,
        before: dict | None = None,
        after: dict | None = None,
        undo: dict | None = None,
    ) -> dict:
        prev_hash = self._receipts[-1]["hash"] if self._receipts else "GENESIS"
        receipt = {
            "id": f"RCPT-{len(self._receipts) + 1:04d}",
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "kind": kind,
            "status": status,  # executed | blocked | undone (status is the only field that may change later)
            "summary": summary,
            "details": details,
            "before": before,
            "after": after,
            "undo": undo,
            "prev_hash": prev_hash,
        }
        receipt["hash"] = self._digest(receipt)
        self._receipts.append(receipt)
        return receipt

    @staticmethod
    def _digest(receipt: dict) -> str:
        core = {k: receipt[k] for k in ("id", "timestamp", "kind", "summary", "details", "before", "after", "prev_hash")}
        return hashlib.sha256(json.dumps(core, sort_keys=True, default=str).encode()).hexdigest()

    def export(self) -> list[dict]:
        return list(self._receipts)

    def load(self, receipts: list[dict]) -> None:
        self._receipts = list(receipts)

    def get(self, receipt_id: str) -> dict | None:
        return next((r for r in self._receipts if r["id"] == receipt_id), None)

    def all(self) -> list[dict]:
        return list(self._receipts)

    def verify(self) -> bool:
        prev = "GENESIS"
        for r in self._receipts:
            if r["prev_hash"] != prev or r["hash"] != self._digest(r):
                return False
            prev = r["hash"]
        return True

    @staticmethod
    def public(receipt: dict) -> dict:
        """What the API exposes: the internal undo payload is replaced by a simple flag."""
        out = {k: v for k, v in receipt.items() if k != "undo"}
        out["undoable"] = receipt["undo"] is not None and receipt["status"] == "executed"
        out["short_hash"] = receipt["hash"][:10]
        return out
