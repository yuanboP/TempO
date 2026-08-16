FROM hexpm/elixir:1.19.5-erlang-28.5-debian-trixie-20260505-slim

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
