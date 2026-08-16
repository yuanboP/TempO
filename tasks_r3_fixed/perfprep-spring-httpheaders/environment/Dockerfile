# JVM (Spring Framework) task. setup.sh clones spring-framework at the pinned
# pre-fix SHA, strips .git, then warms the Gradle cache by running the
# HttpHeaders test suite and building the spring-web JMH jar. The oracle
# re-runs Gradle offline against that cache; python3 is used by the oracle's
# JMH result parser and patch by the reference solution.
FROM eclipse-temurin:17-jdk-jammy
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    git python3 patch ca-certificates curl && rm -rf /var/lib/apt/lists/*
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /app
