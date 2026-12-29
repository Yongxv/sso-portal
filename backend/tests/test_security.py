"""基础单元测试：只测纯函数（不依赖数据库/Redis）。

运行：pip install pytest && pytest -q
"""
from app.core.security import (
    create_access_token,
    decode_access_token,
    decrypt_secret,
    encrypt_secret,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    stored = hash_password("Admin@12345")
    assert stored.startswith("pbkdf2_sha256$")
    assert verify_password("Admin@12345", stored)
    assert not verify_password("wrong", stored)


def test_jwt_roundtrip():
    token = create_access_token("lyx", "吕永旭", "jti-001")
    payload = decode_access_token(token)
    assert payload["sub"] == "lyx"
    assert payload["name"] == "吕永旭"
    assert payload["jti"] == "jti-001"


def test_jwt_tamper_rejected():
    token = create_access_token("lyx", "吕永旭", "jti-002")
    head, body, sig = token.split(".")
    tampered = f"{head}.{body}.{sig[:-4]}abcd"
    assert decode_access_token(tampered) is None


def test_secret_encryption_roundtrip():
    enc = encrypt_secret("crm-password")
    assert enc != "crm-password"
    assert decrypt_secret(enc) == "crm-password"
