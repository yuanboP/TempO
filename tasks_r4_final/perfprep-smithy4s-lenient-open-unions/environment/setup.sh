#!/usr/bin/env bash
set -euo pipefail

BASE=${HARBOR_HOME:-/root}
REPO="$BASE/smithy4s"
TOOLS="$BASE/.harbor-tools"
PARENT=53ce7d481a1ce3e119e3eb2a0b39fdb2589ab523

rm -rf "$REPO" "$TOOLS"
mkdir -p "$TOOLS"
git clone --filter=blob:none https://github.com/disneystreaming/smithy4s.git "$REPO"
git -C "$REPO" checkout --detach "$PARENT"
rm -rf "$REPO/.git"

curl -fL --retry 3 -o "$TOOLS/cs.gz" https://github.com/coursier/launchers/raw/master/cs-x86_64-pc-linux.gz
gunzip "$TOOLS/cs.gz"
chmod +x "$TOOLS/cs"
JAVA_HOME="$($TOOLS/cs java-home --jvm temurin:17)"
JAVASSIST="$($TOOLS/cs fetch org.javassist:javassist:3.30.2-GA --classpath)"
cp "$JAVASSIST" "$TOOLS/javassist.jar"
cat > "$TOOLS/env.sh" <<ENV
export JAVA_HOME='$JAVA_HOME'
export SMITHY4S_VERSION='0.0.0-harbor'
export PATH='$JAVA_HOME/bin:$TOOLS:$PATH'
ENV
cat > "$TOOLS/sbt" <<SBT
#!/usr/bin/env bash
exec "$TOOLS/cs" launch --jvm temurin:17 sbt:1.11.3 -- "\$@"
SBT
chmod +x "$TOOLS/sbt"

cd "$REPO"
export SMITHY4S_VERSION=0.0.0-harbor
"$TOOLS/sbt" -Dsbt.supershell=false 'json/Test/compile' 'export json/Test/fullClasspath' > "$TOOLS/warm-build.log" 2>&1
