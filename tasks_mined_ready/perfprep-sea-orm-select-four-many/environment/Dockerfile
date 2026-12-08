FROM python:3.12-bookworm
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates build-essential && rm -rf /var/lib/apt/lists/*
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/sea-orm

# setup.sh installs the toolchain under a private rustup home; without
# these the verifier's rustup looks in ~/.rustup, finds nothing and goes
# to the network -- a reset there reads as the task failing.
ENV RUSTUP_HOME="${RUSTUP_HOME:-/workspace/.harbor-rustup}"
ENV CARGO_HOME="${CARGO_HOME:-/workspace/.harbor-cargo}"

# Pin the toolchain the image installed: resolving a channel at test time
# is a network call inside the verifier, and a reset there reads as a failed task.
ENV RUSTUP_TOOLCHAIN=1.94.0
