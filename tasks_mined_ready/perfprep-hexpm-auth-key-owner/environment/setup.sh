#!/usr/bin/env bash
set -euxo pipefail

export MIX_ENV=test
export LANG=C.UTF-8

PG_VERSION=$(ls /etc/postgresql | sort -V | tail -1)
PG_HBA="/etc/postgresql/${PG_VERSION}/main/pg_hba.conf"
sed -i '1ihost all all 127.0.0.1/32 trust' "$PG_HBA"
service postgresql start

git clone --filter=blob:none https://github.com/hexpm/hexpm.git /app
git -C /app checkout 7a0af23b8f9df3c6c64e74faee74c9378d85378c
rm -rf /app/.git

cd /app
mix local.hex --force
mix local.rebar --force
mix deps.get
mix deps.compile
mix compile
mix ecto.create --quiet
mix ecto.load --skip-if-loaded
mix ecto.migrate

service postgresql stop
rm -rf /root/.cache /tmp/*
