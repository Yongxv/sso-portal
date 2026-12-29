"""账号绑定读写：对外只暴露“取到账号密码明文”这一件事，加密细节留在内部。"""
from sqlalchemy.orm import Session

from ..core.security import decrypt_secret, encrypt_secret
from ..models import Binding


def get_credentials(db: Session, user_id: int, system_id: str) -> tuple[str, str] | None:
    """返回 (账号, 密码)；未绑定或解密失败返回 None。"""
    row = db.query(Binding).filter(Binding.user_id == user_id, Binding.system_id == system_id).first()
    if not row:
        return None
    if not row.password_enc:
        return row.account, ""
    try:
        return row.account, decrypt_secret(row.password_enc)
    except Exception:
        return None


def save_credentials(db: Session, user_id: int, system_id: str, account: str, password: str) -> None:
    row = db.query(Binding).filter(Binding.user_id == user_id, Binding.system_id == system_id).first()
    enc = encrypt_secret(password) if password else None
    if row:
        row.account = account
        row.password_enc = enc
    else:
        db.add(Binding(user_id=user_id, system_id=system_id, account=account, password_enc=enc))
    db.commit()


def delete_credentials(db: Session, user_id: int, system_id: str) -> bool:
    row = db.query(Binding).filter(Binding.user_id == user_id, Binding.system_id == system_id).first()
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def bound_system_ids(db: Session, user_id: int) -> set[str]:
    return {b.system_id for b in db.query(Binding).filter(Binding.user_id == user_id).all()}
