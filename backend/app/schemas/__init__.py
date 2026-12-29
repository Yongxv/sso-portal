"""接口出入参定义（Pydantic）。"""
from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordIn(BaseModel):
    old_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)


class MeOut(BaseModel):
    username: str
    display_name: str
    role: str
    must_change_password: bool


class BindIn(BaseModel):
    system_id: str
    account: str = Field(min_length=1, max_length=128)
    password: str = Field(default="", max_length=256)


class SystemOut(BaseModel):
    id: str
    name: str
    desc: str
    icon: str
    color: str
    adapter: str
    bind_required: bool
    bind_optional: bool
    bound: bool
    ready: bool = True


class PortalOut(BaseModel):
    title: str
    subtitle: str
    systems: list[SystemOut]
