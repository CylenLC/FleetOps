#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
./scripts/init-env.sh
work=$(mktemp -d "${TMPDIR:-/tmp}/fleetops-e2e.XXXXXX")
api_pid=
h5_pid=
cleanup() {
    [ -z "$h5_pid" ] || kill "$h5_pid" 2>/dev/null || true
    [ -z "$api_pid" ] || kill "$api_pid" 2>/dev/null || true
    [ -z "$h5_pid" ] || wait "$h5_pid" 2>/dev/null || true
    [ -z "$api_pid" ] || wait "$api_pid" 2>/dev/null || true
    rm -r "$work"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

python=$(uv run --project backend python -c 'import sys; print(sys.executable)')
available_port() {
    "$python" -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])'
}
api_port=${FLEETOPS_E2E_API_PORT:-$(available_port)}
web_port=${FLEETOPS_E2E_H5_PORT:-$(available_port)}
api_url="http://127.0.0.1:$api_port"
export FLEETOPS_E2E_URL="http://127.0.0.1:$web_port"
export FLEETOPS_DEV_API="$api_url"
export VITE_API_BASE=""

"$python" -m app.cli seed-demo --dir "$work/demo"
FLEETOPS_ENVIRONMENT=development FLEETOPS_DB_PATH="$work/demo/db/fleetops.db" \
    FLEETOPS_UPLOAD_PATH="$work/demo/uploads" \
    "$python" -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port "$api_port" >"$work/api.log" 2>&1 &
api_pid=$!
npm --prefix frontend run build:h5
(
    cd frontend
    exec ./node_modules/.bin/vite preview --host 127.0.0.1 --port "$web_port" --outDir dist/build/h5
) >"$work/h5.log" 2>&1 &
h5_pid=$!

wait_for() {
    attempts=0
    until curl --noproxy '*' -fsS "$1" >/dev/null 2>&1; do
        attempts=$((attempts + 1))
        if [ "$attempts" -ge 25 ] || ! kill -0 "$3" 2>/dev/null; then
            cat "$2" >&2
            return 1
        fi
        sleep 1
    done
}
wait_for "$api_url/api/v1/health" "$work/api.log" "$api_pid"
wait_for "$FLEETOPS_E2E_URL/api/v1/health" "$work/h5.log" "$h5_pid"
wait_for "$FLEETOPS_E2E_URL/" "$work/h5.log" "$h5_pid"
kill -0 "$api_pid"
kill -0 "$h5_pid"
npm --prefix frontend run test:e2e -- "$@" || {
    cat "$work/api.log" >&2
    exit 1
}
