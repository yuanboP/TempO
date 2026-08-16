FROM golang:1.24.5-bookworm
RUN (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*) || true

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git python3 \
    && rm -rf /var/lib/apt/lists/*

COPY setup.sh /opt/task-setup.sh
RUN /opt/task-setup.sh && rm /opt/task-setup.sh

ENV GOMAXPROCS=2 \
    GOPROXY=off \
    GOSUMDB=off \
    GOTOOLCHAIN=local
WORKDIR /workspace
