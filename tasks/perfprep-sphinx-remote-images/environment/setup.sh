#!/bin/sh
set -eu

REPO_DIR="${REPO_DIR:-/app}"
PYTHON_SHA="7846a4a68f5c657fa8ad3dbe5ab88e2c6ce992fe"

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    bzip2 ca-certificates curl git
rm -rf /var/lib/apt/lists/*

rm -rf "$REPO_DIR"
git clone --filter=blob:none https://github.com/sphinx-doc/sphinx.git "$REPO_DIR"
cd "$REPO_DIR"
git checkout --detach "$PYTHON_SHA"
test "$(git rev-parse HEAD)" = "$PYTHON_SHA"
rm -rf .git

mkdir -p /opt/micromamba
curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | \
    tar -xj -C /opt/micromamba bin/micromamba
/opt/micromamba/bin/micromamba create -y -p "$REPO_DIR/.venv" \
    -c conda-forge python=3.6.15

PYTHON="$REPO_DIR/.venv/bin/python"
"$PYTHON" -m pip install 'pip==21.3.1' 'setuptools==57.5.0' 'wheel==0.37.1'
"$PYTHON" -m pip install \
    six==1.10.0 Jinja2==2.9.6 MarkupSafe==1.1.1 Pygments==2.2.0 \
    docutils==0.13.1 snowballstemmer==1.2.1 Babel==2.4.0 \
    alabaster==0.7.10 imagesize==0.7.1 requests==2.13.0 typing==3.6.6 \
    pytest==3.0.7 mock==2.0.0 html5lib==0.999999999 \
    py==1.4.34 pbr==3.1.1 pytz==2017.2 webencodings==0.5.1
"$PYTHON" -m pip install -e . --no-deps
"$PYTHON" setup.py build
"$PYTHON" -Wall tests/run.py tests/test_build_latex.py
