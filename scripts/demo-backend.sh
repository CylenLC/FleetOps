#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
./scripts/init-env.sh
demo_dir=${FLEETOPS_DEMO_DIR:-"$PWD/data/demo"}
uv run --project backend python -m app.cli seed-demo --dir "$demo_dir"
FLEETOPS_ENVIRONMENT=development FLEETOPS_DB_PATH="$demo_dir/db/fleetops.db" FLEETOPS_UPLOAD_PATH="$demo_dir/uploads" \
    exec uv run --project backend uvicorn app.main:create_app --factory --host 0.0.0.0 --port "${FLEETOPS_PORT:-8000}"
