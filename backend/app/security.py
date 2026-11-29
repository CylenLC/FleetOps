from datetime import datetime, timedelta, timezone
import json
from typing import Annotated
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from .api.shared import DB, fail
from .models import Driver, User

hasher = PasswordHasher()
dummy_hash = hasher.hash("fleetops-never-valid-account")
bearer = HTTPBearer(auto_error=False)


def matches(password, hashed):
    try:
        return hasher.verify(hashed, password)
    except (VerificationError, InvalidHashError):
        return False


def token(settings, user):
    current = datetime.now(timezone.utc)
    expires = current + timedelta(minutes=settings.token_minutes)
    claims = {"sub": str(user.id), "ver": user.token_version,
              "iat": current, "exp": expires, "iss": "fleetops"}
    return {"access_token": jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm="HS256"),
            "token_type": "bearer", "expires_at": expires}


def authenticated(request: Request, db: DB,
                  credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None:
        fail(401, "authentication_required", "请先登录")
    settings = request.app.state.settings
    try:
        claims = jwt.decode(credentials.credentials, settings.jwt_secret.get_secret_value(),
                            algorithms=["HS256"], issuer="fleetops",
                            options={"require": ["sub", "ver", "exp", "iat", "iss"]})
        user_id = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        fail(401, "invalid_token", "登录已过期，请重新登录")
    user = db.get(User, user_id)
    if not user or not user.active or user.token_version != claims["ver"]:
        fail(401, "invalid_session", "账号已停用或登录已失效")
    return user


Current = Annotated[User, Depends(authenticated)]


def require_owner(user: Current):
    if user.role != "owner":
        fail(403, "forbidden", "仅老板可以执行此操作")
    return user


Owner = Annotated[User, Depends(require_owner)]


def driver_for(db, user):
    driver = db.scalar(select(Driver).where(Driver.user_id == user.id))
    if driver is None:
        fail(403, "driver_required", "当前账号没有司机档案")
    return driver


def wechat_identity(settings, code):
    if not settings.wechat_app_id:
        fail(503, "wechat_unavailable", "服务端尚未配置微信登录")
    parameters = urlencode({
        "appid": settings.wechat_app_id,
        "secret": settings.wechat_app_secret.get_secret_value(),
        "js_code": code,
        "grant_type": "authorization_code",
    })
    try:
        with urlopen("https://api.weixin.qq.com/sns/jscode2session?" + parameters, timeout=5) as response:
            data = json.loads(response.read(32_769))
    except (URLError, TimeoutError, ValueError, UnicodeError):
        fail(502, "wechat_unavailable", "微信身份验证暂不可用")
    if not isinstance(data, dict) or data.get("errcode") or not isinstance(data.get("openid"), str) or not 1 <= len(data["openid"]) <= 128:
        fail(401, "wechat_code_invalid", "微信登录凭证无效，请重试")
    return data["openid"]
