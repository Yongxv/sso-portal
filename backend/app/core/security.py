"""安全能力：密码哈希（PBKDF2）、JWT 签发校验、系统凭据对称加密。"""
import base64
import hashlib
import hmac
import logging

import jwt
from cryptography.fernet import Fernet

from .config import settings

logger = logging.getLogger("portal.security")

ALGORITHM = "HS256"
PBKDF2_ROUNDS = 200_000


# ---------------- 密码 ----------------

def hash_password(password: str) -> str:
    import secrets

    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), PBKDF2_ROUNDS)
    return f"pbkdf2_sha256${PBKDF2_ROUNDS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, rounds, salt, expect = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(rounds))
        return hmac.compare_digest(digest.hex(), expect)
    except Exception:
        return False


# ---------------- JWT ----------------

def create_access_token(subject: str, display_name: str, jti: str) -> str:
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "name": display_name,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=settings.jwt_expire_hours)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None


# ---------------- 系统凭据加密 ----------------

_fernet: Fernet | None = None


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        key = settings.fernet_key.strip()
        if not key:
            # 开发兜底：由 JWT 密钥派生出合法的 Fernet key（生产必须显式配置 FERNET_KEY）
            logger.warning("未配置 FERNET_KEY，已使用 JWT_SECRET 派生密钥，生产环境请显式配置")
            key = base64.urlsafe_b64encode(hashlib.sha256(settings.jwt_secret.encode()).digest()).decode()
        _fernet = Fernet(key.encode() if isinstance(key, str) else key)
    return _fernet


def encrypt_secret(text: str) -> str:
    return _get_fernet().encrypt(text.encode()).decode()


def decrypt_secret(token: str) -> str:
    return _get_fernet().decrypt(token.encode()).decode()
