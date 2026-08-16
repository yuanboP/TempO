#!/bin/bash
set -euo pipefail
git clone https://github.com/pydata/xarray.git /workspace
git -C /workspace checkout --detach ad5140491f9d670f9229db1935250bf6c55aa246
rm -rf /workspace/.git
python -m pip install --no-cache-dir -e /workspace pytest
