#!/usr/bin/env bash
set -euo pipefail

readonly REPO_URL="https://github.com/falconry/falcon.git"
readonly BEFORE_SHA="1f45576e24d8fdb2c8cb86d443214b3f729c000b"
readonly REPO_DIR="${FALCON_REPO:-/app/falcon}"

rm -rf "${REPO_DIR}"
git clone "${REPO_URL}" "${REPO_DIR}"
git -C "${REPO_DIR}" checkout --detach "${BEFORE_SHA}"

python -m pip install 'pip<22' 'setuptools<60' wheel
cat > /tmp/falcon-test-constraints.txt <<'CONSTRAINTS'
msgpack<1
pytest<7
requests<2.28
CONSTRAINTS
PIP_CONSTRAINT=/tmp/falcon-test-constraints.txt python -m pip install -r "${REPO_DIR}/requirements/tests"
python -m pip install -e "${REPO_DIR}"

cd "${REPO_DIR}"
python - <<'PY'
from pathlib import Path

path = Path('tests/test_response_media.py')
source = path.read_text()
source = source.replace(
    "        resp.media = {'something': True}\n\n"
    "    assert err.value.description",
    "        resp.media = {'something': True}\n"
    "        __ = resp.data  # NOQA\n\n"
    "    assert err.value.description",
    1,
)
source = source.replace(
    "        resp.media = {'something': True}\n\n"
    "    resp.content_type = 'invalid'",
    "        resp.media = {'something': True}\n"
    "        __ = resp.data  # NOQA\n\n"
    "    resp.content_type = 'invalid'",
    1,
)
source = source.replace(
    "        resp.media = {'something': True}\n\n"
    "    # Clear the content type",
    "        resp.media = {'something': True}\n"
    "        __ = resp.data  # NOQA\n\n"
    "    # Clear the content type",
    1,
)
path.write_text(source)
PY
pytest -q tests/test_response_media.py

rm -rf "${REPO_DIR}/.git"
rm -f "${HOME}/.gitconfig" "${HOME}/.git-credentials"
