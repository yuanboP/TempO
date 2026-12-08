#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=
WORKSPACE=/workspace
REPO="$WORKSPACE/refit"
DOTNET_DIR="$WORKSPACE/.dotnet"
NUGET_DIR="$WORKSPACE/.nuget/packages"

rm -rf "$REPO"
git clone --filter=blob:none https://github.com/reactiveui/refit.git "$REPO"
git -C "$REPO" checkout --detach 406a8318cb17e82166c21c6b9e3d89380de97045
rm -rf "$REPO/.git"

if command -v dotnet >/dev/null 2>&1 && dotnet --list-sdks 2>/dev/null | grep -q '^10\.'; then
  DOTNET_BIN=$(command -v dotnet)
else
  mkdir -p "$DOTNET_DIR"
  curl -fsSL https://dot.net/v1/dotnet-install.sh -o "$WORKSPACE/dotnet-install.sh"
  bash "$WORKSPACE/dotnet-install.sh" --version 10.0.302 --install-dir "$DOTNET_DIR"
  DOTNET_BIN="$DOTNET_DIR/dotnet"
fi

export PATH="$(dirname "$DOTNET_BIN"):$PATH"
export DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1
export DOTNET_CLI_HOME="$WORKSPACE/.dotnet-home"
export DOTNET_CLI_TELEMETRY_OPTOUT=1
export NUGET_PACKAGES="$NUGET_DIR"
mkdir -p "$DOTNET_CLI_HOME" "$NUGET_PACKAGES" "$REPO/.harbor-tools/restore"

cat > "$REPO/dotnet-env.sh" <<ENV
export PATH="$(dirname "$DOTNET_BIN"):\$PATH"
export DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1
export DOTNET_CLI_HOME="$WORKSPACE/.dotnet-home"
export DOTNET_CLI_TELEMETRY_OPTOUT=1
export NUGET_PACKAGES="$NUGET_DIR"
ENV
cat >> "$HOME/.bashrc" <<ENV
source "$REPO/dotnet-env.sh"
ENV

cat > "$REPO/.harbor-tools/restore/Restore.csproj" <<'PROJECT'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup><TargetFramework>net10.0</TargetFramework></PropertyGroup>
  <ItemGroup><PackageReference Include="Lib.Harmony" Version="2.4.2" /></ItemGroup>
</Project>
PROJECT

cd "$REPO/src"
dotnet restore Refit/Refit.csproj -p:RefitTargets=net10.0 -p:RefitModernTargets=net10.0 -p:RefitShippingTargets=net10.0 /p:NuGetAudit=false
dotnet restore InterfaceStubGenerator.Roslyn50/InterfaceStubGenerator.Roslyn50.csproj /p:NuGetAudit=false
dotnet restore "$REPO/.harbor-tools/restore/Restore.csproj" /p:NuGetAudit=false
dotnet build Refit/Refit.csproj -c Release -f net10.0 --no-restore -p:RefitTargets=net10.0 -p:RefitModernTargets=net10.0 -p:RefitShippingTargets=net10.0 /p:NuGetAudit=false /m:1
dotnet build InterfaceStubGenerator.Roslyn50/InterfaceStubGenerator.Roslyn50.csproj -c Release --no-restore /p:NuGetAudit=false /m:1
