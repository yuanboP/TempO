FROM rust:1.88-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends git protobuf-compiler python3 ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY setup.sh /tmp/setup.sh
RUN bash /tmp/setup.sh && rm -f /tmp/setup.sh

ENV CARGO_NET_OFFLINE=true
WORKDIR /workspace/client
