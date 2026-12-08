#!/usr/bin/env bash
set -uo pipefail

tests_dir="${TESTS_DIR:-/tests}"
logs_dir="${LOGS_DIR:-/logs}"
workspace="${WORKSPACE:-/workspace}"
repo_dir="$workspace/FusionCache"
oracle_dir="$workspace/.fusioncache-oracle"
reward_file="$logs_dir/verifier/reward.txt"
output_file="$oracle_dir/output.txt"

mkdir -p "$(dirname "$reward_file")"
printf '0.0\n' > "$reward_file"

export DOTNET_ROOT="$workspace/.dotnet"
export PATH="$DOTNET_ROOT:$PATH"
export DOTNET_CLI_TELEMETRY_OPTOUT=1
export DOTNET_NOLOGO=1
export DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1
export NUGET_XMLDOC_MODE=skip

status=0
: > "$output_file" 2>/dev/null || status=1

if [[ $status -eq 0 && ! -f "$tests_dir/oracle.cs" ]]; then
    echo "note=missing oracle source at $tests_dir/oracle.cs" >> "$output_file"
    status=2
fi
if [[ $status -eq 0 && ! -f "$repo_dir/src/ZiggyCreatures.FusionCache/ZiggyCreatures.FusionCache.csproj" ]]; then
    echo "note=missing repository at $repo_dir" >> "$output_file"
    status=2
fi
if [[ $status -eq 0 && ! -f "$oracle_dir/Oracle.csproj" ]]; then
    echo "note=missing setup-prepared oracle project at $oracle_dir" >> "$output_file"
    status=2
fi
if [[ $status -eq 0 && ! -f "$oracle_dir/obj/project.assets.json" ]]; then
    echo "note=missing setup-restored oracle assets" >> "$output_file"
    status=2
fi

if [[ $status -eq 0 ]]; then
    cp "$tests_dir/oracle.cs" "$oracle_dir/Program.cs"
    touch "$oracle_dir/Program.cs"
    timeout 270s dotnet build "$oracle_dir/Oracle.csproj" -c Release --no-restore --no-incremental --nologo >> "$output_file" 2>&1 || status=$?
fi
if [[ $status -eq 0 ]]; then
    timeout 270s dotnet "$oracle_dir/bin/Release/net9.0/Oracle.dll" >> "$output_file" 2>&1 || status=$?
fi

verdict_count=$(grep -Ec '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" 2>/dev/null || true)
reported_verdict=$(grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" 2>/dev/null | tail -n 1 || true)
grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' "$output_file" 2>/dev/null || true

if [[ $status -ne 0 ]]; then
    echo "note=oracle build or execution failed with status $status"
    final_verdict="FAIL(correctness)"
elif [[ $verdict_count -ne 1 ]]; then
    echo "note=oracle emitted $verdict_count canonical verdict lines"
    final_verdict="FAIL(correctness)"
else
    final_verdict="$reported_verdict"
fi

echo "$final_verdict"
if [[ "$final_verdict" == "PASS(efficient)" ]]; then
    printf '1.0\n' > "$reward_file"
fi
