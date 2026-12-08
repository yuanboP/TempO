#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl git build-essential
rm -rf /var/lib/apt/lists/*

MINICONDA=/tmp/miniconda2.sh
curl -fsSL -o "$MINICONDA" \
  https://repo.anaconda.com/miniconda/Miniconda2-py27_4.8.3-Linux-x86_64.sh
echo "b820dde1a0ba868c4c948fe6ace7300a252b33b5befd078a15d4a017476b8979  $MINICONDA" | sha256sum -c -
rm -rf /opt/py27
bash "$MINICONDA" -b -p /opt/py27
rm -f "$MINICONDA"

/opt/py27/bin/python2.7 -m pip install --disable-pip-version-check \
  'pip==20.3.4' \
  'setuptools==44.1.1' \
  'backports.ssl_match_hostname<4'

REPO=/workspace/tornado
SHA=d41caf16971d11f858b317ddd14d53c31da5a5f7
rm -rf "$REPO"
mkdir -p "$REPO"
git -C "$REPO" init
git -C "$REPO" remote add origin https://github.com/tornadoweb/tornado.git
git -C "$REPO" fetch --depth=1 origin "$SHA"
git -C "$REPO" checkout --detach FETCH_HEAD
rm -rf "$REPO/.git"

cd "$REPO"
TORNADO_EXTENSION=0 /opt/py27/bin/python2.7 setup.py build
