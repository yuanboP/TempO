#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq ca-certificates curl git patch python3 tar

rm -rf /workspace/nodatime /tmp/nodatime-clone
mkdir -p /workspace
git clone --quiet --no-checkout https://github.com/nodatime/nodatime.git /tmp/nodatime-clone
cd /tmp/nodatime-clone
git checkout --quiet f4ced3ab69e5c6c38e67ddaff7f8da6b284b9db7
rm -rf .git
mv /tmp/nodatime-clone /workspace/nodatime

tar -C /workspace/nodatime -czf /opt/nodatime-before.tar.gz .
chmod 0444 /opt/nodatime-before.tar.gz

curl -fsSL https://dot.net/v1/dotnet-install.sh -o /tmp/dotnet-install.sh
rm -rf /opt/dotnet
bash /tmp/dotnet-install.sh --version 8.0.100 --install-dir /opt/dotnet --no-path
cat > /usr/local/bin/dotnet <<'WRAPPER'
#!/usr/bin/env bash
export DOTNET_ROOT=/opt/dotnet
export DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1
export DOTNET_CLI_TELEMETRY_OPTOUT=1
export DOTNET_NOLOGO=1
exec /opt/dotnet/dotnet "$@"
WRAPPER
chmod 0755 /usr/local/bin/dotnet

cd /workspace/nodatime
cat > global.json <<'JSON'
{
  "sdk": {
    "version": "8.0.100",
    "rollForward": "disable"
  }
}
JSON
cat > NuGet.config <<'XML'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <packageSources>
    <clear />
  </packageSources>
</configuration>
XML
python3 - <<'PY'
from pathlib import Path
project = Path('src/NodaTime/NodaTime.csproj')
text = project.read_text(encoding='utf-8-sig')
text = text.replace('<TargetFrameworks>net45;netstandard1.3</TargetFrameworks>', '<TargetFramework>net8.0</TargetFramework>')
text = text.replace('    <PackageReference Include="SourceLink.Create.CommandLine" Version="2.1.2" PrivateAssets="All" />\n', '')
text = text.replace("  <ItemGroup Condition=\" '$(TargetFramework)' == 'net45' \">", '  <ItemGroup Condition="false">')
text = text.replace("  <ItemGroup Condition=\" '$(TargetFramework)' == 'netstandard1.3' \">", '  <ItemGroup Condition="false">')
project.write_text(text, encoding='utf-8-sig')
for source in Path('src/NodaTime').rglob('*.cs'):
    contents = source.read_bytes()
    contents = contents.replace(b'using System.Diagnostics.CodeAnalysis;\r\n', b'')
    contents = contents.replace(b'using System.Diagnostics.CodeAnalysis;\n', b'')
    source.write_bytes(contents)
PY

dotnet restore src/NodaTime/NodaTime.csproj
dotnet build -c Release src/NodaTime/NodaTime.csproj --no-restore
