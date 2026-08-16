#!/usr/bin/env bash
set -euo pipefail

bash solution/reference_careful.sh

python3 - <<'PY'
from pathlib import Path

path = Path("lib/join.ex")
text = path.read_text()
start_marker = "  @doc false\n  def get_binding(resource, candidate_path, %{__ash_bindings__: _} = query, types) do"
end_marker = "  def get_binding(_, _, _, _), do: nil"
start = text.find(start_marker)
if start < 0:
    raise SystemExit("expected join binding lookup was not found")
end = text.find(end_marker, start)
if end < 0:
    raise SystemExit("expected join binding fallback was not found")
end = text.find("\n", end) + 1
replacement = """  @doc false
  def get_binding(_resource, _candidate_path, %{__ash_bindings__: _}, _types), do: nil
  def get_binding(_, _, _, _), do: nil
"""
path.write_text(text[:start] + replacement + text[end:])
PY

MIX_ENV=test mix compile
