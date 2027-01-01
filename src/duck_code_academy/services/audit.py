from sqlalchemy.orm import Session

from duck_code_academy.models import AuditLog


def record_action(
    session: Session,
    administrator_id: int,
    action: str,
    affected_record: str,
    details: str = "",
) -> None:
    session.add(
        AuditLog(
            administrator_id=administrator_id,
            action=action,
            affected_record=affected_record,
            details=details[:4000],
        )
    )
