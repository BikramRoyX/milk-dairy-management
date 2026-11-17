import json

from extensions import db
from models import AuditLog


def record_audit(actor_user_id, action, entity_type, entity_id=None, details=None):
    db.session.add(AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=json.dumps(details, separators=(',', ':'), default=str) if details is not None else None,
    ))
