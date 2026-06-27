import os

from auth import password_hash
from models.database import SessionLocal
from models.role import Role
from models.user import User

def main():
    db = SessionLocal()
    try:
        admin_email = os.getenv("ADMIN_EMAIL")
        admin_password = os.getenv("ADMIN_BOOTSTRAP_PASSWORD")
        admin_name = os.getenv("ADMIN_NAME", "Admin")

        if not admin_email:
            raise RuntimeError("ADMIN_EMAIL must be set")

        admin_role = db.query(Role).filter(Role.name == "admin").first()
        admin_user = db.query(User).filter(User.email == admin_email).first()

        if admin_user is None:
            if not admin_password:
                raise RuntimeError("ADMIN_BOOTSTRAP_PASSWORD must be set when creating the initial admin user")
            admin_user = User(
                name=admin_name,
                email=admin_email,
                password_hash=password_hash.hash(admin_password),
                role_id=admin_role.id if admin_role else None,
            )
            db.add(admin_user)
        elif admin_role is not None:
            admin_user.role_id = admin_role.id

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    main()
