"""全局配置：敏感项走环境变量，系统接入清单走 config/systems.yaml。"""
import os
from functools import lru_cache
from pathlib import Path

import yaml

BASE_DIR = Path(__file__).resolve().parents[2]  # 指向 backend/
CONFIG_DIR = BASE_DIR / "config"


class Settings:
    """所有可配置项集中在环境变量里，方便 Docker 注入。"""

    def __init__(self) -> None:
        self.database_url = os.getenv(
            "DATABASE_URL", "postgresql+psycopg://portal:portal@localhost:5432/portal"
        )
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.session_backend = os.getenv("SESSION_BACKEND", "redis")  # redis / memory（本地演示用）
        self.jwt_secret = os.getenv("JWT_SECRET", "dev-only-secret-please-change-in-prod")
        self.jwt_expire_hours = int(os.getenv("JWT_EXPIRE_HOURS", "8"))
        self.fernet_key = os.getenv("FERNET_KEY", "")
        self.systems_config = os.getenv("SYSTEMS_CONFIG", str(CONFIG_DIR / "systems.yaml"))
        self.enable_scheduler = os.getenv("ENABLE_SCHEDULER", "true").lower() == "true"
        self.todo_sync_minutes = int(os.getenv("TODO_SYNC_MINUTES", "5"))
        self.admin_username = os.getenv("ADMIN_USERNAME", "admin")
        self.admin_password = os.getenv("ADMIN_PASSWORD", "admin123")
        self.cookie_secure = os.getenv("COOKIE_SECURE", "false").lower() == "true"
        # ---- AI 助手（三期，未配置 Key 时自动降级为规则应答）----
        self.llm_api_key = os.getenv("LLM_API_KEY", "")
        self.llm_base_url = os.getenv("LLM_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3")
        self.llm_model = os.getenv("LLM_MODEL", "")
        self.cors_origins = [
            o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()
        ]


settings = Settings()


@lru_cache(maxsize=1)
def portal_config() -> dict:
    """读取门户与系统接入配置（改完配置重启服务即可生效，前端无需更新）。"""
    with open(settings.systems_config, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    if not cfg.get("systems"):
        raise RuntimeError(f"配置文件中未定义任何系统：{settings.systems_config}")
    return cfg


def find_system(system_id: str) -> dict | None:
    return next((s for s in portal_config()["systems"] if s["id"] == system_id), None)
