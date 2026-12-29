"""审计日志写入。注意：审计失败不能影响主流程。"""
import logging

from sqlalchemy.orm import Session

from ..models import AuditLog

logger = logging.getLogger("portal.audit")


def write_audit(
    db: Session,
    username: str,
    system_id: str,
    action: str,
    ok: bool,
    detail: str = "",
) -> None:
    try:
        db.add(AuditLog(username=username, system_id=system_id, action=action, ok=ok, detail=detail[:2000]))
        db.commit()
    except Exception as e:  # 审计写失败不应让业务请求失败
        db.rollback()
        logger.warning("审计日志写入失败：%s", e)
