import json
from typing import Any

from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.user import User


def record_audit_log(
    db: Session,
    *,
    actor: User | None,
    action: str,
    entity_type: str,
    entity_id: str | int,
    summary: str,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
    actor_username_override: str | None = None,
    actor_role_override: str | None = None,
) -> AuditLog:
    """Persist an audit trail entry for operational, commercial, or security events."""
    entry = AuditLog(
        actor_id=actor.id if actor else None,
        actor_username=actor.username if actor else (actor_username_override or "system"),
        actor_role=actor.role if actor else (actor_role_override or "SYSTEM"),
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        summary=summary[:255],
        details_json=json.dumps(details, default=str) if details else None,
        ip_address=ip_address,
    )
    db.add(entry)
    return entry
