FROM hexpm/elixir:1.19.5-erlang-28.5-debian-trixie-20260505-slim
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true

ENV LANG=C.UTF-8 \
    MIX_ENV=test \
    DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
      build-essential ca-certificates curl git postgresql postgresql-client && \
    rm -rf /var/lib/apt/lists/* && \
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | \
      sh -s -- -y --profile minimal --default-toolchain stable

ENV PATH=/root/.cargo/bin:$PATH

COPY setup.sh /tmp/setup.sh
RUN /tmp/setup.sh

WORKDIR /app
RUN (command -v node >/dev/null 2>&1) || (command -v apt-get >/dev/null && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - && apt-get install -y nodejs) || true
RUN command -v codex >/dev/null 2>&1 || npm install -g @openai/codex@latest || true
