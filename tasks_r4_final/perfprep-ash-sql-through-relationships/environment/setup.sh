#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
export GH_TOKEN=

repo_dir="${REPO_DIR:-/workspace/ash_sql}"

if ! command -v erl >/dev/null 2>&1; then
  apt-get update
  apt-get install -y --no-install-recommends erlang-nox erlang-dev build-essential git ca-certificates
fi

need_elixir=true
if command -v elixir >/dev/null 2>&1; then
  if elixir -e 'unless Version.match?(System.version(), ">= 1.18.0"), do: System.halt(1)' >/dev/null 2>&1; then
    need_elixir=false
  fi
fi

if "$need_elixir"; then
  rm -rf /tmp/elixir-src
  git clone --quiet --depth 1 --branch v1.18.4 https://github.com/elixir-lang/elixir.git /tmp/elixir-src
  make -C /tmp/elixir-src -j2
  make -C /tmp/elixir-src PREFIX=/usr/local install
  rm -rf /tmp/elixir-src
fi

rm -rf "$repo_dir"
git clone --quiet https://github.com/ash-project/ash_sql.git "$repo_dir"
git -C "$repo_dir" checkout --quiet bca03cacc4d4120942b93edde87bc37aa619133c
rm -rf "$repo_dir/.git"

python3 - "$repo_dir/mix.exs" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text()
old = '{:ash, ash_version("~> 3.7")}'
new = '{:ash, "3.24.7", override: true}'
if old not in text:
    raise SystemExit("expected Ash dependency declaration was not found")
path.write_text(text.replace(old, new, 1))
PY

cd "$repo_dir"
mix local.hex --force
mix local.rebar --force
MIX_ENV=test mix deps.update ash
MIX_ENV=test mix deps.get
MIX_ENV=test mix compile
MIX_ENV=test mix test
