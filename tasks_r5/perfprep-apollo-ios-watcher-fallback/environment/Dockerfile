FROM swift:5.10.1-jammy
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends git ca-certificates \
 && rm -rf /var/lib/apt/lists/*

COPY setup.sh /tmp/setup.sh
RUN chmod +x /tmp/setup.sh \
 && /tmp/setup.sh \
 && rm -f /tmp/setup.sh \
 && git config --global --unset-all credential.helper || true

WORKDIR /workspace/repo
