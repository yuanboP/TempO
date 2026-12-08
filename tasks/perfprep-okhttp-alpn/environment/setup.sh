#!/usr/bin/env bash
set -euo pipefail

ROOT="${TASK_ROOT:-/workspace}"
REPO="$ROOT/okhttp"
TOOLS="$ROOT/.task-tools"
SHA="497bedce262b2d0bc291506d1d0b8d343fefb044"
mkdir -p "$TOOLS/bin" "$TOOLS/m2"

if ! command -v gh >/dev/null 2>&1; then
  cat > "$TOOLS/bin/gh" <<'PY'
#!/usr/bin/env python3
import os, sys, urllib.request
if len(sys.argv) < 3 or sys.argv[1] != "api":
    raise SystemExit("only gh api is supported")
headers = {"X-GitHub-Api-Version": "2022-11-28"}
args = sys.argv[2:]
endpoint = None
i = 0
while i < len(args):
    if args[i] == "-H":
        key, value = args[i + 1].split(":", 1)
        headers[key.strip()] = value.strip()
        i += 2
    else:
        endpoint = args[i]
        i += 1
if not endpoint:
    raise SystemExit("missing endpoint")
token = os.environ.get("GH_TOKEN")
if token:
    headers["Authorization"] = "Bearer " + token
request = urllib.request.Request("https://api.github.com/" + endpoint, headers=headers)
with urllib.request.urlopen(request) as response:
    sys.stdout.buffer.write(response.read())
PY
  chmod +x "$TOOLS/bin/gh"
fi
export PATH="$TOOLS/bin:$PATH"

rm -rf "$REPO"
archive="$(mktemp)"
gh api -H 'Accept: application/vnd.github+json' "repos/square/okhttp/tarball/$SHA" > "$archive"
mkdir -p "$REPO"
tar -xzf "$archive" -C "$REPO" --strip-components=1
rm -f "$archive"
rm -rf "$REPO/.git"

if [ ! -x "$TOOLS/jdk7/bin/java" ]; then
  curl -fsSL 'https://cdn.azul.com/zulu/bin/zulu7.56.0.11-ca-jdk7.0.352-linux_x64.tar.gz' -o "$TOOLS/jdk7.tar.gz"
  mkdir -p "$TOOLS/jdk7"
  tar -xzf "$TOOLS/jdk7.tar.gz" -C "$TOOLS/jdk7" --strip-components=1
  rm "$TOOLS/jdk7.tar.gz"
fi
if [ ! -x "$TOOLS/jdk8/bin/java" ]; then
  curl -fsSL 'https://cdn.azul.com/zulu/bin/zulu8.94.0.17-ca-jdk8.0.492-linux_x64.tar.gz' -o "$TOOLS/jdk8.tar.gz"
  mkdir -p "$TOOLS/jdk8"
  tar -xzf "$TOOLS/jdk8.tar.gz" -C "$TOOLS/jdk8" --strip-components=1
  rm "$TOOLS/jdk8.tar.gz"
fi
if [ ! -x "$TOOLS/maven/bin/mvn" ]; then
  curl -fsSL 'https://archive.apache.org/dist/maven/maven-3/3.8.8/binaries/apache-maven-3.8.8-bin.tar.gz' -o "$TOOLS/maven.tar.gz"
  mkdir -p "$TOOLS/maven"
  tar -xzf "$TOOLS/maven.tar.gz" -C "$TOOLS/maven" --strip-components=1
  rm "$TOOLS/maven.tar.gz"
fi

cat > "$TOOLS/env.sh" <<EOF_ENV
export JAVA_HOME="$TOOLS/jdk7"
export PATH="$TOOLS/jdk7/bin:$TOOLS/maven/bin:\$PATH"
export MAVEN_OPTS="-Dmaven.repo.local=$TOOLS/m2"
EOF_ENV

source "$TOOLS/env.sh"
cd "$REPO"
mvn -q -pl okhttp-protocols -Dtest=HpackDraft05Test test
mvn -q -DskipTests install
mvn -q org.apache.maven.plugins:maven-dependency-plugin:2.8:get -Dartifact=org.mortbay.jetty.alpn:alpn-boot:8.0.0.v20140317
mvn -q org.apache.maven.plugins:maven-help-plugin:2.2:effective-pom -Doutput="$TOOLS/effective-pom.xml"
rm -f "$TOOLS/effective-pom.xml"
