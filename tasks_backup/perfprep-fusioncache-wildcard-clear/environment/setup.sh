#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
export DOTNET_CLI_TELEMETRY_OPTOUT=1
export DOTNET_NOLOGO=1
export DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1
export NUGET_XMLDOC_MODE=skip

workspace="${WORKSPACE:-/workspace}"
repo_dir="$workspace/FusionCache"
dotnet_dir="$workspace/.dotnet"
oracle_dir="$workspace/.fusioncache-oracle"
parent_commit="fe5dbbc457b440ce02293002172e86729ba79d86"

rm -rf "$repo_dir" "$oracle_dir"
git clone --quiet https://github.com/ZiggyCreatures/FusionCache.git "$repo_dir"
git -C "$repo_dir" checkout --quiet "$parent_commit"

mkdir -p "$dotnet_dir"
curl -fsSL https://dot.net/v1/dotnet-install.sh -o /tmp/dotnet-install.sh
bash /tmp/dotnet-install.sh --version 9.0.200 --install-dir "$dotnet_dir" --no-path
export DOTNET_ROOT="$dotnet_dir"
export PATH="$DOTNET_ROOT:$PATH"

mkdir -p "$oracle_dir"
cat > "$oracle_dir/Program.cs" <<'CS'
Console.WriteLine("oracle assets prepared");
CS
cat > "$oracle_dir/Oracle.csproj" <<PROJECT
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net9.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
  </PropertyGroup>
  <ItemGroup>
    <ProjectReference Include="$repo_dir/src/ZiggyCreatures.FusionCache/ZiggyCreatures.FusionCache.csproj" />
  </ItemGroup>
</Project>
PROJECT

dotnet restore "$oracle_dir/Oracle.csproj" --nologo -p:NuGetAudit=false
dotnet build "$oracle_dir/Oracle.csproj" -c Release --no-restore --nologo

rm -rf "$repo_dir/.git"
