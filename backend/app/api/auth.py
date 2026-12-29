"""认证接口：登录、退出、当前用户、改密。"""
import logging
from uuid import uuid4

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import get_db
from ..core.redis_client import SessionStoreUnavailable, drop_session, save_session
from ..core.security import create_access_token, decode_access_token, hash_password, verify_password
from ..models import User
from ..schemas import ChangePasswordIn, LoginIn, MeOut
from ..services.audit import write_audit
from .deps import COOKIE_NAME, get_current_user

logger = logging.getLogger("portal.auth")
router = APIRouter(tags=["认证"])

COOKIE_MAX_AGE = settings.jwt_expire_hours * 3600


def _set_login_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=COOKIE_MAX_AGE,
        httponly=True,          # 前端 JS 读不到，防 XSS 窃取
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


@router.post("/login")
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username).first()
    if not user or not verify_password(body.password, user.password_hash):
        write_audit(db, body.username, "-", "login", False, "账号或密码错误")
        raise HTTPException(status_code=401, detail="账号或密码错误")
    if not user.is_active:
        write_audit(db, body.username, "-", "login", False, "账号已停用")
        raise HTTPException(status_code=403, detail="账号已停用，请联系管理员")

    jti = uuid4().hex
    token = create_access_token(user.username, user.display_name or user.username, jti)
    try:
        save_session(jti, user.username, COOKIE_MAX_AGE)
    except SessionStoreUnavailable:
        raise HTTPException(status_code=503, detail="会话服务不可用，请联系管理员检查 Redis")
    _set_login_cookie(response, token)
    write_audit(db, user.username, "-", "login", True, "")
    return {"ok": True, "must_change_password": user.must_change_password}


@router.post("/logout")
def logout(
    response: Response,
    portal_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
):
    if portal_token:
        payload = decode_access_token(portal_token)
        if payload:
            drop_session(payload.get("jti", ""))
            write_audit(db, payload.get("sub", "-"), "-", "logout", True, "")
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/me", response_model=MeOut)
def me(user: User = Depends(get_current_user)):
    return MeOut(
        username=user.username,
        display_name=user.display_name or user.username,
        role=user.role,
        must_change_password=user.must_change_password,
    )


@router.post("/change-password")
def change_password(
    body: ChangePasswordIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(body.old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="原密码错误")
    if verify_password(body.new_password, user.password_hash):
        raise HTTPException(status_code=400, detail="新密码不能与原密码相同")

    row = db.query(User).filter(User.id == user.id).first()
    row.password_hash = hash_password(body.new_password)
    row.must_change_password = False
    db.commit()
    write_audit(db, user.username, "-", "change_password", True, "")
    return {"ok": True}
