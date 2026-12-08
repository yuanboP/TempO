#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
unset PYTHONPATH || true
apt-get update
apt-get install -y --no-install-recommends \
    build-essential \
    ca-certificates \
    curl \
    git \
    libmemcached-dev \
    python3 \
    python3-dev \
    python3-pip \
    python3-venv \
    zlib1g-dev

apt-get install -y --no-install-recommends docker.io || true
if apt-cache show docker-compose-v2 >/dev/null 2>&1; then
    apt-get install -y --no-install-recommends docker-compose-v2
elif apt-cache show docker-compose-plugin >/dev/null 2>&1; then
    apt-get install -y --no-install-recommends docker-compose-plugin
fi

rm -rf /app/cement
mkdir -p /app/cement
git init /app/cement
git -C /app/cement remote add origin https://github.com/datafolklabs/cement.git
git -C /app/cement fetch --depth 1 origin dbeac7241efbf34d2a9595766dd1b2b18559873b
git -C /app/cement checkout --detach FETCH_HEAD
rm -rf /app/cement/.git

python3 -m venv /opt/pdm
/opt/pdm/bin/pip install --disable-pip-version-check pdm
ln -sf /opt/pdm/bin/pdm /usr/local/bin/pdm

cd /app/cement
pdm config python.use_venv true
pdm use -f "$(command -v python3)"
pdm install

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
    docker compose -f docker/compose-services-only.yml up -d
fi

pdm run python -c 'import cement; from cement.utils.misc import minimal_logger; minimal_logger("setup-smoke")'
