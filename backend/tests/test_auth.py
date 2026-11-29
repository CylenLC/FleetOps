from datetime import datetime, timedelta, timezone

import jwt

from conftest import OWNER_PASSWORD, login


def test_session_logout_and_password_rotation(client, owner):
    assert client.get("/api/v1/health").json()["status"] == "ok"
    assert client.get("/api/v1/users/me", headers=owner).json()["role"] == "owner"
    assert client.get("/api/v1/users/me").status_code == 401
    assert client.post("/api/v1/auth/login", json={"username": "owner", "password": "wrong"}).status_code == 401
    assert client.post("/api/v1/auth/logout", headers=owner).status_code == 200
    assert client.get("/api/v1/users/me", headers=owner).status_code == 401
    fresh = login(client, "owner", OWNER_PASSWORD)
    response = client.post("/api/v1/users/me/password", headers=fresh,
                           json={"old_password": OWNER_PASSWORD, "new_password": "new-pytest-password"})
    assert response.status_code == 200
    assert client.get("/api/v1/users/me", headers=fresh).status_code == 401
    assert login(client, "owner", "new-pytest-password")


def test_expired_token_and_unconfigured_wechat(client, settings):
    now = datetime.now(timezone.utc)
    value = jwt.encode({"sub": "1", "iss": "fleetops", "ver": 0, "iat": now - timedelta(hours=2),
                        "exp": now - timedelta(hours=1)}, settings.jwt_secret.get_secret_value(), algorithm="HS256")
    assert client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {value}"}).status_code == 401
    assert client.post("/api/v1/auth/wechat", json={"code": "unconfigured"}).status_code == 503
