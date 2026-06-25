from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import require_permission
from models.audit_log import AuditLog
from models.database import get_db
from models.permission import AUDIT_LOGS_READ
from schemas import AuditLogCreate, AuditLogRead

router = APIRouter(
    prefix="/audit-logs",
    tags=["audit-logs"],
    dependencies=[Depends(require_permission(AUDIT_LOGS_READ))],
)


@router.get("/", response_model=list[AuditLogRead])
def list_audit_logs(db: Session = Depends(get_db)):
    return db.query(AuditLog).order_by(AuditLog.id).all()


@router.post("/", response_model=AuditLogRead, status_code=status.HTTP_201_CREATED)
def create_audit_log(payload: AuditLogCreate, db: Session = Depends(get_db)):
    audit_log = AuditLog(**payload.model_dump())
    db.add(audit_log)
    db.commit()
    db.refresh(audit_log)
    return audit_log


@router.get("/{audit_log_id}", response_model=AuditLogRead)
def get_audit_log(audit_log_id: int, db: Session = Depends(get_db)):
    audit_log = db.get(AuditLog, audit_log_id)
    if audit_log is None:
        raise HTTPException(status_code=404, detail="Audit log not found")
    return audit_log
