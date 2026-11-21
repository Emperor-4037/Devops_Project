import pytest
from fastapi.testclient import TestClient

from agent.config import get_settings


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    db = tmp_path / "audit.db"
    monkeypatch.setenv("DB_PATH", str(db))
    get_settings.cache_clear()
    yield db
    get_settings.cache_clear()


@pytest.fixture
def client(tmp_db):
    from agent.main import app

    with TestClient(app) as c:
        yield c
