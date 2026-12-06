import pytest

from app.api import deps


@pytest.fixture(autouse=True)
def isolate_internal_auth(monkeypatch):
    """Keep ordinary tests independent from developer .env secrets."""
    monkeypatch.setattr(deps.settings, "internal_api_key", "")
