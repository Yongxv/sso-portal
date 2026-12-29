"""AI 助手对话接口。"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..ai.agent import run
from ..ai.provider import is_configured
from ..core.database import get_db
from ..models import User
from .deps import get_current_user

router = APIRouter(tags=["AI 助手"])


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[dict] = Field(default_factory=list)


@router.get("/chat/status")
def chat_status(user: User = Depends(get_current_user)):
    """前端用来判断当前是「大模型对话」还是「本地规则应答」。"""
    return {"llm_enabled": is_configured()}


@router.post("/chat")
def chat(body: ChatIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return run(db, user, body.message.strip(), body.history)
