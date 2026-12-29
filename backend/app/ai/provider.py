"""模型调用层：走 OpenAI 兼容协议（火山方舟 / DeepSeek / 通义 等都支持）。

只做一件事：把 messages（+ tools）发给模型，拿回一条 assistant message。
"""
import logging

import httpx

from ..core.config import settings

logger = logging.getLogger("portal.ai.provider")


class LLMNotConfigured(RuntimeError):
    pass


class LLMError(RuntimeError):
    pass


def is_configured() -> bool:
    return bool(settings.llm_api_key and settings.llm_model)


def chat_completion(messages: list[dict], tools: list[dict] | None = None) -> dict:
    """返回 assistant 的 message 字典（可能带 tool_calls）。"""
    if not is_configured():
        raise LLMNotConfigured("未配置 LLM_API_KEY / LLM_MODEL")

    payload: dict = {
        "model": settings.llm_model,
        "messages": messages,
        "temperature": 0.2,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"

    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    try:
        resp = httpx.post(
            url,
            headers={"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=60,
        )
    except httpx.HTTPError as e:
        raise LLMError(f"模型请求失败：{e}") from e

    if resp.status_code != 200:
        raise LLMError(f"模型返回 HTTP {resp.status_code}：{resp.text[:300]}")

    data = resp.json()
    try:
        return data["choices"][0]["message"]
    except (KeyError, IndexError) as e:
        raise LLMError(f"模型返回结构异常：{data}") from e
