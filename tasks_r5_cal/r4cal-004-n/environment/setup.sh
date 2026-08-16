#!/bin/sh
set -eu

export HOME=/tmp/dask-build-home
mkdir -p "$HOME"

cd /
git clone --filter=blob:none https://github.com/dask/dask.git /dask
cd /dask
git checkout --detach 0e1418f02576c81d80c96e9fbed31257345a9e5f

python -m pip install --no-cache-dir -e '.[dataframe]' \
  'numpy==2.2.3' \
  'pandas==2.2.3' \
  'pyarrow==19.0.1' \
  'pytest==8.3.5'

rm -rf /dask/.git "$HOME" /root/.cache/pip
