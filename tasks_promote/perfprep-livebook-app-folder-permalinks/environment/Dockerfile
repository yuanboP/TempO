FROM hexpm/elixir:1.19.3-erlang-28.1.1-debian-bookworm-20251117-slim
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true

ENV DEBIAN_FRONTEND=noninteractive \
    MIX_ENV=test \
    ERL_FLAGS="+S 2:2" \
    LANG=C.UTF-8

RUN apt-get update && apt-get install --no-install-recommends -y \
      build-essential \
      ca-certificates \
      git \
    && rm -rf /var/lib/apt/lists/*

COPY setup.sh /tmp/setup.sh
RUN chmod +x /tmp/setup.sh && /tmp/setup.sh && rm -f /tmp/setup.sh

WORKDIR /app
