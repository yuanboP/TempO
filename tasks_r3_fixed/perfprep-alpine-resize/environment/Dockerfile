FROM node:20-bookworm
COPY setup.sh /tmp/setup.sh
RUN env ALPINE_REPO=/app bash /tmp/setup.sh && rm -f /tmp/setup.sh
WORKDIR /app
