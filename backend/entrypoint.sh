#!/bin/sh
# Start-up: migrate, make sure the baker account exists, seed demo data once, serve.
# Run as `sh entrypoint.sh` (not as ENTRYPOINT) so `docker compose run api pytest` still works.
set -e

alembic upgrade head
python -m app.cli ensure-admin
python -m app.cli seed

if [ "$APP_ENV" = "dev" ]; then
  exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 --reload
fi
exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000
