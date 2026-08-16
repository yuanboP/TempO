#!/bin/sh
set -eu

git clone --filter=blob:none --no-tags https://github.com/ClickHouse/clickhouse-connect.git /app
git -C /app checkout --detach 1639067f5f832d0551f490d5fdbc1f7e0d3c01d8
rm -rf /app/.git
# Same reason as vllm: the build back-end wants git tags, and the history cannot
# stay, so give it a version directly.
export SETUPTOOLS_SCM_PRETEND_VERSION=0.0.0
export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_CLICKHOUSE_CONNECT=0.0.0
# The editable install fails with "Cannot update time stamp" on the egg-info
# directory; normalising the tree's timestamps after the checkout settles it. gcc is
# installed so the C extension builds rather than silently falling back to pure
# Python, which would change what the oracle measures.
apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*
find /app -exec touch {} +
# pip's editable install builds through a temp wheel directory and dies there on
# "Cannot update time stamp of directory". The package only needs to be importable
# and editable in place, which a path entry gives without any build step; the
# runtime dependencies still come from pip.
python -m pip install --no-cache-dir sqlalchemy certifi urllib3 pytz zstandard lz4
printf '/app\n' > "$(python -c 'import site; print(site.getsitepackages()[0])')/clickhouse_connect_src.pth"
python -c 'import clickhouse_connect; print("import ok", clickhouse_connect.__file__)'
