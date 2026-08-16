FROM rust:1.97-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git python3 \
    && rm -rf /var/lib/apt/lists/*

COPY setup.sh /tmp/setup.sh
RUN bash /tmp/setup.sh && rm -f /tmp/setup.sh

WORKDIR /workspace/ast-grep
ENV CARGO_NET_OFFLINE=true
ENV RUST_BACKTRACE=1
