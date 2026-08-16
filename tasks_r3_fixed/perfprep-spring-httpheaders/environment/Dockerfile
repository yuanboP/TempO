# JVM (Spring Framework) task. setup.sh clones spring-framework at the pinned
# pre-fix SHA, strips .git, then warms the Gradle cache by running the
# HttpHeaders test suite and building the spring-web JMH jar. The oracle
# re-runs Gradle offline against that cache; python3 is used by the oracle's
# JMH result parser and patch by the reference solution.
FROM eclipse-temurin:17-jdk-jammy
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    git python3 patch ca-certificates curl && rm -rf /var/lib/apt/lists/*
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /app
