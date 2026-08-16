#!/bin/sh
set -eu

git clone --filter=blob:none --no-tags https://github.com/ClickHouse/clickhouse-connect.git /app
git -C /app checkout --detach 1639067f5f832d0551f490d5fdbc1f7e0d3c01d8
rm -rf /app/.git
python -m pip install --no-cache-dir -e '/app[sqlalchemy]'
