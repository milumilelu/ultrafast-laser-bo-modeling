#!/usr/bin/env sh
set -eu
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)
cd "$REPO_ROOT"
export TOPIC2_CONFIG="$REPO_ROOT/deploy/topic2_test/config.test.yaml"
export TOPIC2_DB_PATH="$REPO_ROOT/deploy/topic2_test/topic2_test.db"
export TOPIC2_AUTO_SEED_FIXTURE=true
TOPIC2_PYTHON=python3
if [ -x "$REPO_ROOT/.venv/bin/python" ]; then TOPIC2_PYTHON="$REPO_ROOT/.venv/bin/python"; fi
exec "$TOPIC2_PYTHON" -m uvicorn apps.topic2_backend.main:app --host 127.0.0.1 --port 8010
