#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
"${script_dir}/reference_careful.sh"

cd "${APP_DIR:-/app}"

python3 - <<'PY'
from pathlib import Path

path = Path("lib/phoenix/router.ex")
source = path.read_text()
old = "opts = [init_mode: Phoenix.plug_init_mode(), log_on_halt: :debug]"
new = "opts = [init_mode: :runtime, log_on_halt: :debug]"

if source.count(old) != 1:
    raise SystemExit("expected route pipeline compiler site was not found exactly once")

path.write_text(source.replace(old, new, 1))
PY
