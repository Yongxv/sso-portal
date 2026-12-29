"""直链适配器：目标系统暂无免登接口时使用。

只做一件事：把用户带到该系统首页（302），登录由系统自身页面完成。
浏览器记住会话后，后续点击基本等同于直接进入。

config:
  url: http://172.16.4.114:898/root/#/index   # 系统访问地址
"""
from ...models import User
from .base import BaseAdapter, LaunchResult


class DirectLinkAdapter(BaseAdapter):
    type = "direct_link"

    def launch(self, user: User, system: dict, creds: tuple[str, str] | None) -> LaunchResult:
        cfg = system.get("config") or {}
        url = (cfg.get("url") or "").strip()
        if not url:
            return LaunchResult(error="该系统未配置 url（系统访问地址），请在 systems.yaml 中补充")
        return LaunchResult(redirect=url)
