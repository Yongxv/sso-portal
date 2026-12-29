"""用友 NC 官方免登适配器。

链路（NC 自带 ssoRegServlet 机制，无需客开）：
  1) GET  {base}/service/ssoRegServlet?userCode=编码&busiCenter=帐套  → 返回 ssoKey
  2) 302  {base}/loginnc.jsp?ssoKey=xxx                              → 浏览器免登进入 NC

前置条件：NC 服务器 {NCHOME}/ierp/sf/ssoConfig.xml 中把门户服务器 IP 加入信任列表。
"""
import logging
import urllib.parse

import httpx

from ...models import User
from .base import BaseAdapter, LaunchResult

logger = logging.getLogger("portal.adapter.nc")


class NCAdapter(BaseAdapter):
    type = "nc_sso"

    def launch(self, user: User, system: dict, creds: tuple[str, str] | None) -> LaunchResult:
        cfg = system.get("config") or {}
        base = (cfg.get("base_url") or "").rstrip("/")
        if not base:
            return LaunchResult(error="该系统未配置 base_url（NC 服务器地址）")

        # NC 用户编码：优先使用用户绑定在 NC 的账号，未绑定则回退门户账号名
        user_code = creds[0] if creds else user.username

        params = {"userCode": user_code}
        if cfg.get("busi_center"):
            params["busiCenter"] = str(cfg["busi_center"])
        if cfg.get("group_code"):
            params["groupCode"] = str(cfg["group_code"])
        if cfg.get("lang_code"):
            params["langCode"] = str(cfg["lang_code"])

        try:
            resp = httpx.get(
                f"{base}/service/ssoRegServlet",
                params=params,
                timeout=cfg.get("timeout", 10),
                follow_redirects=False,
            )
        except httpx.HTTPError as e:
            logger.warning("连接 NC 失败：%s", e)
            return LaunchResult(error=f"无法连接 NC 服务器（{base}）：{e}")

        sso_key = (resp.text or "").strip()
        bad = (
            resp.status_code != 200
            or not sso_key
            or "Exception" in sso_key
            or "错误" in sso_key
            or "<html" in sso_key.lower()
        )
        if bad:
            return LaunchResult(
                error=(
                    f"NC 返回异常（HTTP {resp.status_code}）：{sso_key[:300]}\n\n"
                    f"排查顺序：\n"
                    f"1) 账号『{user_code}』在 NC 中是否存在且已启用；\n"
                    f"2) NC 服务器 {{NCHOME}}/ierp/sf/ssoConfig.xml 是否已加入门户服务器 IP；\n"
                    f"3) 门户服务器能否访问 {base}；\n"
                    f"4) 多帐套环境下 busiCenter 是否正确。"
                )
            )

        login_url = f"{base}/loginnc.jsp?ssoKey={urllib.parse.quote(sso_key)}"
        return LaunchResult(redirect=login_url)

    def fetch_todos(self, user: User, system: dict, creds: tuple[str, str] | None) -> list:
        # 二期待办同步：需 NC 开放待办/审批查询接口（不同版本差异较大，接入时按实际接口实现）
        return []
