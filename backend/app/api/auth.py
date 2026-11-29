from fastapi import APIRouter, Request
from sqlalchemy import select

from ..models import Driver, User
from ..schemas import Credentials, PasswordChange, WechatBind, WechatCode
from ..security import Current, dummy_hash, fail, hasher, matches, token, wechat_identity
from .shared import DB, audit

router = APIRouter(tags=["认证"])


def profile(db, user):
    driver = db.scalar(select(Driver).where(Driver.user_id == user.id)) if user.role == "driver" else None
    return {"id": user.id, "username": user.username, "name": user.name, "role": user.role,
            "driver_id": driver.id if driver else None, "phone": driver.phone if driver else None,
            "wechat_bound": bool(user.wechat_openid)}


def session_result(request, db, user):
    return {**token(request.app.state.settings, user), "user": profile(db, user)}


@router.post("/auth/login")
def login(request: Request, body: Credentials, db: DB):
    user = db.scalar(select(User).where(User.username == body.username.strip().lower()))
    valid = matches(body.password, user.password_hash if user else dummy_hash)
    if not valid or not user or not user.active:
        fail(401, "invalid_credentials", "账号或密码错误，或账号已停用")
    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(body.password)
        db.commit()
    return session_result(request, db, user)


@router.get("/users/me")
def me(db: DB, user: Current):
    return profile(db, user)


@router.post("/auth/logout")
def logout(db: DB, user: Current):
    user.token_version += 1
    db.commit()
    return {"ok": True}


@router.post("/users/me/password")
def change_password(body: PasswordChange, db: DB, user: Current):
    if not matches(body.old_password, user.password_hash):
        fail(422, "incorrect_password", "当前密码不正确")
    user.password_hash = hasher.hash(body.new_password)
    user.token_version += 1
    audit(db, user, "change_password", user)
    db.commit()
    return {"ok": True}


@router.post("/auth/wechat")
def wechat(request: Request, body: WechatCode, db: DB):
    # Release the SQLite writer while waiting for the external identity provider.
    db.rollback()
    openid = wechat_identity(request.app.state.settings, body.code)
    db.connection().exec_driver_sql("BEGIN")
    user = db.scalar(select(User).where(User.wechat_openid == openid, User.role == "driver"))
    if not user or not user.active:
        fail(401, "wechat_not_bound", "请先使用司机账号密码登录并绑定微信")
    return session_result(request, db, user)


@router.post("/auth/wechat/bind")
def bind(request: Request, body: WechatBind, db: DB, user: Current):
    if user.role != "driver":
        fail(403, "driver_required", "仅司机账号可绑定微信")
    if not matches(body.password, user.password_hash):
        fail(422, "incorrect_password", "当前密码不正确")
    user_id, version = user.id, user.token_version
    db.rollback()
    openid = wechat_identity(request.app.state.settings, body.code)
    db.connection().exec_driver_sql("BEGIN IMMEDIATE")
    user = db.get(User, user_id)
    if not user or not user.active or user.token_version != version:
        fail(401, "invalid_session", "账号已停用或登录已失效")
    if user.wechat_openid and user.wechat_openid != openid:
        fail(409, "wechat_already_bound", "请先解绑当前微信")
    other = db.scalar(select(User).where(User.wechat_openid == openid))
    if other and other.id != user.id:
        fail(409, "wechat_already_bound", "此微信已绑定其他司机账号")
    if not user.wechat_openid:
        user.wechat_openid = openid
        audit(db, user, "wechat_bind", user)
        db.commit()
    return profile(db, user)


@router.post("/auth/wechat/unbind")
def unbind(body: Credentials, db: DB, user: Current):
    if user.role != "driver":
        fail(403, "driver_required", "仅司机账号可解绑微信")
    if body.username.strip().lower() != user.username or not matches(body.password, user.password_hash):
        fail(422, "incorrect_password", "当前账号或密码不正确")
    if user.wechat_openid:
        user.wechat_openid = None
        user.token_version += 1
        audit(db, user, "wechat_unbind", user)
        db.commit()
    return {"ok": True}
