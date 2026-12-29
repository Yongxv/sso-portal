"""token 跳转适配器：目标系统提供“带 token 的免登 URL”时使用。

url_template 支持占位符：
  {token}   门户生成的一次性随机 token
  {account} 用户绑定的系统账号（未绑定则用门户账号名）

示例：http://srm.example.com/sso?token={token}&account={account}
"""
import logging
import secrets

from ...models import User
from .base import BaseAdapter, LaunchResult

logger = logging.getLogger("portal.adapter.token")


class TokenRedirectAdapter(BaseAdapter):
    type = "token_redirect"

    def launch(self, user: User, system: dict, creds: tuple[str, str] | None) -> LaunchResult:
        cfg = system.get("config") or {}
        template = cfg.get("url_template") or ""
        if not template:
            return LaunchResult(error="该系统未配置 url_template（免登地址模板）")

        account = creds[0] if creds else user.username
        token = secrets.token_urlsafe(24)

        try:
            url = template.format(token=token, account=account)
        except (KeyError, IndexError, ValueError) as e:
            return LaunchResult(error=f"url_template 占位符有误：{e}")

        return LaunchResult(redirect=url)
