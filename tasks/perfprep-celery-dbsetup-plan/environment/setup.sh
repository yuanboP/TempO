#!/usr/bin/env bash
set -euo pipefail

export PIP_DISABLE_PIP_VERSION_CHECK=1
unset PYTHONPATH

workdir="${HARBOR_WORKDIR:-/app}"
source_dir="$(mktemp -d)"
trap 'rm -rf "$source_dir"' EXIT

git clone https://github.com/celery/celery.git "$source_dir/celery"
git -C "$source_dir/celery" checkout 89ff576eb9ae4efceeb169b6e956fdb57794f331
rm -rf "$source_dir/celery/.git"

mkdir -p "$workdir"
find "$workdir" -mindepth 1 -maxdepth 1 -exec rm -rf -- {} +
cp -a "$source_dir/celery/." "$workdir/"

python3.12 -m venv "$workdir/.venv"
"$workdir/.venv/bin/python" -m pip install --upgrade pip setuptools wheel
"$workdir/.venv/bin/python" -m pip install -e "$workdir[sqlalchemy]" -r "$workdir/requirements/test.txt"

test ! -e "$workdir/.git"
"$workdir/.venv/bin/python" -c 'import celery, sqlalchemy; print(celery.__version__, sqlalchemy.__version__)'
