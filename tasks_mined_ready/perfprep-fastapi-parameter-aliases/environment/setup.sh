#!/usr/bin/env bash
set -euo pipefail

PARENT_COMMIT="3fe6522aaed4d36d6a38175a4a8137ee0fc62451"
WORKSPACE_ROOT="${WORKSPACE:-/workspace}"
REPO_DIR="${WORKSPACE_ROOT}/fastapi"
CACHE_HOME="${WORKSPACE_ROOT}/.harbor-cache"

rm -rf "${REPO_DIR}"
mkdir -p "${WORKSPACE_ROOT}" "${CACHE_HOME}"
export HOME="${CACHE_HOME}"
export PYTHONPATH=
export PIP_DISABLE_PIP_VERSION_CHECK=1

git clone --filter=blob:none --no-checkout https://github.com/fastapi/fastapi.git "${REPO_DIR}"
git -C "${REPO_DIR}" checkout --detach "${PARENT_COMMIT}"
test "$(git -C "${REPO_DIR}" rev-parse HEAD)" = "${PARENT_COMMIT}"
rm -rf "${REPO_DIR}/.git"

python -m venv "${REPO_DIR}/.venv"
"${REPO_DIR}/.venv/bin/pip" install --quiet --upgrade pip
"${REPO_DIR}/.venv/bin/pip" install --quiet --editable "${REPO_DIR}" httpx
