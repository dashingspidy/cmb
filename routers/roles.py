from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import require_permission
from models.database import get_db
from models.permission import ROLES_MANAGE, ROLES_READ
from models.role import Role
from schemas import RoleCreate, RoleRead

router = APIRouter(prefix="/roles", tags=["roles"])


@router.get("/", response_model=list[RoleRead], dependencies=[Depends(require_permission(ROLES_READ))])
def list_roles(db: Session = Depends(get_db)):
    return db.query(Role).order_by(Role.id).all()


@router.post(
    "/",
    response_model=RoleRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permission(ROLES_MANAGE))],
)
def create_role(payload: RoleCreate, db: Session = Depends(get_db)):
    role = Role(**payload.model_dump())
    db.add(role)
    db.commit()
    db.refresh(role)
    return role


@router.get("/{role_id}", response_model=RoleRead, dependencies=[Depends(require_permission(ROLES_READ))])
def get_role(role_id: int, db: Session = Depends(get_db)):
    role = db.get(Role, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    return role
