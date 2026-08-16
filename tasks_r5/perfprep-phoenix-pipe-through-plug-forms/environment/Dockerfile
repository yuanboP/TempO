FROM hexpm/elixir:1.18.4-erlang-27.3.4-debian-bookworm-20250428-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git build-essential python3-minimal \
    && rm -rf /var/lib/apt/lists/*

COPY setup.sh /tmp/setup.sh
RUN chmod +x /tmp/setup.sh && /tmp/setup.sh

WORKDIR /app
