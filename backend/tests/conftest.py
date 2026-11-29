import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.cli import migrate
from app.config import Settings
from app.db import make_engine
from app.main import create_app
from app.models import User
from app.security import hasher

OWNER_PASSWORD = "owner-for-pytest-local"


@pytest.fixture
def settings(tmp_path):
    config = Settings(environment="test", db_path=tmp_path / "db/fleetops.db",
                      upload_path=tmp_path / "uploads", jwt_secret="pytest-fleetops-key-with-more-than-32-characters")
    engine = make_engine(config.db_path)
    migrate(engine)
    with Session(engine) as db:
        db.add(User(username="owner", name="测试老板", role="owner", password_hash=hasher.hash(OWNER_PASSWORD)))
        db.commit()
    engine.dispose()
    return config


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as http:
        yield http


@pytest.fixture
def owner(client):
    return login(client, "owner", OWNER_PASSWORD)


def login(client, username, password):
    response = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}
