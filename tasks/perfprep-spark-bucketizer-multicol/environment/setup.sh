#!/usr/bin/env bash
set -euxo pipefail

SPARK_SHA=6793a3dac0a44570625044e1eb30fa578fa2f142
SPARK_HOME=/workspace/spark
JAVA_HOME=/opt/jdk8
MAVEN_REPO=/workspace/.m2

if [[ $(id -u) -ne 0 ]]; then
  echo "setup.sh must run as root during the Harbor environment phase" >&2
  exit 1
fi

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y \
  ca-certificates curl git gzip tar procps python3

if ! id sparkbench >/dev/null 2>&1; then
  useradd --create-home --shell /bin/bash sparkbench
fi

rm -rf "$SPARK_HOME" "$JAVA_HOME"
mkdir -p "$SPARK_HOME" "$JAVA_HOME" "$MAVEN_REPO"

git -C "$SPARK_HOME" init
git -C "$SPARK_HOME" fetch --depth 1 \
  https://gitbox.apache.org/repos/asf/spark.git "$SPARK_SHA"
git -C "$SPARK_HOME" checkout --detach FETCH_HEAD
test "$(git -C "$SPARK_HOME" rev-parse HEAD)" = "$SPARK_SHA"
rm -rf "$SPARK_HOME/.git"

curl -fL \
  https://cdn.azul.com/zulu/bin/zulu8.94.0.17-ca-fx-jdk8.0.492-linux_x64.tar.gz \
  -o /tmp/jdk8.tar.gz
tar -xzf /tmp/jdk8.tar.gz --strip-components=1 -C "$JAVA_HOME"
rm -f /tmp/jdk8.tar.gz

chown -R sparkbench:sparkbench "$SPARK_HOME" "$MAVEN_REPO"
chmod -R a+rX "$JAVA_HOME"
chmod -R a+rwX "$MAVEN_REPO"

runuser -u sparkbench -- env \
  HOME=/home/sparkbench \
  JAVA_HOME="$JAVA_HOME" \
  PATH="$JAVA_HOME/bin:/usr/local/bin:/usr/bin:/bin" \
  MAVEN_OPTS="-Dmaven.repo.local=$MAVEN_REPO -Xmx3g -XX:MaxPermSize=512m" \
  SPARK_LOCAL_IP=127.0.0.1 \
  bash -lc "cd '$SPARK_HOME' && ./build/mvn -DskipTests clean package"

runuser -u sparkbench -- env \
  HOME=/home/sparkbench \
  JAVA_HOME="$JAVA_HOME" \
  PATH="$JAVA_HOME/bin:/usr/local/bin:/usr/bin:/bin" \
  MAVEN_OPTS="-Dmaven.repo.local=$MAVEN_REPO -Xmx3g -XX:MaxPermSize=512m" \
  SPARK_LOCAL_IP=127.0.0.1 \
  bash -lc "cd '$SPARK_HOME' && ./build/mvn -DskipTests install"

runuser -u sparkbench -- env \
  HOME=/home/sparkbench \
  JAVA_HOME="$JAVA_HOME" \
  PATH="$JAVA_HOME/bin:/usr/local/bin:/usr/bin:/bin" \
  MAVEN_OPTS="-Dmaven.repo.local=$MAVEN_REPO -Xmx3g -XX:MaxPermSize=512m" \
  SPARK_LOCAL_IP=127.0.0.1 \
  bash -lc "cd '$SPARK_HOME' && ./build/mvn -pl mllib -DskipTests=false -Dsuites=org.apache.spark.ml.feature.BucketizerSuite -Dtest=org.apache.spark.ml.feature.JavaBucketizerSuite test"
