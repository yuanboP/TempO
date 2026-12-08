#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends bash ca-certificates curl git patch
rm -rf /var/lib/apt/lists/*

install -d /opt/sbt /usr/local/bin /workspace
curl -fsSL --retry 3 \
  https://repo.scala-sbt.org/scalasbt/ivy-releases/org.scala-sbt/sbt-launch/0.13.13/sbt-launch.jar \
  -o /opt/sbt/sbt-launch.jar
cat >/usr/local/bin/sbt <<'SBT'
#!/usr/bin/env bash
exec java ${JAVA_OPTS:-} -jar /opt/sbt/sbt-launch.jar "$@"
SBT
chmod +x /usr/local/bin/sbt

rm -rf /workspace/playframework
git clone --filter=blob:none --no-checkout https://github.com/playframework/playframework.git /workspace/playframework
git -C /workspace/playframework checkout --detach 25f09f39946a7b8d530a7ade28cbb84076e75508

cd /workspace/playframework/framework
export TERM=dumb
export JAVA_OPTS="-Xmx3G -Xss2M -XX:MaxMetaspaceSize=768M -XX:ReservedCodeCacheSize=256M -Dfile.encoding=UTF-8"
sbt -Dsbt.log.noformat=true 'project Play' compile Test/compile

rm -rf /workspace/playframework/.git
