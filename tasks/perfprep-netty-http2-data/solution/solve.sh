#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"

ROOT=${TASK_ROOT:-/workspace}
TOOLS="$ROOT/.perfprep-tools"
export JAVA_HOME=${JAVA_HOME:-$TOOLS/jdk8}
export PATH="$JAVA_HOME/bin:$TOOLS/maven/bin:$PATH"

REPO="${REPO:-$ROOT/netty}"
cd "$REPO"

# Apply the reference change. The patch adds a NEW class to the `transport`
# module (io.netty.channel.CoalescingBufferQueue) and modifies `codec-http2`
# to depend on it. Use `git apply` (patch(1) is not installed in the env).
git apply "$HERE/reference_careful.patch"

# The new transport class must be rebuilt and reinstalled into the local
# Maven repo (~/.m2); otherwise codec-http2 compiles against the stale
# transport jar from setup and fails with "cannot find symbol
# CoalescingBufferQueue". Offline: all deps are already cached from setup.sh.
mvn -o -pl codec-http2 -am -DskipTests install
