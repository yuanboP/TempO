#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/celery}"
BEFORE_SHA="7735d2ba9451bcfe3fd905942f95cd85e049cc3b"

rm -rf "$REPO_DIR"
mkdir -p "$REPO_DIR"
git -C "$REPO_DIR" init -q
git -C "$REPO_DIR" remote add origin https://github.com/celery/celery.git
git -C "$REPO_DIR" fetch -q --depth 1 origin "$BEFORE_SHA"
git -C "$REPO_DIR" checkout -q --detach FETCH_HEAD
rm -rf "$REPO_DIR/.git"

cd "$REPO_DIR"
python3.12 -m venv .venv

SITE_PACKAGES="$(.venv/bin/python - <<'PY'
import sysconfig
print(sysconfig.get_paths()["purelib"])
PY
)"
cat > "$SITE_PACKAGES/sitecustomize.py" <<'PY'
import os
import sys
sys.path[:] = [path for path in sys.path if not path or os.access(path, os.R_OK)]
PY

.venv/bin/python -m pip install 'setuptools<82' wheel
.venv/bin/python -m pip install -e '.[sqlalchemy,mongodb]' \
  pytest==9.0.2 pytest-timeout==2.4.0 'pytest-subtests>=0.14.1' \
  mongomock==4.3.0 psycopg2-binary PyYAML msgpack

.venv/bin/python -c 'import celery, sqlalchemy, pymongo, mongomock'
