"""统一门户后端入口。

本地启动：
    uvicorn app.main:app --reload --port 8080
接口文档：http://127.0.0.1:8080/docs
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import auth, chat, systems, todos, users
from .core.config import portal_config, settings
from .core.database import SessionLocal, init_db
from .core.security import hash_password
from .models import User
from .services.scheduler import start_scheduler, stop_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("portal")


def ensure_admin() -> None:
    """首次启动自动创建管理员账号。"""
    db = SessionLocal()
    try:
        exists = db.query(User).filter(User.username == settings.admin_username).first()
        if exists:
            return
        db.add(
            User(
                username=settings.admin_username,
                display_name="管理员",
                password_hash=hash_password(settings.admin_password),
                role="admin",
                must_change_password=True,
            )
        )
        db.commit()
        logger.warning("已创建初始管理员 %s，请登录后立即修改密码", settings.admin_username)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    ensure_admin()
    cfg = portal_config()
    logger.info("已加载 %d 个系统：%s", len(cfg["systems"]), [s["id"] for s in cfg["systems"]])
    if settings.enable_scheduler:
        start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="统一门户 API",
    description="单点登录门户：一次登录，免登跳转 NC / CRM / SRM 等系统",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,   # 开发期前端 5173 端口跨域
    allow_credentials=True,                # 必须允许携带 Cookie
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(systems.router, prefix="/api")
app.include_router(todos.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(chat.router, prefix="/api")


@app.get("/api/health", tags=["运维"])
def health():
    return {"status": "ok", "service": "sso-portal"}
