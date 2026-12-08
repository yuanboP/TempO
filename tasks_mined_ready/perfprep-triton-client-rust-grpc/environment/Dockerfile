FROM rust:1.88-bookworm
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true

RUN apt-get update \
    && apt-get install -y --no-install-recommends git protobuf-compiler python3 ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY setup.sh /tmp/setup.sh
RUN bash /tmp/setup.sh && rm -f /tmp/setup.sh

ENV CARGO_NET_OFFLINE=true
WORKDIR /workspace/client

# Pin the toolchain the image installed: resolving a channel at test time
# is a network call inside the verifier, and a reset there reads as a failed task.
ENV RUSTUP_TOOLCHAIN=1.88
