import pytest
from fastapi.testclient import TestClient

from backend.app.audit.ledger import Ledger
from backend.app.bank.store import BankStore
from backend.app.main import app
from backend.app.state import state

from . import fixtures


@pytest.fixture()
def client():
    """API client preloaded with sample data (case A + case B + duplicate). Nothing is written to disk."""
    state.path = None
    state.store = fixtures.build("demo")
    state.ledger = Ledger()
    return TestClient(app)


@pytest.fixture()
def empty_client():
    """API client for a brand-new user with no data."""
    state.path = None
    state.store = BankStore()
    state.ledger = Ledger()
    return TestClient(app)


def option(dash, finding_prefix, kind, nth=0):
    alert = next(a for a in dash["alerts"] if a["id"].startswith(finding_prefix))
    return [o for o in alert["options"] if o["kind"] == kind][nth]


def approve(opt):
    return {"option_id": opt["id"], "consent": {"approved": True, **opt["consent"]}}
