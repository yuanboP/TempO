#!/usr/bin/env bash
set -u

REPO=/workspace/refit
TEST_ROOT=$(cd "$(dirname "$0")" && pwd)
RUN_DIR=/tmp/refit-harbor-oracle
REWARD=/logs/verifier/reward.txt
if ! mkdir -p "$(dirname "$REWARD")" 2>/dev/null; then
  REWARD=/tmp/refit-harbor-reward.txt
fi
mkdir -p "$RUN_DIR"
printf '0.0\n' > "$REWARD"

source "$REPO/dotnet-env.sh"
rm -rf "$RUN_DIR"/*
cp "$TEST_ROOT/oracle.cs" "$RUN_DIR/Program.cs"
cat > "$RUN_DIR/Oracle.csproj" <<'PROJECT'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup>
    <ProjectReference Include="/workspace/refit/src/Refit/Refit.csproj" />
    <ProjectReference Include="/workspace/refit/src/InterfaceStubGenerator.Roslyn50/InterfaceStubGenerator.Roslyn50.csproj" OutputItemType="Analyzer" ReferenceOutputAssembly="false" />
    <Reference Include="0Harmony" HintPath="/workspace/.nuget/packages/lib.harmony/2.4.2/lib/net10.0/0Harmony.dll" />
  </ItemGroup>
</Project>
PROJECT

output=$(timeout 300s dotnet run --project "$RUN_DIR/Oracle.csproj" -c Release \
  -p:RefitTargets=net10.0 -p:RefitModernTargets=net10.0 -p:RefitShippingTargets=net10.0 \
  /p:NuGetAudit=false --ignore-failed-sources 2>&1)
status=$?

canonical=$(printf '%s\n' "$output" | grep -E '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)
clean=$(printf '%s\n' "$output" | grep -Ev '^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$' || true)
[ -z "$clean" ] || printf '%s\n' "$clean"

count=$(printf '%s\n' "$canonical" | sed '/^$/d' | wc -l | tr -d ' ')
verdict=$(printf '%s\n' "$canonical" | tail -n 1)
if [ "$status" -ne 0 ] && [ "$count" -eq 0 ]; then
  printf 'note=oracle process failed or timed out with status %s\n' "$status"
  verdict='FAIL(correctness)'
elif [ "$count" -ne 1 ]; then
  printf 'note=oracle emitted %s canonical verdict lines\n' "$count"
  verdict='FAIL(correctness)'
elif [ "$status" -ne 0 ] && [ "$verdict" = 'PASS(efficient)' ]; then
  printf 'note=oracle returned nonzero after pass verdict\n'
  verdict='FAIL(correctness)'
fi

printf '%s\n' "$verdict"
last_verdict=$(printf '%s\n' "$verdict" | tail -n 1)
if printf '%s\n' "$last_verdict" | grep -x '^PASS(efficient)$' >/dev/null; then
  printf '1.0\n' > "$REWARD"
fi
