"""账密速填适配器（manual_fill）。

适用场景：目标系统是前端 SPA（登录走 JS + JSON 接口，还带图形验证码），
服务端拼表单 POST 那条路走不通（form_forward 只适合传统表单登录）。

做法：用户在门户里绑定自己的账号密码（加密存库），点卡片时门户弹出「账号速填」面板，
一键复制账号 / 密码，再点「打开登录页」跳到目标系统粘贴登录。
launch 接口只负责 302 到系统登录页，顺带留一条审计记录。
"""
from ...models import User
from .base import BaseAdapter, LaunchResult


class ManualFillAdapter(BaseAdapter):
    type = "manual_fill"

    def launch(self, user: User, system: dict, creds: tuple[str, str] | None) -> LaunchResult:
        url = str((system.get("config") or {}).get("url") or "").strip()
        if not url:
            return LaunchResult(error="该系统的登录地址还没配置（config.url）")
        return LaunchResult(redirect=url)
