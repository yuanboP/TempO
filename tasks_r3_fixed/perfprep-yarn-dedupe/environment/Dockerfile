FROM node:12.22.12-bullseye
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true
RUN command -v python3 >/dev/null 2>&1 && command -v xz >/dev/null 2>&1 || (apt-get update && apt-get install -y --no-install-recommends python3 xz-utils && rm -rf /var/lib/apt/lists/*)
COPY setup.sh /tmp/setup.sh
RUN bash /tmp/setup.sh /workspace/berry && rm -f /tmp/setup.sh
WORKDIR /workspace/berry
