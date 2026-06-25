import os

from models.database import SessionLocal
from models.permission import DEFAULT_PERMISSIONS, Permission
from models.role import Role
from models.role_permission import RolePermission
from models.user import User


def main():
    db = SessionLocal()
    try:
        permissions = {}
        for name in DEFAULT_PERMISSIONS:
            permission = db.query(Permission).filter(Permission.name == name).first()
            if permission is None:
                permission = Permission(name=name)
                db.add(permission)
                db.flush()
            permissions[name] = permission

        admin_role = db.query(Role).filter(Role.name == "admin").first()
        if admin_role is None:
            admin_role = Role(name="admin")
            db.add(admin_role)
            db.flush()

        existing_permission_ids = {
            role_permission.permission_id
            for role_permission in admin_role.role_permissions
        }
        for permission in permissions.values():
            if permission.id not in existing_permission_ids:
                db.add(RolePermission(role_id=admin_role.id, permission_id=permission.id))

        admin_email = os.getenv("ADMIN_EMAIL")
        if admin_email:
            admin_user = db.query(User).filter(User.email == admin_email).first()
            if admin_user is not None:
                admin_user.role_id = admin_role.id

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    main()
