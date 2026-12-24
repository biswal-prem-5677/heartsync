import pytest

from backend import limits


@pytest.fixture(autouse=True)
def no_quota_database(monkeypatch):
    monkeypatch.setattr(limits, "allow", lambda uid, kind: True)
    monkeypatch.setattr(limits, "refund", lambda uid, kind: None)
