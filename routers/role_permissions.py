from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import require_permission
from models.database import get_db
from models.permission import ROLES_MANAGE
from models.role_permission import RolePermission
from schemas import RolePermissionCreate, RolePermissionRead

router = APIRouter(
    prefix="/role-permissions",
    tags=["role-permissions"],
    dependencies=[Depends(require_permission(ROLES_MANAGE))],
)


@router.get("/", response_model=list[RolePermissionRead])
def list_role_permissions(db: Session = Depends(get_db)):
    return db.query(RolePermission).order_by(RolePermission.id).all()


@router.post("/", response_model=RolePermissionRead, status_code=status.HTTP_201_CREATED)
def create_role_permission(payload: RolePermissionCreate, db: Session = Depends(get_db)):
    role_permission = RolePermission(**payload.model_dump())
    db.add(role_permission)
    db.commit()
    db.refresh(role_permission)
    return role_permission


@router.get("/{role_permission_id}", response_model=RolePermissionRead)
def get_role_permission(role_permission_id: int, db: Session = Depends(get_db)):
    role_permission = db.get(RolePermission, role_permission_id)
    if role_permission is None:
        raise HTTPException(status_code=404, detail="Role permission not found")
    return role_permission
