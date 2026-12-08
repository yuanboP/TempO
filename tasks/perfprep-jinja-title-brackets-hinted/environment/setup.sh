#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/workspace/jinja}"
BEFORE_SHA="bd93bf35111d73eb00ef6597a1ec002170c1cd87"
BUILD_DIR="${BUILD_DIR:-/tmp/jinja-python2-build}"

rm -rf "$REPO_DIR"
git clone https://github.com/pallets/jinja.git "$REPO_DIR"
cd "$REPO_DIR"
git checkout --detach "$BEFORE_SHA"
rm -rf .git

PYTHON2="$(command -v python2.7 || true)"
if [ -z "$PYTHON2" ]; then
    mkdir -p "$BUILD_DIR"
    cd "$BUILD_DIR"
    curl -fsSL https://zlib.net/fossils/zlib-1.3.1.tar.gz -o zlib-1.3.1.tar.gz
    curl -fsSL https://www.python.org/ftp/python/2.7.18/Python-2.7.18.tgz -o Python-2.7.18.tgz
    rm -rf zlib-1.3.1 Python-2.7.18 zlib python2
    tar -xzf zlib-1.3.1.tar.gz
    cd zlib-1.3.1
    ./configure --prefix="$BUILD_DIR/zlib"
    make -j2
    make install
    cd "$BUILD_DIR"
    tar -xzf Python-2.7.18.tgz
    cd Python-2.7.18
    CPPFLAGS="-I$BUILD_DIR/zlib/include" \
    LDFLAGS="-L$BUILD_DIR/zlib/lib -Wl,-rpath,$BUILD_DIR/zlib/lib" \
        ./configure --prefix="$BUILD_DIR/python2" --without-ensurepip
    make -j2
    make install
    PYTHON2="$BUILD_DIR/python2/bin/python2.7"
fi

WHEELHOUSE="$BUILD_DIR/wheelhouse"
rm -rf "$WHEELHOUSE"
mkdir -p "$WHEELHOUSE"
cat > "$BUILD_DIR/fetch_pypi.py" <<'PY'
from __future__ import print_function

import json
import os

try:
    from urllib.request import urlopen
except ImportError:
    from urllib2 import urlopen


packages = [
    ("pip", "20.3.4"),
    ("setuptools", "44.1.1"),
    ("wheel", "0.37.1"),
    ("virtualenv", "16.7.12"),
    ("MarkupSafe", "1.1.1"),
    ("pytest", "4.6.11"),
    ("atomicwrites", "1.4.1"),
    ("attrs", "21.4.0"),
    ("funcsigs", "1.0.2"),
    ("more-itertools", "5.0.0"),
    ("pluggy", "0.13.1"),
    ("py", "1.11.0"),
    ("six", "1.16.0"),
    ("wcwidth", "0.2.5"),
    ("contextlib2", "0.6.0.post1"),
    ("importlib-metadata", "2.1.3"),
    ("pathlib2", "2.3.7.post1"),
    ("typing", "3.10.0.0"),
    ("zipp", "1.2.0"),
    ("configparser", "4.0.2"),
    ("scandir", "1.10.0"),
    ("packaging", "20.9"),
    ("pyparsing", "2.4.7"),
    ("backports.functools_lru_cache", "1.6.6"),
]
wheelhouse = os.environ["WHEELHOUSE"]
for name, version in packages:
    metadata = json.load(urlopen(
        "https://pypi.org/pypi/%s/%s/json" % (name, version)
    ))
    candidates = []
    for artifact in metadata["urls"]:
        filename = artifact["filename"]
        if filename.endswith("py2.py3-none-any.whl"):
            score = 0
        elif filename.endswith("py2-none-any.whl"):
            score = 1
        elif filename.endswith(".tar.gz"):
            score = 2
        elif filename.endswith(".zip"):
            score = 3
        else:
            continue
        candidates.append((score, len(filename), artifact))
    if not candidates:
        raise RuntimeError("no Python 2 artifact for %s==%s" % (name, version))
    artifact = sorted(candidates, key=lambda item: (item[0], item[1]))[0][2]
    destination = os.path.join(wheelhouse, artifact["filename"])
    with open(destination, "wb") as artifact_file:
        artifact_file.write(urlopen(artifact["url"]).read())
PY

export WHEELHOUSE
python3 "$BUILD_DIR/fetch_pypi.py"
curl -fsSL https://bootstrap.pypa.io/pip/2.7/get-pip.py -o "$BUILD_DIR/get-pip.py"
"$PYTHON2" "$BUILD_DIR/get-pip.py" \
    --no-index --find-links="$WHEELHOUSE" \
    'pip==20.3.4' 'setuptools==44.1.1' 'wheel==0.37.1'
"$PYTHON2" -m pip install \
    --no-index --find-links="$WHEELHOUSE" --no-deps 'virtualenv==16.7.12'

cd "$REPO_DIR"
"$PYTHON2" -m virtualenv -p "$PYTHON2" .venv
.venv/bin/pip install --no-index --find-links="$WHEELHOUSE" \
    'pip==20.3.4' 'setuptools==44.1.1' 'MarkupSafe==1.1.1' 'pytest==4.6.11'
.venv/bin/pip install -e . --no-deps

# pytest 4 reads modern setup.cfg files only through the tool:pytest section.
sed -i 's/^\[pytest\]$/[tool:pytest]/' setup.cfg
.venv/bin/python -c 'import jinja2; print(jinja2.__version__)'
