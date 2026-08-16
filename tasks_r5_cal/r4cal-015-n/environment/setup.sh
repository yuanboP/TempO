#!/bin/bash
set -euo pipefail

export SETUPTOOLS_SCM_PRETEND_VERSION=2.7.0.dev0
git clone --quiet https://github.com/milvus-io/pymilvus.git /workspace/pymilvus
cd /workspace/pymilvus
git checkout --quiet a85f39b5e9178b28b0ef440c92a1c9466050188f
python -m pip install --no-cache-dir --quiet -e .
rm -rf .git
