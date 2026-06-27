from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from audit import create_audit_log
from auth import create_access_token, get_current_user, password_hash, require_permission
from models.database import get_db
from models.department import Department
from models.permission import USERS_MANAGE, USERS_READ
from models.role import Role
from models.user import User
from schemas import TokenRead, UserAssignmentUpdate, UserCreate, UserLogin, UserRead

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/", response_model=list[UserRead], dependencies=[Depends(require_permission(USERS_READ))])
def list_users(db: Session = Depends(get_db)):
    return db.query(User).order_by(User.id).all()


@router.post("/", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    raw_password = data.pop("password")
    user = User(**data, password_hash=password_hash.hash(raw_password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already exists")
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenRead)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not password_hash.verify(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    create_audit_log(db, action="user.login", user_id=user.id, resource_type="user", resource_id=user.id)
    db.commit()
    return TokenRead(access_token=create_access_token(user))


@router.get("/{user_id}", response_model=UserRead, dependencies=[Depends(require_permission(USERS_READ))])
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch(
    "/{user_id}",
    response_model=UserRead,
    dependencies=[Depends(require_permission(USERS_MANAGE))],
)
def update_user_assignment(
    user_id: int,
    payload: UserAssignmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    updates = payload.model_dump(exclude_unset=True)

    if "role_id" in updates and updates["role_id"] is not None:
        role = db.get(Role, updates["role_id"])
        if role is None:
            raise HTTPException(status_code=404, detail="Role not found")

    if "department_id" in updates and updates["department_id"] is not None:
        department = db.get(Department, updates["department_id"])
        if department is None:
            raise HTTPException(status_code=404, detail="Department not found")

    previous_role_id = user.role_id
    previous_department_id = user.department_id

    if "role_id" in updates:
        user.role_id = updates["role_id"]
    if "department_id" in updates:
        user.department_id = updates["department_id"]
    db.commit()
    db.refresh(user)

    create_audit_log(
        db,
        action="user.assignment_updated",
        user_id=current_user.id,
        resource_type="user",
        resource_id=user.id,
        metadata_json={
            "target_user_id": user.id,
            "previous_role_id": previous_role_id,
            "new_role_id": user.role_id,
            "previous_department_id": previous_department_id,
            "new_department_id": user.department_id,
        },
    )
    db.commit()
    return user
