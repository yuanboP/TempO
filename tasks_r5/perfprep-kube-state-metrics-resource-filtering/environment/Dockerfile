FROM golang:1.24.5-bookworm
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git python3 \
    && rm -rf /var/lib/apt/lists/*

COPY setup.sh /opt/task-setup.sh
RUN /opt/task-setup.sh && rm /opt/task-setup.sh

ENV GOMAXPROCS=2 \
    GOPROXY=off \
    GOSUMDB=off \
    GOTOOLCHAIN=local
WORKDIR /workspace
RUN (command -v node >/dev/null 2>&1) || (command -v apt-get >/dev/null && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - && apt-get install -y nodejs) || true
RUN command -v codex >/dev/null 2>&1 || npm install -g @openai/codex@latest || true
