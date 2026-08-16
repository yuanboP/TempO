FROM node:20-bookworm
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true
COPY setup.sh /tmp/setup.sh
RUN env ALPINE_REPO=/app bash /tmp/setup.sh && rm -f /tmp/setup.sh
WORKDIR /app
