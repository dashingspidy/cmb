#!/bin/sh
set -e

python scripts/wait_for_services.py
alembic upgrade head
python scripts/seed_permissions.py
python scripts/seed_admin.py
uvicorn main:app --host 0.0.0.0 --port 8000
