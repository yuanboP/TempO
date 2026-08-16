FROM rust:1.88-bookworm
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git python3 valgrind \
    && rm -rf /var/lib/apt/lists/*
COPY setup.sh /tmp/setup.sh
RUN /tmp/setup.sh && rm -f /tmp/setup.sh
WORKDIR /app
