#!/usr/bin/env bash
set -euo pipefail

TARGET_DIR="${TARGET_DIR:-/app}"
BEFORE_SHA="1694f67f48c8a6fb57c65e0f51d432db77e9259e"

rm -rf "$TARGET_DIR"
git clone https://github.com/lysine-dev/okhttp.git "$TARGET_DIR"
cd "$TARGET_DIR"
git checkout --detach "$BEFORE_SHA"
rm -rf .git

mkdir -p .jdk
curl -fsSL 'https://api.adoptium.net/v3/binary/latest/21/ga/linux/x64/jdk/hotspot/normal/eclipse' -o /tmp/okhttp-jdk.tar.gz
tar -xzf /tmp/okhttp-jdk.tar.gz -C .jdk --strip-components=1
rm -f /tmp/okhttp-jdk.tar.gz

python3 - <<'PY'
from pathlib import Path
path = Path("gradlew")
text = path.read_text()
needle = 'APP_HOME=$( cd -P "${APP_HOME:-./}" > /dev/null && printf \'%s\\n\' "$PWD" ) || exit\n'
replacement = needle + '\nif [ -z "${JAVA_HOME:-}" ]; then\n    JAVA_HOME="$APP_HOME/.jdk"\n    export JAVA_HOME\nfi\n'
if needle not in text:
    raise SystemExit("unable to configure bundled JDK in gradlew")
path.write_text(text.replace(needle, replacement, 1))
PY

export JAVA_HOME="$TARGET_DIR/.jdk"
export PATH="$JAVA_HOME/bin:$PATH"
export GRADLE_USER_HOME="$TARGET_DIR/.gradle-user-home"
./gradlew :okhttp:jvmTest --tests okhttp3.HeadersTest --no-daemon --console=plain
rm -rf okhttp/build
