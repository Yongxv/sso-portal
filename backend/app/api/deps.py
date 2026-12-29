"""认证依赖：从 Cookie 取 JWT → 校验签名 → 校验 Redis 会话 → 取用户。"""
from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.redis_client import session_exists
from ..core.security import decode_access_token
from ..models import User

COOKIE_NAME = "portal_token"


def get_current_user(
    portal_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not portal_token:
        raise HTTPException(status_code=401, detail="未登录")
    payload = decode_access_token(portal_token)
    if not payload:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    if not session_exists(payload.get("jti", "")):
        raise HTTPException(status_code=401, detail="会话已失效，请重新登录")
    user = db.query(User).filter(User.username == payload["sub"]).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="用户不存在或已停用")
    return user


def get_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return user
