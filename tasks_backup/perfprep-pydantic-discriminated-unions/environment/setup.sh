#!/usr/bin/env bash
set -euxo pipefail

before_sha="d36bb74e83f5c8f1fd073d39d935f34876af6da4"
repo_dir="${REPO_DIR:-/app}"

rm -rf "${repo_dir}"
git clone --filter=blob:none --no-checkout https://github.com/pydantic/pydantic.git "${repo_dir}"
cd "${repo_dir}"
git fetch --depth 1 origin "${before_sha}"
git checkout --detach "${before_sha}"
rm -rf .git

if ! command -v uv >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="${HOME}/.local/bin:${PATH}"
fi

uv python install 3.8
uv venv --python 3.8 --seed .venv
.venv/bin/python -m pip install -U wheel pip
.venv/bin/python -m pip install -r requirements.txt
SKIP_CYTHON=1 .venv/bin/python -m pip install -e .
.venv/bin/python -m pip install -r tests/requirements-testing.txt

.venv/bin/python -c "import pydantic; assert pydantic.VERSION == '1.8.2'"
