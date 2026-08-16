# JVM/sbt (Play Framework 2.x-era) task. setup.sh installs the sbt 0.13.13
# launcher, clones playframework at the pinned pre-fix SHA, warms the Ivy
# cache by compiling the Play project (main + test), and strips .git. The
# oracle re-runs sbt offline against that cache; patch is used by the
# reference solution.
FROM eclipse-temurin:8-jdk
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/playframework
