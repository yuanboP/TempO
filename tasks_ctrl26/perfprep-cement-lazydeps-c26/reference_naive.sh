#!/usr/bin/env bash
set -euo pipefail

repo_dir="${CEMENT_REPO:-/app}"
target="$repo_dir/cement/ext/ext_generate.py"

test -f "$target"
# The pinned starting revision already contains the functionally-correct
# eager two-pass implementation. This reference intentionally leaves it intact.
python -m py_compile "$target"
