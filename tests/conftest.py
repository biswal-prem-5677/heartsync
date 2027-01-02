import pytest

from backend import bonds, limits


@pytest.fixture(autouse=True)
def no_quota_database(monkeypatch):
    monkeypatch.setattr(bonds, "bond", lambda uid, who: (0, 0))
    monkeypatch.setattr(bonds, "grow", lambda uid, who: None)
    monkeypatch.setattr(limits, "allow", lambda uid, kind: True)
    monkeypatch.setattr(limits, "refund", lambda uid, kind: None)
