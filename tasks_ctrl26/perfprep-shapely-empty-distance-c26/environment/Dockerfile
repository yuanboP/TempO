FROM python:3.12-bookworm
RUN (command -v rg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1) || (command -v apt-get >/dev/null && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ripgrep && rm -rf /var/lib/apt/lists/*) || (command -v apk >/dev/null && apk add --no-cache curl ca-certificates ripgrep) || true
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
ENV GEOS_CONFIG=/opt/geos/bin/geos-config
ENV LD_LIBRARY_PATH=/opt/geos/lib
WORKDIR /app/shapely
