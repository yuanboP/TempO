# Java / Maven (OkHttp) task. No prebuilt image existed for the flat task;
# setup.sh downloads its own JDK 7, JDK 8, and Maven via curl and fetches the
# repo through a self-contained python3 `gh api` shim, so a minimal Debian base
# with curl, ca-certificates, git, python3, and tar suffices.
FROM debian:12-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    git ca-certificates curl python3 tar && rm -rf /var/lib/apt/lists/*
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/okhttp
