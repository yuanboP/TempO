#!/bin/sh
set -eu

export GH_TOKEN=
unset PYTHONPATH
app_dir=${APP_DIR:-/app}
rm -rf "$app_dir"
git clone https://github.com/Kludex/starlette.git "$app_dir"
cd "$app_dir"
git checkout --detach fd53a8f20bb1560190868359fa39cf07fb776f42
rm -rf .git
python -m venv .venv
.venv/bin/python -m pip install --disable-pip-version-check -e '.[full]' pytest
