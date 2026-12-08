#!/usr/bin/env bash
set -euo pipefail

readonly REPOSITORY="https://github.com/django/django.git"
readonly BEFORE_SHA="42dfa97e191d8f7ffdc0b5d9502949ef3b8ef356"
readonly TESTBED="${TESTBED:-/testbed}"

missing=()
for command_name in git gzip patch python3; do
    command -v "$command_name" >/dev/null 2>&1 || missing+=("$command_name")
done
if command -v apt-get >/dev/null 2>&1 && [[ "$(id -u)" -eq 0 ]]; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update
    apt-get install -y --no-install-recommends git ca-certificates gzip patch python3 python3-venv
    rm -rf /var/lib/apt/lists/*
elif ((${#missing[@]})); then
    if command -v apt-get >/dev/null 2>&1 && command -v sudo >/dev/null 2>&1; then
        sudo apt-get update
        sudo apt-get install -y --no-install-recommends git ca-certificates gzip patch python3 python3-venv
        sudo rm -rf /var/lib/apt/lists/*
    else
        echo "Missing required commands and cannot install them: ${missing[*]}" >&2
        exit 1
    fi
fi

rm -rf "$TESTBED"
git clone --filter=blob:none --no-checkout "$REPOSITORY" "$TESTBED"
git -C "$TESTBED" checkout --detach "$BEFORE_SHA"
test "$(git -C "$TESTBED" rev-parse HEAD)" = "$BEFORE_SHA"

python3 -m venv "$TESTBED/.venv"
mkdir -p "$TESTBED/.home"
HOME="$TESTBED/.home" PYTHONPATH= PIP_CONFIG_FILE=/dev/null \
    "$TESTBED/.venv/bin/python" -m pip install --disable-pip-version-check \
    "asgiref==3.12.1" "pytz==2026.2" "sqlparse==0.5.5"

rm -rf "$TESTBED/.git"
test -f "$TESTBED/django/core/cache/backends/base.py"
test ! -e "$TESTBED/.git"
chmod -R a+rwX "$TESTBED"
