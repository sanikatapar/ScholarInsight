from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List

from backend.app.core.database import get_db
from backend.app.core.security import require_role
from backend.app.models.db_models import User, AuditLog
from backend.app.schemas.api_schemas import AuditLogResponse

router = APIRouter(prefix="/audit", tags=["Audit Logs & Governance Traceability"])

@router.get("/logs", response_model=List[AuditLogResponse])
def get_audit_logs(
    limit: int = Query(50, le=200),
    action: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(["Admin"]))
):
    query = db.query(AuditLog)
    if action and action != "All":
        query = query.filter(AuditLog.action == action)
    return query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
