from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import require_permission
from models.database import get_db
from models.permission import PERMISSIONS_MANAGE, Permission
from schemas import PermissionCreate, PermissionRead

router = APIRouter(
    prefix="/permissions",
    tags=["permissions"],
    dependencies=[Depends(require_permission(PERMISSIONS_MANAGE))],
)


@router.get("/", response_model=list[PermissionRead])
def list_permissions(db: Session = Depends(get_db)):
    return db.query(Permission).order_by(Permission.id).all()


@router.post("/", response_model=PermissionRead, status_code=status.HTTP_201_CREATED)
def create_permission(payload: PermissionCreate, db: Session = Depends(get_db)):
    permission = Permission(**payload.model_dump())
    db.add(permission)
    db.commit()
    db.refresh(permission)
    return permission


@router.get("/{permission_id}", response_model=PermissionRead)
def get_permission(permission_id: int, db: Session = Depends(get_db)):
    permission = db.get(Permission, permission_id)
    if permission is None:
        raise HTTPException(status_code=404, detail="Permission not found")
    return permission
