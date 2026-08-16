#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "$0")" && pwd)"
cd "${1:-/app}"
"$script_dir/reference_careful.sh" "$PWD"

python3 - <<'PY'
from pathlib import Path

path = Path('src/Handler/CurlMultiHandler.php')
source = path.read_text()
needle = "            $this->applyMultiplexNone($easy, $options);\n"
replacement = needle + """            if ($this->multiplexDisabled || (($options['multiplex'] ?? null) === Multiplexing::NONE)) {
                if (true !== curl_setopt($easy->handle, \\CURLOPT_FRESH_CONNECT, true)
                    || true !== curl_setopt($easy->handle, \\CURLOPT_FORBID_REUSE, true)
                ) {
                    throw new \\InvalidArgumentException('Unable to isolate the no-multiplexing transfer.');
                }
            }
"""
if source.count(needle) != 1:
    raise SystemExit('reference patch point not found')
path.write_text(source.replace(needle, replacement))
PY
