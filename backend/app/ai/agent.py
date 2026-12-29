"""Agent 主循环：模型说要调工具 → 本地执行 → 结果喂回模型 → 出最终答复。

未配置模型 Key 时自动降级为规则应答（关键词匹配），保证页面随时可用。
"""
import json
import logging

from sqlalchemy.orm import Session

from ..core.config import portal_config
from ..models import User
from .provider import LLMError, chat_completion, is_configured
from .tools import TOOLS, dump, execute_tool

logger = logging.getLogger("portal.ai.agent")

SYSTEM_PROMPT = """你是「星宇统一门户」的内置助手，服务对象是公司内部员工。

职责：
1. 帮用户查他在各业务系统里的未完成待办；
2. 告诉他门户里接入了哪些系统、账号是否已绑定；
3. 帮他直接打开某个系统（调用 open_system，系统会生成免登入口）。

规则：
- 涉及待办、系统清单、打开系统时，必须调用工具拿真实数据，不要凭印象编造。
- 还没有数据时（例如待办表为空），如实说明「当前没有待办数据」，不要虚构单据号或金额。
- 回答用中文，简洁，先给结论再给细节；不要输出 Markdown 表格。
- 不要暴露内部工具名、接口路径等技术细节。
"""


def run(db: Session, user: User, message: str, history: list[dict] | None = None) -> dict:
    """返回 {"reply": str, "actions": [{type, system_id, name, url}], "mode": "llm"|"rule"}"""
    if not is_configured():
        return _rule_reply(db, user, message)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for h in (history or [])[-8:]:
        role = h.get("role")
        content = h.get("content")
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": str(content)[:2000]})
    messages.append({"role": "user", "content": message})

    actions: list[dict] = []
    try:
        for _ in range(4):  # 最多 4 轮工具调用，防死循环
            msg = chat_completion(messages, TOOLS)
            messages.append(msg)
            calls = msg.get("tool_calls") or []
            if not calls:
                return {"reply": (msg.get("content") or "").strip(), "actions": actions, "mode": "llm"}

            for call in calls:
                fn = call.get("function", {})
                name = fn.get("name", "")
                try:
                    args = json.loads(fn.get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {}
                result = execute_tool(name, args, db, user)
                if name == "open_system" and result.get("url"):
                    actions.append({"type": "open", "system_id": result["system_id"], "name": result.get("name"), "url": result["url"]})
                messages.append({"role": "tool", "tool_call_id": call.get("id", ""), "content": dump(result)})

        return {"reply": "我暂时没能完成这次查询，换个说法再试一次？", "actions": actions, "mode": "llm"}
    except LLMError as e:
        logger.warning("模型调用失败，降级为规则应答：%s", e)
        fallback = _rule_reply(db, user, message)
        fallback["reply"] = f"（模型服务暂时不可用，已切换为本地应答）\n{fallback['reply']}"
        return fallback


# ---------------- 规则应答（未配置模型时的兜底） ----------------

def _rule_reply(db: Session, user: User, message: str) -> dict:
    text = (message or "").strip()
    cfg = portal_config()
    systems = cfg["systems"]

    # 打开某系统
    for keyword in ("打开", "进入", "跳转", "进去"):
        if keyword in text:
            for s in systems:
                names = {s["id"], s.get("name", ""), s.get("desc", "")}
                if any(n and n in text for n in names):
                    return {
                        "reply": f"已为你准备好『{s.get('name', s['id'])}』的免登入口，点击下方按钮打开。",
                        "actions": [{"type": "open", "system_id": s["id"], "name": s.get("name"), "url": f"/api/sso/{s['id']}/launch"}],
                        "mode": "rule",
                    }

    # 待办
    if any(k in text for k in ("待办", "任务", "审批", "要处理什么", "今天要干什么")):
        from .tools import _list_my_todos

        data = _list_my_todos(db, user)
        if data["total"] == 0:
            return {
                "reply": "当前还没有待办数据。门户的待办聚合属于二期功能，接入各系统待办接口后这里才会有内容；现在可以直接点卡片进系统查看。",
                "actions": [],
                "mode": "rule",
            }
        lines = [f"共 {data['total']} 条待办，前 {len(data['items'])} 条："]
        lines += [f"· [{i['system']}] {i['title']}" for i in data["items"]]
        return {"reply": "\n".join(lines), "actions": [], "mode": "rule"}

    # 系统清单
    if any(k in text for k in ("有哪些系统", "系统", "能进什么", "入口")):
        from ..services.bindings import bound_system_ids

        bound = bound_system_ids(db, user.id)
        lines = ["门户当前接入了这些系统："]
        for s in systems:
            state = "已绑定账号" if s["id"] in bound else "未绑定账号"
            lines.append(f"· {s.get('name', s['id'])}（{s.get('desc', '')}，{state}）")
        return {"reply": "\n".join(lines), "actions": [], "mode": "rule"}

    return {
        "reply": "我可以帮你：\n· 查今天要处理的待办——问我「我今天要处理什么」\n· 看门户接入了哪些系统——问「有哪些系统」\n· 直接打开某个系统——说「打开NC」\n\n（当前为本地规则应答；配置大模型 Key 后会升级为自然语言对话）",
        "actions": [],
        "mode": "rule",
    }
