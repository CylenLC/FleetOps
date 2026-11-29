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


def test_wechat_verification_binding_and_unbinding(client, owner, settings, monkeypatch):
    from io import BytesIO
    from urllib.parse import parse_qs, urlparse

    from pydantic import SecretStr

    from app import security
    from test_fleet import DRIVER_PASSWORD, P, create_driver

    _, driver = create_driver(client, owner, "driver-wechat")
    settings.wechat_app_id = "synthetic-appid"
    settings.wechat_app_secret = SecretStr("synthetic-appsecret")
    observed = []

    def exchange(url, timeout):
        parsed = urlparse(url)
        assert parsed.netloc == "api.weixin.qq.com"
        params = parse_qs(parsed.query)
        assert params["appid"] == ["synthetic-appid"]
        assert params["secret"] == ["synthetic-appsecret"]
        assert params["grant_type"] == ["authorization_code"]
        assert timeout == 5
        observed.append(params["js_code"][0])
        return BytesIO(b'{"openid":"verified-driver","session_key":"private-key"}')

    monkeypatch.setattr(security, "urlopen", exchange)
    assert client.post(P + "/auth/wechat", json={"code": "before-bind"}).status_code == 401
    assert client.post(P + "/auth/wechat/bind", headers=driver,
                       json={"code": "binding", "password": "bad"}).status_code == 422
    bound = client.post(P + "/auth/wechat/bind", headers=driver,
                        json={"code": "binding", "password": DRIVER_PASSWORD})
    assert bound.json()["wechat_bound"] is True
    wx = client.post(P + "/auth/wechat", json={"code": "logging-in"}).json()
    assert wx["user"]["username"] == "driver-wechat"
    assert {"openid", "session_key"}.isdisjoint(wx)
    assert client.post(P + "/auth/wechat/unbind", headers=driver,
                       json={"username": "driver-wechat", "password": DRIVER_PASSWORD}).status_code == 200
    assert client.get(P + "/users/me", headers={"Authorization": "Bearer " + wx["access_token"]}).status_code == 401
    assert client.post(P + "/auth/wechat", json={"code": "after-unbind"}).status_code == 401
    assert observed == ["before-bind", "binding", "logging-in", "after-unbind"]
