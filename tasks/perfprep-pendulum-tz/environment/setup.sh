#!/usr/bin/env bash
set -euo pipefail

REPO=/workspace/pendulum
BEFORE_SHA=eab6c54f81271534fd7e9da4a79767b95e5c4a6d

rm -rf "$REPO"
mkdir -p "$REPO"
# BEFORE_SHA is unreachable from any current branch/tag, so a plain `git clone`
# + `git checkout <sha>` fails ("reference is not a tree"). Fetch the pinned
# commit tarball by SHA via codeload instead (works with any git/curl version).
curl -fsSL "https://codeload.github.com/python-pendulum/pendulum/tar.gz/${BEFORE_SHA}" -o /tmp/pendulum-src.tar.gz
tar -xzf /tmp/pendulum-src.tar.gz --strip-components=1 -C "$REPO"
rm -f /tmp/pendulum-src.tar.gz
cd "$REPO"

python3.5 -m pip install 'virtualenv<20.22'
python3.5 -m virtualenv .venv
.venv/bin/pip install \
  'pip<21' \
  'setuptools<51' \
  'wheel<0.38' \
  'Cython==0.29.36' \
  'pytest<4' \
  'pytest-cov<3' \
  'tzlocal==1.2.2' \
  'pytz==2016.6.1' \
  'python-dateutil==2.5.3'
.venv/bin/pip install -e .

test ! -d .git
.venv/bin/python -c "import pendulum; print(pendulum.create(2013, 3, 10, 1, 59, 59, 999999, 'America/New_York'))"
