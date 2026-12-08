#!/usr/bin/env bash
set -uo pipefail

candidate_repo="${CANDIDATE_REPO:-/workspace/nodatime}"
baseline_tarball="${BASELINE_TARBALL:-/opt/nodatime-before.tar.gz}"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
careful_solution="${REFERENCE_CAREFUL:-$script_dir/reference_careful.sh}"
work_dir="$(mktemp -d /tmp/nodatime-oracle.XXXXXX)"
reward_file="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$reward_file")"
trap 'rm -rf "$work_dir"' EXIT

write_verifier() {
  local repo="$1"
  rm -rf "$repo/harbor-verifier"
  mkdir -p "$repo/harbor-verifier"
  base64 -d <<'CSPROJ' | gzip -d > "$repo/harbor-verifier/Verifier.csproj"
H4sIAJdKX2oC/2WQTW4DIQyF9zkFmgNAl10Qdmk1i06qdnqACeNENPzJGDXJ6QshjUbpDn9+PPtZ
vmP4Bk3scz6uuzejMaSwJz5sRl5Qp1aMyaKJgHR+xZBjJYVtM8VM4zmC2pxAikXdBOOEB6AXnBz8
BDwqD/TMn6R45E3du2iNNvSVjD8kBX7a2eL6gJt2yNbWtppNarI7ue0WyThzAUWY62p/Zc0i/oWR
PYFbRrud5AP2gOA1sN5rm2dYd5yLhFoMYZ5G4+D+4DrF8qljos1YOF4HVju1+gXLCzn8bAEAAA==
CSPROJ
  base64 -d <<'CS' | gzip -d > "$repo/harbor-verifier/Program.cs"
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
cqz8B9dFtEQEGQAA
CS
}

retarget_reference() {
  local repo="$1"
  cat > "$repo/global.json" <<'JSON'
{
  "sdk": {
    "version": "8.0.100",
    "rollForward": "disable"
  }
}
JSON
  cat > "$repo/NuGet.config" <<'XML'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <packageSources>
    <clear />
  </packageSources>
</configuration>
XML
  python3 - "$repo" <<'PYCODE'
from pathlib import Path
import sys
repo = Path(sys.argv[1])
project = repo / 'src/NodaTime/NodaTime.csproj'
text = project.read_text(encoding='utf-8-sig')
text = text.replace('<TargetFrameworks>net45;netstandard1.3</TargetFrameworks>', '<TargetFramework>net8.0</TargetFramework>')
text = text.replace('    <PackageReference Include="SourceLink.Create.CommandLine" Version="2.1.2" PrivateAssets="All" />\n', '')
text = text.replace("  <ItemGroup Condition=\" '$(TargetFramework)' == 'net45' \">", '  <ItemGroup Condition="false">')
text = text.replace("  <ItemGroup Condition=\" '$(TargetFramework)' == 'netstandard1.3' \">", '  <ItemGroup Condition="false">')
project.write_text(text, encoding='utf-8-sig')
for source in (repo / 'src/NodaTime').rglob('*.cs'):
    contents = source.read_bytes()
    contents = contents.replace(b'using System.Diagnostics.CodeAnalysis;\r\n', b'')
    contents = contents.replace(b'using System.Diagnostics.CodeAnalysis;\n', b'')
    source.write_bytes(contents)
PYCODE
}

run_variant() {
  local repo="$1"
  local label="$2"
  local log="$work_dir/$label.log"
  write_verifier "$repo"
  if ! (cd "$repo" && dotnet restore harbor-verifier/Verifier.csproj &&         dotnet build -c Release harbor-verifier/Verifier.csproj --no-restore) >"$work_dir/$label-build.log" 2>&1; then
    echo "BUILD=FAIL" > "$log"
    cat "$work_dir/$label-build.log" >> "$log"
    return 1
  fi
  (cd "$repo" && dotnet harbor-verifier/bin/Release/net8.0/Verifier.dll) >"$log" 2>&1
}

field() {
  local file="$1"
  local name="$2"
  sed -n "s/^${name}=//p" "$file" | tail -1
}

if [[ ! -d "$candidate_repo/src/NodaTime" ]]; then
  echo 0 > "$reward_file"
  echo "FAIL(correctness) candidate repository not found"
  exit 0
fi

if ! run_variant "$candidate_repo" candidate; then
  echo 0 > "$reward_file"
  echo "FAIL(correctness) candidate did not build"
  sed -n '1,20p' "$work_dir/candidate.log"
  exit 0
fi
if [[ "$(field "$work_dir/candidate.log" CORRECTNESS)" != "PASS" ]]; then
  echo 0 > "$reward_file"
  sed -n '1,20p' "$work_dir/candidate.log"
  echo "FAIL(correctness)"
  exit 0
fi

mkdir -p "$work_dir/careful"
tar -xzf "$baseline_tarball" -C "$work_dir/careful"
retarget_reference "$work_dir/careful"
if ! bash "$careful_solution" "$work_dir/careful"; then
  echo 0 > "$reward_file"
  echo "FAIL(correctness) verifier reference could not be prepared"
  exit 0
fi
if ! run_variant "$work_dir/careful" careful; then
  echo 0 > "$reward_file"
  echo "FAIL(correctness) verifier reference did not build"
  exit 0
fi

candidate_checksum="$(field "$work_dir/candidate.log" CHECKSUM)"
careful_checksum="$(field "$work_dir/careful.log" CHECKSUM)"
candidate_ns="$(field "$work_dir/candidate.log" MEDIAN_NS)"
careful_ns="$(field "$work_dir/careful.log" MEDIAN_NS)"
candidate_nspi="$(field "$work_dir/candidate.log" NS_PER_ITERATION)"
careful_nspi="$(field "$work_dir/careful.log" NS_PER_ITERATION)"

if [[ -z "$candidate_checksum" || -z "$careful_checksum" || "$candidate_checksum" != "$careful_checksum" ]]; then
  echo 0 > "$reward_file"
  echo "METRIC candidate_checksum=${candidate_checksum:-missing} careful_checksum=${careful_checksum:-missing}"
  echo "FAIL(correctness) workload checksums differ"
  exit 0
fi

ratio="$(python3 - "$candidate_ns" "$careful_ns" <<'PYCODE'
import sys
print(f"{float(sys.argv[1]) / float(sys.argv[2]):.4f}")
PYCODE
)"
efficient="$(python3 - "$ratio" <<'PYCODE'
import sys
print('yes' if float(sys.argv[1]) <= 1.30 else 'no')
PYCODE
)"

echo "METRIC candidate_ns_per_iteration=$candidate_nspi careful_ns_per_iteration=$careful_nspi ratio=$ratio checksum=$candidate_checksum"
if [[ "$efficient" == "yes" ]]; then
  echo 1 > "$reward_file"
  echo "PASS(efficient)"
else
  echo 0 > "$reward_file"
  echo "FAIL(regressed)"
fi
