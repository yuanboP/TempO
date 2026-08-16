FROM golang:1.23.0-bookworm
RUN (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*) || true

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git \
    && rm -rf /var/lib/apt/lists/*

COPY setup.sh /opt/setup.sh
RUN chmod +x /opt/setup.sh && /opt/setup.sh && rm -f /opt/setup.sh

ENV GOPROXY=off \
    GOSUMDB=off \
    GOMAXPROCS=2
WORKDIR /workspace
