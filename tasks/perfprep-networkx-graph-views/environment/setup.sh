#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
if ! command -v python3.6 >/dev/null 2>&1; then
  apt-get update
  apt-get install -y --no-install-recommends \
    build-essential ca-certificates curl git \
    libbz2-dev libffi-dev liblzma-dev libncurses5-dev libreadline-dev \
    libsqlite3-dev libssl-dev tk-dev uuid-dev zlib1g-dev
  rm -rf /tmp/Python-3.6.15 /tmp/Python-3.6.15.tgz
  curl -fsSLo /tmp/Python-3.6.15.tgz \
    https://www.python.org/ftp/python/3.6.15/Python-3.6.15.tgz
  tar -xzf /tmp/Python-3.6.15.tgz -C /tmp
  pushd /tmp/Python-3.6.15
  ./configure --prefix=/opt/python3.6 --with-ensurepip=install
  make -j"$(nproc)"
  make install
  popd
  ln -sf /opt/python3.6/bin/python3.6 /usr/local/bin/python3.6
fi

rm -rf /workspace/networkx
git clone https://github.com/networkx/networkx.git /workspace/networkx
cd /workspace/networkx
git checkout --detach ac4a90421ca7a2e20fea7906e5870594e84e7eea
rm -rf .git

tar -czf /opt/networkx-before.tar.gz -C /workspace/networkx .

python3.6 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade \
  'pip==21.3.1' 'setuptools==59.6.0' \
  'nose==1.3.7' 'nose-ignore-docstring' 'decorator>=3.4,<5'
python -m pip install -e .

nosetests --verbosity=2 --with-ignore-docstrings networkx
