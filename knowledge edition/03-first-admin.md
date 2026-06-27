# First Admin Setup

## 1. Create First User

Open the app:

```txt
http://SERVER_IP:8000
```

Create an account from the signup screen.

## 2. Assign Admin Role

Run this from the project root:

```bash
sudo docker compose exec -T -e ADMIN_EMAIL=user@company.com api python -m scripts.seed_permissions
```

Example:

```bash
sudo docker compose exec -T -e ADMIN_EMAIL=admin@company.com api python -m scripts.seed_permissions
```

## 3. Login Again

Logout and login again.

The user should now have admin access.

## 4. What This Command Does

It creates default permissions, creates the `admin` role, attaches permissions to the role, and assigns that role to the user matching `ADMIN_EMAIL`.

## 5. Verify Admin User

```bash
sudo docker compose exec -T api python -c 'from models.database import SessionLocal; from models.user import User; db=SessionLocal(); u=db.query(User).first(); print(u.email, u.role.name if u.role else None); db.close()'
```
