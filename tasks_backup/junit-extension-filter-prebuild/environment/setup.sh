#!/usr/bin/env bash
set -euo pipefail
REPO_DIR=${REPO_DIR:-/workspace/junit-framework}
JDK_DIR=${JDK_DIR:-/workspace/.jdk-21}
rm -rf "$REPO_DIR"
git clone https://github.com/junit-team/junit-framework.git "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach efa1527837d91336cf0478f3159fb6ab2862aa76
rm -rf "$REPO_DIR/.git"
git -C "$REPO_DIR" init -q
git -C "$REPO_DIR" config user.email benchmark@example.invalid
git -C "$REPO_DIR" config user.name Benchmark
git -C "$REPO_DIR" add -A
git -C "$REPO_DIR" commit -qm baseline
if [ ! -x "$JDK_DIR/bin/java" ]; then
  # The base image (eclipse-temurin:21-jdk) already ships the exact Temurin 21 GA
  # JDK this task needs. Reuse it instead of re-downloading from adoptium: the
  # download+tar step is redundant and its extraction fails under cross-arch
  # emulation (`tar: ... Function not implemented`). Copy the base JDK into the
  # location the Dockerfile pins JAVA_HOME/PATH to.
  SOURCE_JDK=${SOURCE_JDK:-${JAVA_HOME:-/opt/java/openjdk}}
  rm -rf "$JDK_DIR"
  mkdir -p "$(dirname "$JDK_DIR")"
  cp -a "$SOURCE_JDK" "$JDK_DIR"
fi
export JAVA_HOME="$JDK_DIR" PATH="$JDK_DIR/bin:$PATH"
cd "$REPO_DIR"
./gradlew :junit-platform-commons:jar :junit-platform-engine:jar :junit-jupiter-api:jar :junit-jupiter-engine:jar --no-daemon
gradle_home_init=$(mktemp)
cat > "$gradle_home_init" <<'GRADLE'
gradle.settingsEvaluated { println("BENCH_GRADLE_HOME=" + gradle.gradleUserHomeDir) }
GRADLE
gradle_home=$(./gradlew -q -I "$gradle_home_init" help --no-daemon | sed -n 's/^BENCH_GRADLE_HOME=//p' | tail -1)
rm -f "$gradle_home_init"
mkdir -p .benchmark-deps
apiguardian=$(find "$gradle_home/caches/modules-2/files-2.1/org.apiguardian/apiguardian-api" -name 'apiguardian-api-*.jar' -print -quit)
opentest4j=$(find "$gradle_home/caches/modules-2/files-2.1/org.opentest4j/opentest4j" -name 'opentest4j-*.jar' -print -quit)
cp "$apiguardian" "$opentest4j" .benchmark-deps/
test -n "$(find .benchmark-deps -name 'apiguardian-api-*.jar' -print -quit)"
test -n "$(find .benchmark-deps -name 'opentest4j-*.jar' -print -quit)"
