# Kotlin / Gradle (OkHttp) task. setup.sh clones the pinned parent commit,
# provisions its own JDK 21 into /app/.jdk (wired into gradlew), and warms the
# Gradle cache at /app/.gradle-user-home so the no-network verifier can run
# `./gradlew --offline`. A minimal Debian base with git, curl, ca-certificates,
# python3, and tar suffices.
FROM debian:12-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    git ca-certificates curl python3 tar && rm -rf /var/lib/apt/lists/*
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
# Expose the bundled JDK and warmed Gradle cache to agent and verifier shells
# so `./gradlew --offline` works without network.
ENV JAVA_HOME=/app/.jdk \
    GRADLE_USER_HOME=/app/.gradle-user-home \
    PATH=/app/.jdk/bin:$PATH
WORKDIR /app
