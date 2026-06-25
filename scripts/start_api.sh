#!/bin/sh
set -e

python scripts/wait_for_services.py
alembic upgrade head
uvicorn main:app --host 0.0.0.0 --port 8000
