from sqlalchemy.orm import Session

from models.audit_log import AuditLog


def create_audit_log(
    db: Session,
    action: str,
    user_id: int | None = None,
    resource_type: str | None = None,
    resource_id: str | int | None = None,
    metadata_json: dict | None = None,
):
    audit_log = AuditLog(
        action=action,
        user_id=user_id,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        metadata_json=metadata_json,
    )
    db.add(audit_log)
    return audit_log
