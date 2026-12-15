from sqlalchemy.orm import Session

from backend.models.audit_log import AuditLog


def create_audit_log(
    db: Session,
    organization_id: str,
    user_id: str,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
):

    record = AuditLog(
        organization_id=organization_id,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
    )

    db.add(record)

    return record