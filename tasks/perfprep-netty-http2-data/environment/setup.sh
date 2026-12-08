#!/usr/bin/env bash
set -euo pipefail

ROOT=${TASK_ROOT:-/workspace}
TOOLS="$ROOT/.perfprep-tools"
REPO="$ROOT/netty"
mkdir -p "$TOOLS"

if ! command -v gh >/dev/null 2>&1; then
  python3 - "$TOOLS" <<'PY'
import pathlib, urllib.request, sys
root = pathlib.Path(sys.argv[1])
packages = urllib.request.urlopen(
    'https://cli.github.com/packages/dists/stable/main/binary-amd64/Packages', timeout=60).read().decode()
fields = dict(line.split(': ', 1) for line in packages.splitlines() if ': ' in line)
urllib.request.urlretrieve('https://cli.github.com/packages/' + fields['Filename'], root / 'gh.deb')
PY
  rm -rf "$TOOLS/gh-root"
  mkdir -p "$TOOLS/gh-root"
  dpkg-deb -x "$TOOLS/gh.deb" "$TOOLS/gh-root"
  export PATH="$TOOLS/gh-root/usr/bin:$PATH"
fi

if [ ! -x "$TOOLS/jdk8/bin/java" ]; then
  python3 - "$TOOLS/jdk8.tar.gz" <<'PY'
import urllib.request, sys
urllib.request.urlretrieve(
    'https://download.bell-sw.com/java/8u442+7/bellsoft-jdk8u442+7-linux-amd64.tar.gz', sys.argv[1])
PY
  rm -rf "$TOOLS/jdk8"
  mkdir -p "$TOOLS/jdk8"
  tar -xzf "$TOOLS/jdk8.tar.gz" --strip-components=1 -C "$TOOLS/jdk8"
fi

if [ ! -x "$TOOLS/maven/bin/mvn" ]; then
  python3 - "$TOOLS/maven.tar.gz" <<'PY'
import urllib.request, sys
urllib.request.urlretrieve(
    'https://archive.apache.org/dist/maven/maven-3/3.8.8/binaries/apache-maven-3.8.8-bin.tar.gz', sys.argv[1])
PY
  rm -rf "$TOOLS/maven"
  mkdir -p "$TOOLS/maven"
  tar -xzf "$TOOLS/maven.tar.gz" --strip-components=1 -C "$TOOLS/maven"
fi

export JAVA_HOME="$TOOLS/jdk8"
export PATH="$JAVA_HOME/bin:$TOOLS/maven/bin:$PATH"

rm -rf "$REPO" "$TOOLS/netty.tar.gz"
if [ -n "${GH_TOKEN:-}" ]; then
  mkdir -p "$REPO"
  gh api -H 'Accept: application/vnd.github+json' \
    repos/netty/netty/tarball/6e044b082c1d8bedf5306e40cfeece2c0003b27e > "$TOOLS/netty.tar.gz"
  tar -xzf "$TOOLS/netty.tar.gz" --strip-components=1 -C "$REPO"
else
  git init -q "$REPO"
  git -C "$REPO" remote add origin https://github.com/netty/netty.git
  git -C "$REPO" fetch -q --depth=1 origin 6e044b082c1d8bedf5306e40cfeece2c0003b27e
  git -C "$REPO" checkout -q --detach FETCH_HEAD
fi
rm -rf "$REPO/.git"

cd "$REPO"
mvn -pl codec-http2 -am -DskipTests install
