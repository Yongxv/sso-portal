"""适配器注册表：systems.yaml 的 adapter 字段 → 适配器实例。

新接一个系统：
  - 通用能力（token 跳转 / 账密代填）→ 只改 systems.yaml，不动代码；
  - 特殊协议（如 NC 的 ssoRegServlet）→ 新增一个子类并在此注册。
"""
from .base import BaseAdapter, LaunchResult, TodoItem
from .client_app import ClientAppAdapter
from .direct import DirectLinkAdapter
from .form_forward import FormForwardAdapter
from .manual import ManualFillAdapter
from .nc import NCAdapter
from .token import TokenRedirectAdapter

_registry: dict[str, BaseAdapter] = {
    "nc_sso": NCAdapter(),
    "token_redirect": TokenRedirectAdapter(),
    "form_forward": FormForwardAdapter(),
    "direct_link": DirectLinkAdapter(),
    "client_app": ClientAppAdapter(),
    "manual_fill": ManualFillAdapter(),
}


def get_adapter(adapter_type: str) -> BaseAdapter:
    adapter = _registry.get(adapter_type)
    if adapter is None:
        raise ValueError(f"未知适配器类型：{adapter_type}，可选：{sorted(_registry)}")
    return adapter


def available_adapters() -> list[str]:
    return sorted(_registry)


__all__ = ["BaseAdapter", "LaunchResult", "TodoItem", "get_adapter", "available_adapters"]
