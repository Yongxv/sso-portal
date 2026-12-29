"""账密代填适配器（过渡方案）：目标系统没有任何免登接口时使用。

原理：门户加密保存用户在该系统的账号密码，点击时返回一个“自动提交”的
表单页面，浏览器向目标系统登录接口 POST，完成登录。

注意：能否成功取决于目标登录页的表单结构，需在 systems.yaml 的
config.username_field / password_field / extra_fields 中配准字段名。
"""
import html as html_mod
import logging

from ...models import User
from .base import BaseAdapter, LaunchResult

logger = logging.getLogger("portal.adapter.form")


class FormForwardAdapter(BaseAdapter):
    type = "form_forward"

    def launch(self, user: User, system: dict, creds: tuple[str, str] | None) -> LaunchResult:
        cfg = system.get("config") or {}
        login_url = cfg.get("login_url") or ""
        if not login_url:
            return LaunchResult(error="该系统未配置 login_url（登录页地址）")

        if not creds:
            return LaunchResult(
                error=f"尚未绑定『{system.get('name', system['id'])}』的账号密码。\n\n"
                      f"请回到门户，点击该卡片上的『绑定账号』填写后重试。"
            )
        account, password = creds
        if not password:
            return LaunchResult(error="绑定的密码为空，请重新绑定账号")

        fields = {
            cfg.get("username_field", "username"): account,
            cfg.get("password_field", "password"): password,
            **(cfg.get("extra_fields") or {}),
        }
        rows = "".join(
            f'<input type="hidden" name="{html_mod.escape(str(k))}" value="{html_mod.escape(str(v))}">'
            for k, v in fields.items()
        )
        name = html_mod.escape(str(system.get("name", system["id"])))
        page = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>正在登录 {name}…</title></head>
<body onload="document.getElementById('sso-form').submit()">
  <p style="font-family:'Microsoft YaHei',sans-serif;text-align:center;margin-top:18vh;color:#555">
    正在登录 {name}，请稍候…
  </p>
  <form id="sso-form" method="post" action="{html_mod.escape(login_url)}">{rows}</form>
</body>
</html>"""
        return LaunchResult(html=page)
