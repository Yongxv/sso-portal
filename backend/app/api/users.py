"""用户管理（仅管理员）：列表、新增、重置密码、启用停用。"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import hash_password
from ..models import User
from ..services.audit import write_audit
from .deps import get_admin

router = APIRouter(tags=["用户管理"])


class UserCreateIn(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    display_name: str = Field(default="", max_length=64)
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(default="user", pattern="^(admin|user)$")


class UserUpdateIn(BaseModel):
    display_name: str | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    is_active: bool | None = None


def _to_dict(u: User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "display_name": u.display_name,
        "role": u.role,
        "is_active": u.is_active,
        "must_change_password": u.must_change_password,
    }


@router.get("/users")
def list_users(admin: User = Depends(get_admin), db: Session = Depends(get_db)):
    return {"items": [_to_dict(u) for u in db.query(User).order_by(User.id).all()]}


@router.post("/users")
def create_user(body: UserCreateIn, admin: User = Depends(get_admin), db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(status_code=400, detail="账号已存在")
    user = User(
        username=body.username,
        display_name=body.display_name or body.username,
        password_hash=hash_password(body.password),
        role=body.role,
        must_change_password=True,
    )
    db.add(user)
    db.commit()
    write_audit(db, admin.username, "-", "create_user", True, body.username)
    return {"ok": True, "user": _to_dict(user)}


@router.patch("/users/{user_id}")
def update_user(
    user_id: int,
    body: UserUpdateIn,
    admin: User = Depends(get_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if body.display_name is not None:
        user.display_name = body.display_name
    if body.password:
        user.password_hash = hash_password(body.password)
        user.must_change_password = True
    if body.is_active is not None:
        if user.username == admin.username and not body.is_active:
            raise HTTPException(status_code=400, detail="不能停用自己")
        user.is_active = body.is_active
    db.commit()
    write_audit(db, admin.username, "-", "update_user", True, user.username)
    return {"ok": True, "user": _to_dict(user)}
