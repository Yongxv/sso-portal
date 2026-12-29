"""客户端类系统适配器：NC（Uclient）、TC（Teamcenter）这类只能装客户端用的系统。

网页没法触发客户端启动，所以点击卡片返回一页「连接信息说明」：
客户端名称、服务器/应用地址、下载路径、注意事项，并带一键复制。

config:
  client:         客户端名称，如 "用友 Uclient"
  server_address: 服务器/应用地址，如 "172.16.100.181:80"
  download_path:  安装包共享路径，如 "\\\\172.16.98.2\\soft"
  note:           补充说明（账号怎么申请、密码怎么重置）
"""
import html as html_mod

from ...models import User
from .base import BaseAdapter, LaunchResult

_PAGE = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>{name} · 客户端说明</title>
<style>
  *{{box-sizing:border-box}}
  body{{margin:0;background:#f5f7fb;font-family:"Microsoft YaHei",-apple-system,sans-serif;color:#25324a}}
  .wrap{{max-width:720px;margin:32px auto;padding:0 20px}}
  .card{{background:#fff;border:1px solid #e8edf6;border-radius:14px;padding:26px 28px;margin-bottom:16px}}
  .badge{{display:inline-block;background:#eef3ff;color:#2563eb;font-size:12px;
         padding:4px 10px;border-radius:999px;margin-bottom:14px}}
  h1{{margin:0 0 10px;font-size:20px}}
  .lead{{margin:0 0 20px;color:#61708b;font-size:13.5px;line-height:1.7}}
  .row{{display:flex;align-items:center;gap:12px;padding:12px 0;border-top:1px solid #f1f4fa}}
  .row:first-of-type{{border-top:none}}
  .k{{flex:0 0 110px;color:#7b8aa5;font-size:13px}}
  .v{{flex:1;font-size:13.5px;font-family:Consolas,Menlo,monospace;word-break:break-all}}
  .v.empty{{color:#c0392b;font-family:inherit}}
  button{{border:1px solid #d9e2f2;background:#fff;color:#3b4a63;font-size:12.5px;
          padding:5px 12px;border-radius:8px;cursor:pointer}}
  button:hover{{border-color:#2563eb;color:#2563eb}}
  .tip{{background:#fff8e6;border:1px solid #ffe9b8;color:#8a6100;font-size:13px;
        line-height:1.7;border-radius:10px;padding:14px 16px}}
  .steps{{margin:0;padding-left:20px;color:#3b4a63;font-size:13.5px;line-height:1.9}}
</style></head>
<body><div class="wrap">
  <div class="card">
    <span class="badge">客户端系统 · 网页无法直接打开</span>
    <h1>{name}</h1>
    <p class="lead">{desc}</p>
    <div class="row"><span class="k">客户端</span><span class="v">{client}</span></div>
    <div class="row"><span class="k">服务器地址</span><span class="v {addr_cls}">{address}</span>
      {addr_copy}</div>
    <div class="row"><span class="k">安装包位置</span><span class="v">{download}</span>
      {down_copy}</div>
  </div>

  <div class="card">
    <h1 style="font-size:15px">怎么用</h1>
    <ol class="steps">
      <li>从上面的共享路径取安装包，复制到本机桌面后再安装；</li>
      <li>打开客户端，在“添加应用地址 / 服务器”里填入上面的服务器地址；</li>
      <li>用门户同一套工号登录（首次登录会要求改初始密码）。</li>
    </ol>
  </div>

  {note_block}
</div>
<script>
document.querySelectorAll('[data-copy]').forEach(function (b) {{
  b.addEventListener('click', function () {{
    var t = b.getAttribute('data-copy');
    navigator.clipboard.writeText(t).then(function () {{
      b.textContent = '已复制';
      setTimeout(function () {{ b.textContent = '复制'; }}, 1500);
    }});
  }});
}});
</script>
</body></html>"""


class ClientAppAdapter(BaseAdapter):
    type = "client_app"

    def launch(self, user: User, system: dict, creds: tuple[str, str] | None) -> LaunchResult:
        cfg = system.get("config") or {}
        name = html_mod.escape(str(system.get("name", system["id"])))
        desc = html_mod.escape(str(system.get("desc", "")))
        client = html_mod.escape(str(cfg.get("client") or "见 IT 公告"))
        address = str(cfg.get("server_address") or "").strip()
        download = str(cfg.get("download_path") or "").strip()
        note = str(cfg.get("note") or "").strip()

        addr_html = html_mod.escape(address) if address else "待补充（问系统对接人）"
        addr_cls = "" if address else "empty"
        addr_copy = (
            f'<button data-copy="{html_mod.escape(address)}">复制</button>' if address else ""
        )

        down_html = html_mod.escape(download) if download else "待补充"
        down_copy = (
            f'<button data-copy="{html_mod.escape(download)}">复制</button>' if download else ""
        )

        note_block = (
            f'<div class="tip">{html_mod.escape(note)}</div>' if note else ""
        )

        page = _PAGE.format(
            name=name,
            desc=desc,
            client=client,
            address=addr_html,
            addr_cls=addr_cls,
            addr_copy=addr_copy,
            download=down_html,
            down_copy=down_copy,
            note_block=note_block,
        )
        return LaunchResult(html=page)
