FROM rust:1.88-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git python3 valgrind \
    && rm -rf /var/lib/apt/lists/*
COPY setup.sh /tmp/setup.sh
RUN /tmp/setup.sh && rm -f /tmp/setup.sh
WORKDIR /app
