"""系统清单、账号绑定、免登跳转（核心接口）。"""
import html as html_mod
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from ..core.config import find_system, portal_config
from ..core.database import get_db
from ..models import User
from ..schemas import BindIn, PortalOut
from ..services.adapters import get_adapter
from ..services.audit import write_audit
from ..services.bindings import (
    bound_system_ids,
    delete_credentials,
    get_credentials,
    save_credentials,
)
from .deps import get_current_user

logger = logging.getLogger("portal.systems")
router = APIRouter(tags=["系统与免登"])

#: 需要用户先绑定账号才能用的适配器
BIND_REQUIRED = {"form_forward", "manual_fill"}
#: 绑定可选（绑了体验更好，不绑也能进）的适配器
BIND_OPTIONAL = {"nc_sso", "token_redirect"}
#: 各适配器判断“地址是否已配置”的字段
READY_KEYS = {
    "nc_sso": "base_url",
    "token_redirect": "url_template",
    "form_forward": "login_url",
    "direct_link": "url",
    "manual_fill": "url",
}


def _is_ready(adapter: str, system: dict) -> bool:
    key = READY_KEYS.get(adapter)
    if not key:
        return True
    cfg = system.get("config") or {}
    return bool(str(cfg.get(key) or "").strip())


@router.get("/systems", response_model=PortalOut)
def list_systems(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cfg = portal_config()
    bound = bound_system_ids(db, user.id)
    systems = []
    for s in cfg["systems"]:
        adapter = s.get("adapter", "")
        systems.append(
            {
                "id": s["id"],
                "name": s.get("name", s["id"]),
                "desc": s.get("desc", ""),
                "icon": s.get("icon", s.get("name", s["id"])[:3]),
                "color": s.get("color", "#2563eb"),
                "adapter": adapter,
                "bind_required": adapter in BIND_REQUIRED,
                "bind_optional": adapter in BIND_OPTIONAL,
                "bound": s["id"] in bound,
                "ready": _is_ready(adapter, s),
            }
        )
    portal = cfg.get("portal") or {}
    return PortalOut(
        title=portal.get("title", "统一门户"),
        subtitle=portal.get("subtitle", ""),
        systems=systems,
    )


@router.post("/bindings")
def bind(body: BindIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    system = find_system(body.system_id)
    if not system:
        raise HTTPException(status_code=404, detail="系统不存在")
    save_credentials(db, user.id, body.system_id, body.account.strip(), body.password)
    write_audit(db, user.username, body.system_id, "bind", True, f"account={body.account}")
    return {"ok": True}


@router.delete("/bindings/{system_id}")
def unbind(system_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ok = delete_credentials(db, user.id, system_id)
    write_audit(db, user.username, system_id, "unbind", ok, "")
    if not ok:
        raise HTTPException(status_code=404, detail="未找到绑定记录")
    return {"ok": True}


@router.get("/bindings/{system_id}/credentials")
def reveal_credentials(
    system_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """读取本人在某系统的账号密码明文，供「账号速填」面板显示与复制。"""
    system = find_system(system_id)
    if not system:
        raise HTTPException(status_code=404, detail="系统不存在")
    creds = get_credentials(db, user.id, system_id)
    if not creds:
        raise HTTPException(status_code=404, detail="还没有绑定该系统的账号")
    account, password = creds
    write_audit(db, user.username, system_id, "reveal", True, "读取账号密码")
    return {"system_id": system_id, "account": account, "password": password}


@router.get("/sso/{system_id}/launch")
def launch(
    system_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """点击系统卡片时打开：成功则 302 到目标系统，代填模式返回自动提交页面。"""
    system = find_system(system_id)
    if not system:
        raise HTTPException(status_code=404, detail="系统不存在")

    creds = get_credentials(db, user.id, system_id)
    try:
        adapter = get_adapter(system["adapter"])
        result = adapter.launch(user, system, creds)
    except Exception as e:
        logger.exception("适配器异常 system=%s", system_id)
        result = None
        error = f"适配器执行异常：{e}"
    else:
        error = result.error

    client_ip = request.client.host if request.client else ""

    if error:
        write_audit(db, user.username, system_id, "launch", False, f"{client_ip} {error}")
        return _error_page(system, error)
    if result and result.redirect:
        write_audit(db, user.username, system_id, "launch", True, f"{client_ip} {result.redirect}")
        return RedirectResponse(result.redirect, status_code=302)
    if result and result.html:
        write_audit(db, user.username, system_id, "launch", True, f"{client_ip} form_forward")
        return HTMLResponse(result.html)

    write_audit(db, user.username, system_id, "launch", False, f"{client_ip} 适配器未返回结果")
    return _error_page(system, "适配器未返回任何结果，请检查该系统配置")


def _error_page(system: dict, message: str) -> HTMLResponse:
    name = html_mod.escape(str(system.get("name", system["id"])))
    body = html_mod.escape(message)
    return HTMLResponse(
        f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{name} · 免登失败</title>
<style>
  body{{margin:0;background:#f5f7fb;font-family:"Microsoft YaHei",-apple-system,sans-serif;color:#333}}
  .box{{max-width:620px;margin:14vh auto;background:#fff;border-radius:14px;padding:36px 44px;
        box-shadow:0 8px 30px rgba(15,35,95,.08)}}
  h2{{margin:0 0 16px;font-size:20px;color:#d93f3f}}
  pre{{white-space:pre-wrap;word-break:break-all;line-height:1.75;font-size:14px;
       background:#fafbfe;border:1px solid #eef1f7;border-radius:10px;padding:16px 18px;margin:0 0 20px}}
  a{{color:#2563eb;text-decoration:none;font-size:14px}}
</style></head>
<body><div class="box">
  <h2>『{name}』免登失败</h2>
  <pre>{body}</pre>
  <a href="javascript:history.back()">← 返回门户</a>
</div></body></html>""",
        status_code=200,
    )
