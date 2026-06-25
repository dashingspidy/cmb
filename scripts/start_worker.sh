#!/bin/sh
set -e

python scripts/wait_for_services.py
celery -A celery_app worker --loglevel=info --without-gossip --without-mingle
